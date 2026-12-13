# Integrations

| Tool | Option | Setup |
|---|---|---|
| Claude | Skill (recommended) | Zip the `claude-skill/genai-assurance` folder and upload it under your Claude skills settings, or copy it to `~/.claude/skills/` for Claude Code |
| Claude | Project | Create a Project, paste the "Instructions to paste" block from `chatgpt-custom-gpt.md` into its instructions, and add the same knowledge files |
| ChatGPT | Custom GPT | [chatgpt-custom-gpt.md](chatgpt-custom-gpt.md) |
| Gemini | Gem | [gemini-gem.md](gemini-gem.md) |
| Any assistant | Paste a prompt | [../prompt-kits](../prompt-kits/) |
| Any API | Python CLI | `gak run ... --provider anthropic | openai | gemini` (see main README) |

The Claude skill's `references/` folder holds copies of the four prompt kits. If you edit a kit, run `python scripts/sync_skill.py` to copy it across.
