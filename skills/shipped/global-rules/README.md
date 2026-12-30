<p align="center"><img src="assets/hero.svg" width="100%" alt="global-rules: short, sorted reports. English first, Thai when asked and the right words for a rough prompt."></p>

# global-rules

The rules that hold in every th3-skills job.

| Sub-skill | What it does |
|---|---|
| [`report-style`](report-style/SKILL.md) | The result first, the rest sorted by importance, short plain sentences. English by default, Thai only when asked. Built from caveman, humanizer and kien-thai |
| [`prompt-brief`](prompt-brief/SKILL.md) | The translator between you and the AI: it works from your rough words, then teaches the exact terms and a better sentence, from a word bank for design, games, interfaces and systems. Know the word, and you have more control. Also writes full prompts for Codex, Cursor and image AIs |

The plugin prints [`session.md`](session.md) at the start of each Claude Code session. Put an empty
`.no-global-rules` file in a project's root to turn that off there.

On each message that could be a work request, a hook reminds the agent to end with the exact words and a better sentence. It never changes or stores
your message. `.no-global-rules` turns it off as well; an empty `.no-prompt-brief` turns off only this hook.

To keep AI attribution out of a project's commits and PRs, merge
[`claude-template/settings.json`](claude-template/settings.json) into its `.claude/settings.json`.

```
npx skills@latest add th3r-dev/th3-skills --skill global-rules
```

Thai mock data now lives in [thai-mock-naming in tubsub](https://github.com/th3r-dev/tubsub).
