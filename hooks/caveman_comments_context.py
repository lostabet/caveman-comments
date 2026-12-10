#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
'''Context hook for Caveman Comments. It tell the agent the rules again, at the right moments.

What it do: host (Claude Code, or Codex if user wire it by hand) run this file when one of
three things happen:
    - SessionStart: new chat start, or old chat resume, clear, or compact.
    - SubagentStart: helper agent start. Helper does not see main chat, so it need rules too.
    - UserPromptSubmit: user send a message.

Each time, this file read the real `SKILL.md`, cut out the right part, and print one line of
JSON on stdout:
    {"hookSpecificOutput": {"hookEventName": EVENT, "additionalContext": TEXT}}
Host put TEXT in front of the model as extra context. That is all. It add words. It does NOT
check code, does NOT block anything, and does NOT change any file. Owner said yes only to
this kind of hook (Option 1 in `docs/ENFORCEMENT_GATE.md`). A `PostToolUse` or `Stop` checker
is NOT approved. Ug no add one here.

Which text for which event:
    - SessionStart and SubagentStart get the long text: the whole "Completion contract
      (mandatory)" part of `SKILL.md` (both mandatory goals: thorough documentation, and
      funny caveman voice a five-year-old can follow, with Ug in every instruction).
    - UserPromptSubmit get the short text: the `description:` line from the head of
      `SKILL.md`. Short, because this one run on EVERY user message, and long text there
      cost many tokens each turn.
Text come from `SKILL.md` each run, never from a copy here, so skill and hook never drift.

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

# Head line and stop line of the long text in `SKILL.md`. Long text is from START up to (not
# including) END. Ug rename either one in `SKILL.md`? Rename here and in `INLINE_PROGRAM` too,
# or hook find nothing and inject nothing (it say why on stderr).
SECTION_START = "## Completion contract (mandatory)"
SECTION_END = "**Apply it automatically.**"

# Front matter key that hold the short text. `SKILL.md` head is YAML between `---` lines.
DESCRIPTION_KEY = "description: "

# Most chars read from stdin and from `SKILL.md`: 1 MiB (1048576). Real payload and skill are a
# few KiB. Cap stop a runaway pipe or huge file from eating memory. Same number in
# `INLINE_PROGRAM`.
READ_CAP = 1024 * 1024

# File in project root that can turn the skill off. Same name `SKILL.md` "Leave alone" use.
OPT_OUT = ".caveman.json"

# First and last part of the long text. Path of `SKILL.md` go in `{path}`. Ug keep these free
# of double quotes, `$`, backticks and backslashes: same words sit in `INLINE_PROGRAM`, which
# live inside a shell double-quoted string, where those chars mean something.
SESSION_HEAD = ("Caveman Comments is active. Whenever you create, edit, fix, refactor or review source code, "
                "follow these mandatory rules from {path} and read that file in full before you write comments.")
SESSION_TAIL = ("Chat replies, reasoning, executable code, identifiers, commit messages, READMEs and other "
                "standalone docs stay in normal English.")

# Short text for each user message. `{description}` is the skill's own `description:` line.
PROMPT_TEXT = "Caveman Comments reminder (full rules: {path}). {description}"

# Seconds the host wait for the hook before it give up. Hook just read one small file, so it
# end in well under 1 s; 10 s leave room for a slow disk or cold Python start.
TIMEOUT = 10

# Same job as `main()`, squeezed into `python3 -c` code for the marketplace entry. Args:
# argv[1] = event, argv[2] = plugin root (folder that hold `SKILL.md`). Rules for this text,
# because it sit inside "..." in a shell command line:
#   - NO double quote, `$`, backtick or backslash. Line breaks use `chr(10)`, CR uses `chr(13)`.
#   - One space indent, so the code stay short.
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
    " s=[l[13:] for l in t.split(chr(10)+'---'+chr(10),1)[0].splitlines() if l.startswith('description: ')][0]",
    " a=t.index('## Completion contract (mandatory)')",
    " k=t[a:t.index('**Apply it automatically.**',a)].strip()",
    "except (OSError,ValueError,IndexError):",
    " sys.stderr.write('caveman-comments hook: no usable rules in '+p+chr(10))",
    " sys.exit(0)",
    "if e=='UserPromptSubmit':",
    " x='Caveman Comments reminder (full rules: {path}). {description}'.format(path=p,description=s)",
    "else:",
    " x=('Caveman Comments is active. Whenever you create, edit, fix, refactor or review source code, "
    "follow these mandatory rules from {path} and read that file in full before you write comments.'.format(path=p)"
    "+chr(10)*2+k+chr(10)*2+'Chat replies, reasoning, executable code, identifiers, commit messages, READMEs and "
    "other standalone docs stay in normal English.')",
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


def skill_parts(text):
    '''Cut the short text and the long text out of `SKILL.md`.

    Args:
        text: whole `SKILL.md` as str. Windows line ends (CRLF) are fine; they get made LF first.

    Returns:
        tuple (description, contract):
            description: value of the `description:` line in the YAML head, as written.
            contract: text from `SECTION_START` up to `SECTION_END`, outer blank lines cut.

    Raises:
        ValueError: head has no `description:` line, or a section line is missing. Caller
            turn that into "inject nothing" and a stderr line.
    '''
    text = text.replace("\r\n", "\n")
    # Head is everything before the first "\n---\n", which close the YAML block. Body lines
    # that start with "description: " are NOT looked at, so a sample in the body can not win.
    head = text.split("\n---\n", 1)[0]
    found = [line[len(DESCRIPTION_KEY):] for line in head.splitlines() if line.startswith(DESCRIPTION_KEY)]
    if not found:
        raise ValueError("SKILL.md head has no description line")
    start = text.index(SECTION_START)
    contract = text[start:text.index(SECTION_END, start)].strip()
    return found[0], contract


def build_context(event, path, text):
    '''Make the words to inject for one event.

    Args:
        event: one of `EVENTS`.
        path: how to name `SKILL.md` in the text (as given; not made absolute).
        text: whole `SKILL.md`.

    Returns:
        str: long text for SessionStart and SubagentStart, short text for UserPromptSubmit.

    Raises:
        ValueError: from `skill_parts` when `SKILL.md` lost a needed part.
    '''
    description, contract = skill_parts(text)
    if event == "UserPromptSubmit":
        return PROMPT_TEXT.format(path=path, description=description)
    return SESSION_HEAD.format(path=path) + "\n\n" + contract + "\n\n" + SESSION_TAIL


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
