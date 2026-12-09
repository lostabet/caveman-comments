# Safety

The software is provided as is, without warranty of any kind (see [LICENSE](../LICENSE)). **Use version control,
commit before you ask for changes, and read the diff.**

## The skill is instructions only

The skill is text that a model reads. Your agent edits your files with its own tools. This project does not watch,
check or undo those edits.

So a model may:

- write a comment that is wrong, or that loses a condition or limit when it is shortened;
- ignore the style, or apply it where it was not wanted, such as in an error message or a commit message;
- change code while it changes comments;
- rewrite a comment that something else reads, such as a tool directive.

The skill asks the agent to avoid these. It cannot make sure of it. Review comments as you would review code.

## What the skill asks the agent to leave alone

Shebang and encoding lines, license and SPDX headers, tool directives (`noqa`, `type: ignore`, `eslint-disable`),
generated-file markers, `TODO` labels, doc tags, URLs and commented-out code. Comments that are already there stay,
unless the agent changes the code they describe or you ask. In docstrings and doc comments, tags, types, parameter
names, functional metadata and executable examples stay exact. Error messages and other string literals stay in normal
English.

The prose of Python docstrings and doc comments (JSDoc, Javadoc, Doxygen, Go doc comments) is written in the caveman
voice. If your project publishes that prose as API documentation, the published pages will be in caveman speech too;
turn the skill off for that project if that is not what you want. Be careful also with directives from tools the list
does not name.

## Turning it off

Put `{"enabled": false}` in `.caveman.json` at the project root, or uninstall. The `.caveman.json` switch is also an
instruction to the model.

## The installer

The installer is the one program here. It checks every file before it writes any, does not overwrite files it did not
make or that you edited, puts files back when a write fails (or names those it could not), and refuses links inside a
project. Details: [INSTALL.md](INSTALL.md#care-taken-with-your-files). These checks lower risk; they do not prove an
install is safe on every system. Use `--dry-run` to look first.

## Untrusted code

A model can be misled by text in files it reads, including comments. Be careful with code you do not trust. A project
you did not write can also carry its own agent rules and a `.caveman.json`.

To report a security problem, see [SECURITY.md](../SECURITY.md).
