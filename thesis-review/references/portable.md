# Host capabilities

The model can be from any provider. Examples include GPT, Claude, Gemini, DeepSeek, Qwen, GLM, Kimi, ERNIE and Doubao. These are potential choices through your host, not a list of tested integrations. No provider SDK, key or endpoint is bundled.

- File access and Python: open SKILL.md and use project.py. Use the host model for reasoning. Report verified rules separately from candidates.
- Isolated sessions: follow panel.md for full Parallel and Committee. If unavailable, explain this before offering Deep.
- Trusted model command: panel.py can send selected excerpts to a command that accepts a UTF-8 prompt on stdin and returns a JSON array on stdout. Example from the installed skill directory, only after the user authorizes the command and data destination.

```sh
python3 scripts/panel.py reviewed/report.json --mode parallel -o opinions.json --adapter python3 scripts/bridge.py your-model-command
```

Replace your-model-command with an actual command. Each invocation must start a fresh model context. Do not pass keys as arguments. The command may contact an external service. The bridge never chooses a provider. The panel validates coverage and reference keys. A reviewer still needs to check meaning.
