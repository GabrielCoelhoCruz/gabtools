# agentstat

Counts tool calls, tool errors and skills in Claude Code transcripts, by tool, project and day. It only reads files.

```sh
agentstat                 # your Claude Code history
agentstat --top 0 DIR     # every row, for one folder or file
agentstat -w              # how long the agents waited, by tool and by shell command
```

A call copied into a resumed session counts once.

A wait runs from the call to its answer, so it includes a permission prompt and calls that ran before it in the same step. A shell command is shown under its first program, if that is on the list in `shell.blood`, and otherwise as `(other)`. Nothing is ever shown of the command itself, since it can hold secrets. A command that runs `sleep` counts as a pause, but not one that hands a `sleep` in quotes to another shell, such as `ssh`.

Part of [gabtools](../../README.md).
