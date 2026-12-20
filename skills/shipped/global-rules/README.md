<p align="center"><img src="assets/hero.svg" width="100%" alt="global-rules: short, sorted reports. English first, Thai when asked, and mock names that are fake on sight."></p>

# global-rules

The rules that hold in every th3-skills job.

| Sub-skill | What it does |
|---|---|
| [`report-style`](report-style/SKILL.md) | The result first, the rest sorted by importance, short plain sentences. English by default, Thai only when asked. Built from caveman, humanizer and kien-thai |
| [`thai-mock-naming`](thai-mock-naming/README.md) | Thai mock names, companies and ID data that are fake on sight, with a generator and a linter |

The plugin prints [`session.md`](session.md) at the start of each Claude Code session. Put an empty
`.no-global-rules` file in a project's root to turn that off there.

```
npx skills@latest add th3r-dev/th3-skills --skill global-rules
```

`thai-mock-naming` was a skill of its own until 5.1.0. Its scripts are now under
`skills/shipped/global-rules/thai-mock-naming/`; a hook or CI step that calls the old path needs the new one.
