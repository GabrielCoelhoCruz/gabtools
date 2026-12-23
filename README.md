# agentstat

Counts tool calls, tool errors and skills in Claude Code transcripts, by tool, project and day. It only reads files.

```sh
agentstat                 # your Claude Code history
agentstat --top 0 DIR     # every row, for one folder or file
```

A call copied into a resumed session counts once.

Build with `blood build agentstat.main -o ./agentstat`. Check with `blood test && blood check && blood lint`.
