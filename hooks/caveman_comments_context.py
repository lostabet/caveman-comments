#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
'''Context hook for Caveman Comments. It tell the agent the rules again, at the right moments.

What it do: host (Claude Code, or Codex if user wire it by hand) run this file when one of
three things happen:
    - SessionStart: new chat start, or old chat resume, clear, or compact.
    - SubagentStart: helper agent start. Helper does not see main chat, so it need rules too.
    - UserPromptSubmit: user send a message.

Each time, this file read the real `SKILL.md`, cut off its front matter, and print one line of
JSON on stdout:
    {"hookSpecificOutput": {"hookEventName": EVENT, "additionalContext": TEXT}}
Host put TEXT in front of the model as extra context. That is all. It add words. It does NOT
check code, does NOT block anything, and does NOT change any file. Owner said yes only to
this kind of hook (Option 1 in `docs/ENFORCEMENT_GATE.md`). A `PostToolUse` or `Stop` checker
is NOT approved. Ug no add one here.

Which text for which event:
    - SessionStart and SubagentStart get the long text: the WHOLE body of `SKILL.md` (all of
      it after the YAML front matter: persona, completion contract, 6-point check, Red Flags,
      scope, voice, samples, leave-alone list), wrapped in `<EXTREMELY_IMPORTANT>` and
      `</EXTREMELY_IMPORTANT>` tags. Same trick superpowers and ponytail plugins use: big loud
      tag tell model these words beat its own habits. Why whole body, not one part? Contract
      part alone leave out the voice grammar, the Red Flags and the samples, and the model
      need those to write the voice right without first going to read the file. Body is small (a few KiB), and these two events fire only a few times a session.
    - UserPromptSubmit get the short text: `PROMPT_TEXT` below, a punchy persona line plus
      the two mandatory goals (thorough docs, caveman voice with Ug) in a few sentences.
      Short, because this one run on EVERY user message, and long text there cost many
      tokens each turn.
Long text come from `SKILL.md` each run, never from a copy here, so skill and hook never drift.
Short text live here, but hook still read `SKILL.md` first and stay quiet when it is missing
or broken, so a broken install act the same for all three events.

How to run (host do it; Ug can run it by hand to test):
    python3 caveman_comments_context.py EVENT [--skill PATH_TO_SKILL_MD] < payload.json
    - EVENT: one of `EVENTS` below. Missing? Take `hook_event_name` from stdin JSON.
    - --skill: path of `SKILL.md`. Missing? Use `../skills/caveman-comments/SKILL.md` next
      to this file, which is the repo layout (and the plugin layout with `--plugin-dir`).
    - stdin: JSON the host send. Only `hook_event_name` and `cwd` get used. Bad or empty
      JSON is fine; it count as no fields.

Off switch: project root has `.caveman.json` with `"enabled": false`? Print nothing. Root is
`CLAUDE_PROJECT_DIR` env var when set (Claude Code set it), else `cwd` from stdin, else the
folder this process run in. Only the boolean `false` turn it off; `0`, `"no"` or broken JSON
do not, so a typo never hide the rules without anyone knowing.

Exit code: ALWAYS 0. Careful! In Claude Code, exit 2 on UserPromptSubmit throw away the
user's message. So every failure (no `SKILL.md`, heads renamed, odd args) print one line on
stderr, print nothing on stdout, and exit 0. Agent then just work without the reminder.

Needs: Python 3.9 or newer, own library only (`json`, `os`, `sys`). No net, no writes.
Host run it as `python3 -I ...`: `-I` keep user `PYTHON*` env vars and user site folder out.

Twin copy: `.claude-plugin/marketplace.json` can not ship this file (plugin cache get only
the skill folder), so the marketplace entry hold `INLINE_PROGRAM` below as `python3 -c` code.
Ug change logic or text here? Change `INLINE_PROGRAM` the same way, then paste the output of
`plugin_hooks()` into the marketplace entry. Tests in `tests/test_hooks_context_injection.py`
run both and fail if they say different things.
'''
import json
import os
import sys

# The three host events that get context. Owner approved these three and no others. Order is
# the order they show up in `hooks/hooks.json` and the marketplace entry.
EVENTS = ("SessionStart", "SubagentStart", "UserPromptSubmit")

# Two marker lines that MUST sit in the body, START first, END after it. Hook no cut on them
# any more (whole body go out). They are a sanity check: body without them is not our skill,
# or a half-written file, so hook inject nothing and say why on stderr. Better no rules than
# wrong rules. Ug rename either one in `SKILL.md`? Rename here and in `INLINE_PROGRAM` too, or
# hook go quiet.
SECTION_START = "## Completion contract (mandatory)"
SECTION_END = "**Apply it automatically.**"

# Line that open and close the YAML front matter at the very top of `SKILL.md`. Front matter
# is for skill loaders (name, description, license), not for the model, so hook cut it off.
FRONT_MATTER_FENCE = "---"

# Loud tags round the long text. Models are trained to give text in such a tag top weight.
# Ug keep them free of double quotes and `$`: they also sit in `INLINE_PROGRAM`.
WRAP_OPEN = "<EXTREMELY_IMPORTANT>"
WRAP_CLOSE = "</EXTREMELY_IMPORTANT>"

# Most chars read from stdin and from `SKILL.md`: 1 MiB (1048576). Real payload and skill are a
# few KiB. Cap stop a runaway pipe or huge file from eating memory. Same number in
# `INLINE_PROGRAM`.
READ_CAP = 1024 * 1024

# File in project root that can turn the skill off. Same name `SKILL.md` "Leave alone" use.
OPT_OUT = ".caveman.json"

# First and last line of the long text, inside the tags. Path of `SKILL.md` go in `{path}`.
# Ug keep these (and `PROMPT_TEXT`) free of double quotes, `$`, backticks and backslashes:
# same words sit in `INLINE_PROGRAM`, which live inside a shell double-quoted string, where
# those chars mean something. Free of single quotes (apostrophes) too: inside
# `INLINE_PROGRAM` they sit in a Python '...' string, and one stray apostrophe end it early.
SESSION_HEAD = ("You have Caveman Comments. Below is the full skill file {path}, without its front matter. "
                "These rules are mandatory and in force right now, even when nobody mentions comments, docs "
                "or this skill: whenever you create, edit, fix, refactor or review source code, follow them. "
                "The reference it names, references/style.md, sits in the same folder as that file.")
SESSION_TAIL = ("Chat replies, reasoning, executable code, identifiers, commit messages, READMEs and other "
                "standalone docs stay in normal English.")

# Short text for each user message: who to be, the two equal mandatory goals, what stays plain
# English. Written here, not cut from `SKILL.md`, because no single part of the skill say all
# that in one short paragraph. Ug change a rule in `SKILL.md`? Check this text still agree.
PROMPT_TEXT = ("Caveman Comments reminder (full rules: {path}). You are Caveman: a funny cartoon caveman "
               "outside, a careful engineer inside. Any source code you create, edit, fix or refactor in this "
               "turn needs two equally mandatory things. One: thorough documentation, so a newcomer could fix "
               "it alone at 3 a.m.: a file header with purpose, needs, usage and exit codes; every function "
               "with its job, parameters, return value, side effects and errors; constants with units and "
               "reasons; every delete or overwrite stated with its exact conditions and whether any undo "
               "exists; tricky logic, edge cases and limits. Two: every comment, file header, docstring and "
               "doc comment in funny, blunt caveman speech that a five-year-old can follow, with short words "
               "and no slang, calling the developer Ug in every instruction (never Ug for the narrator, the "
               "program or the end user). Run the 6-point check before you say done. Chat replies, "
               "reasoning, executable code, identifiers, commit messages, READMEs and other standalone docs "
               "stay in normal English.")

# Seconds the host wait for the hook before it give up. Hook just read one small file, so it
# end in well under 1 s; 10 s leave room for a slow disk or cold Python start.
TIMEOUT = 10

# Same job as `main()`, squeezed into `python3 -c` code for the marketplace entry. Args:
# argv[1] = event, argv[2] = plugin root (folder that hold `SKILL.md`). Rules for this text,
# because it sit inside "..." in a shell command line:
#   - NO double quote, `$`, backtick or backslash. Line breaks use `chr(10)`, CR uses `chr(13)`.
#   - One space indent, so the code stay short.
# Words the model see (`SESSION_HEAD`, `PROMPT_TEXT` and friends) get glued in from the
# constants above, inside '...', so the twin can never say other words than `main()`.
# Steps, same order as `main()`: read payload, find project root, check opt-out, read
# `SKILL.md`, cut front matter (`t.index(...)+5` skip the closing newline, `---`, newline),
# check both marker lines sit in the body, then build text and print JSON.
# Ug change it? Run the tests: they run this code and `main()` side by side and compare.
INLINE_PROGRAM = "\n".join((
    "import json,os,sys",
    "e,r=sys.argv[1],sys.argv[2]",
    "p=os.path.join(r,'SKILL.md')",
    "try:",
    " d=json.loads(sys.stdin.read(1048576))",
    "except (OSError,ValueError,RecursionError):",
    " d={}",
    "d=d if isinstance(d,dict) else {}",
    "w=d.get('cwd')",
    "w=os.environ.get('CLAUDE_PROJECT_DIR') or (w if isinstance(w,str) else '') or os.getcwd()",
    "try:",
    " c=json.load(open(os.path.join(w,'.caveman.json'),encoding='utf-8-sig'))",
    "except (OSError,ValueError,RecursionError):",
    " c={}",
    "if e not in ('SessionStart','SubagentStart','UserPromptSubmit') or isinstance(c,dict) and c.get('enabled') is False:",
    " sys.exit(0)",
    "try:",
    " t=open(p,encoding='utf-8').read(1048576).replace(chr(13)+chr(10),chr(10))",
    " if t.startswith('---'+chr(10)):",
    "  t=t[t.index(chr(10)+'---'+chr(10),3)+5:]",
    " t=t.strip()",
    " t.index('" + SECTION_END + "',t.index('" + SECTION_START + "'))",
    "except (OSError,ValueError):",
    " sys.stderr.write('caveman-comments hook: no usable rules in '+p+chr(10))",
    " sys.exit(0)",
    "if e=='UserPromptSubmit':",
    " x='" + PROMPT_TEXT + "'.format(path=p)",
    "else:",
    " x='" + WRAP_OPEN + "'+chr(10)+'" + SESSION_HEAD + "'.format(path=p)+chr(10)*2+t+chr(10)*2+'"
    + SESSION_TAIL + "'+chr(10)+'" + WRAP_CLOSE + "'",
    "print(json.dumps({'hookSpecificOutput':{'hookEventName':e,'additionalContext':x}}))",
))


def default_skill_path():
    '''Give back where `SKILL.md` sit when this file is in the repo (or a `--plugin-dir` plugin).

    Layout is `<top>/hooks/this_file.py` and `<top>/skills/caveman-comments/SKILL.md`, so go
    one folder up from `hooks/`, then down. Path is absolute, so host cwd no matter.
    `install.py` copy this file away from the repo, so it always pass `--skill` instead.
    '''
    top = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(top, "skills", "caveman-comments", "SKILL.md")


def read_payload(stream):
    '''Read the JSON the host send on stdin. Give back a dict, never fail.

    Args:
        stream: text file to read (stdin). Read at most `READ_CAP` chars.

    Returns:
        dict: the parsed payload. Empty dict when stdin is empty, closed, not JSON, too deep
        (RecursionError), or JSON that is not an object. Hook still work then: event come
        from argv, project root from env or cwd.
    '''
    try:
        data = json.loads(stream.read(READ_CAP))
    except (OSError, ValueError, RecursionError):
        # ValueError also cover bad UTF-8 (UnicodeDecodeError is a kind of ValueError).
        return {}
    return data if isinstance(data, dict) else {}


def project_root(payload, environ):
    '''Pick the folder where `.caveman.json` may sit.

    Order: `CLAUDE_PROJECT_DIR` env var (Claude Code set it to project root), then `cwd`
    from payload (Claude Code and Codex both send it), then the folder this process run in.
    Empty string count as not set. Same order in `INLINE_PROGRAM`; Ug keep both the same.

    Args:
        payload: dict from `read_payload`.
        environ: env var map (normally `os.environ`).

    Returns:
        str: folder path. Not checked to exist; a missing folder just has no opt-out file.
    '''
    cwd = payload.get("cwd")
    return environ.get("CLAUDE_PROJECT_DIR") or (cwd if isinstance(cwd, str) else "") or os.getcwd()


def opted_out(root):
    '''Say if `.caveman.json` in `root` turn the skill off.

    True ONLY when file hold a JSON object with `"enabled": false` (the real boolean). No file,
    unreadable file, broken JSON, or any other value give False, so the reminder still go out.
    `utf-8-sig` read a file with or without a byte order mark, so a file saved on Windows work.

    Args:
        root: project folder from `project_root`.

    Returns:
        bool: True means print nothing.
    '''
    try:
        with open(os.path.join(root, OPT_OUT), encoding="utf-8-sig") as handle:
            config = json.load(handle)
    except (OSError, ValueError, RecursionError):
        return False
    return isinstance(config, dict) and config.get("enabled") is False


def skill_body(text):
    '''Give back the body of `SKILL.md`: everything after the YAML front matter.

    How cut work: file start with a `---` line? Then front matter run up to the next line that
    is just `---`; both fence lines and all between go away. File NOT start with `---`? Then
    there is no front matter, and the whole file is body. A `---` line deeper in the body (a
    Markdown rule) is left alone, because only a fence on line 1 open front matter.

    Args:
        text: whole `SKILL.md` as str. Windows line ends (CRLF) are fine; they get made LF first,
            so the model see the same text on every OS.

    Returns:
        str: the body, blank lines at both ends cut. Starts with `# Caveman Comments` in the
        real skill.

    Raises:
        ValueError: front matter open but never close, or `SECTION_START` is missing, or
            `SECTION_END` does not come after it. Caller turn that into "inject nothing" and a
            stderr line. Hook rather say nothing than push a broken half skill.
    '''
    text = text.replace("\r\n", "\n")
    fence = FRONT_MATTER_FENCE + "\n"
    if text.startswith(fence):
        # Look for "\n---\n" from char 3 (the newline that end line 1), so the open fence can
        # not count as its own close. Empty front matter ("---\n---\n") still work: close
        # fence start right at char 3. +len("\n---\n") skip the close fence and its newline.
        close = "\n" + fence
        text = text[text.index(close, len(FRONT_MATTER_FENCE)) + len(close):]
    body = text.strip()
    # Only a check. `index` raise ValueError when a marker is gone, and that is the point.
    body.index(SECTION_END, body.index(SECTION_START))
    return body


def build_context(event, path, text):
    '''Make the words to inject for one event.

    Args:
        event: one of `EVENTS`.
        path: how to name `SKILL.md` in the text (as given; not made absolute).
        text: whole `SKILL.md`.

    Returns:
        str: for SessionStart and SubagentStart, `WRAP_OPEN`, `SESSION_HEAD`, the whole body,
        `SESSION_TAIL` and `WRAP_CLOSE`, with blank lines between the middle three. For
        UserPromptSubmit, `PROMPT_TEXT` with the path filled in.

    Raises:
        ValueError: from `skill_body` when `SKILL.md` is broken. Raised for UserPromptSubmit
            too, even though its text does not use the body, so every event go quiet together
            on a broken install, and the stderr line show up on the very next message.
    '''
    body = skill_body(text)
    if event == "UserPromptSubmit":
        return PROMPT_TEXT.format(path=path)
    return (WRAP_OPEN + "\n" + SESSION_HEAD.format(path=path) + "\n\n" + body + "\n\n" + SESSION_TAIL + "\n"
            + WRAP_CLOSE)


def parse_args(argv):
    '''Read `[EVENT] [--skill PATH]` from argv by hand.

    Why not `argparse`? On a bad arg, `argparse` exit with code 2, and exit 2 on
    UserPromptSubmit throw away the user's message. This one never exit.

    Args:
        argv: list of str, without the program name.

    Returns:
        tuple (event or None, skill path or None, list of args it did not know).
    '''
    event, skill, unknown = None, None, []
    rest = list(argv)
    while rest:
        arg = rest.pop(0)
        if arg == "--skill" and rest:
            skill = rest.pop(0)
        elif not arg.startswith("-") and event is None:
            event = arg
        else:
            unknown.append(arg)
    return event, skill, unknown


def plugin_command(event):
    '''Give back the shell command line the marketplace entry use for `event`.

    Shape: `python3 -I -c "<INLINE_PROGRAM>" EVENT "${CLAUDE_PLUGIN_ROOT}"`. Claude Code
    swap `${CLAUDE_PLUGIN_ROOT}` for the plugin cache folder, which hold `SKILL.md`.
    '''
    return 'python3 -I -c "{}" {} "${{CLAUDE_PLUGIN_ROOT}}"'.format(INLINE_PROGRAM, event)


def plugin_hooks():
    '''Give back the `hooks` value for the marketplace entry, as a dict.

    One matcher group per event, no `matcher` key, so SessionStart fire for every start kind
    (startup, resume, clear, compact) and SubagentStart for every helper type. Ug paste
    `json.dumps(plugin_hooks(), indent=2)` into `.claude-plugin/marketplace.json` after Ug
    change `INLINE_PROGRAM`; a test check they match.
    '''
    return {event: [{"hooks": [{"type": "command", "command": plugin_command(event), "timeout": TIMEOUT}]}]
            for event in EVENTS}


def main(argv=None, stdin=None, stdout=None, stderr=None, environ=None):
    '''Run the hook once: read payload, check off switch, print context JSON.

    Args:
        argv: args without program name. None mean `sys.argv[1:]`.
        stdin, stdout, stderr: text streams. None mean the real ones. Tests pass fakes.
        environ: env var map. None mean `os.environ`.

    Returns:
        int: always 0. See module doc for why exit 2 must never happen.

    Side effects: one JSON line on stdout when the hook has something to say; one line on
    stderr when something is wrong. Reads `SKILL.md` and maybe `.caveman.json`. Writes no file.
    '''
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    stderr = sys.stderr if stderr is None else stderr
    environ = os.environ if environ is None else environ
    event, skill, unknown = parse_args(sys.argv[1:] if argv is None else argv)
    if unknown:
        # Odd args do not stop the hook. Say so, then carry on with what made sense.
        stderr.write("caveman-comments hook: ignored arguments: {}\n".format(" ".join(unknown)))
    payload = read_payload(stdin)
    if event is None:
        event = payload.get("hook_event_name")
    # Event not one of ours (or none at all)? Stay quiet. Owner approved only `EVENTS`.
    if event not in EVENTS:
        return 0
    if opted_out(project_root(payload, environ)):
        return 0
    path = default_skill_path() if skill is None else skill
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read(READ_CAP)
        context = build_context(event, path, text)
    except (OSError, ValueError) as error:
        # No file, no read right, bad UTF-8, or heads renamed. Print nothing on stdout, so host
        # add no half text. Agent still work, just with no reminder. Ug see this line in the
        # host's hook debug output; fix path or heads, then it come back.
        stderr.write("caveman-comments hook: no usable rules in {}: {}\n".format(path, error))
        return 0
    stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": context}}) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
