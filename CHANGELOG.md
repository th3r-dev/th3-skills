# Changelog

Each version here is a [GitHub release](https://github.com/th3r-dev/th3-skills/releases) from 5.3.0 on. Older versions are the
`release:` commits on `main`.

## 5.3.0

- **global-rules:** new `prompt-brief`, a translator between you and the AI. It works from a rough request in your own words, then teaches up to three exact terms and a better sentence to use next time. It writes a full brief only for another AI. #161
- **Releases:** every version now has a tag, notes and one zip per shipped skill, so you can stay on a version or go back to one.

**Before you update**

- `prompt-brief` adds a hook that runs on every message, on by default. In [the benchmark](https://github.com/th3r-dev/th3-skills/blob/v5.3.0/skills/shipped/global-rules/prompt-brief/examples/gold-landing/README.md) a rough request took about 38 seconds longer and cost about $0.21 more with it on. An empty `.no-prompt-brief` file in a project's root turns it off there.
