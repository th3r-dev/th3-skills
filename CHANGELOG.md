# Changelog

Every version of the th3-skills plugin, newest first. Each one is also on the [releases page](https://github.com/th3r-dev/th3-skills/releases).

The number says what an update does to you:

- **First number (6.x.x):** something was removed, renamed or moved. Read the notes before you update.
- **Second number (x.3.x):** a new skill or a new behaviour.
- **Third number (x.x.0):** a fix, or a small change.

Not every version followed this: 3.1.0, 5.0.3, 5.1.0 and 5.3.2 also moved or renamed a skill.

## 6.3.0 (2027-01-02): plans shows what a rework removes

- **plans:** ask whether work is duplicated, or what a rework removes, and each row shows today, after, what goes and what stays. The page opens locally, not as a claude.ai artifact unless you ask. #182

**Before you update**

- `plans` now waits for your answer before a rework removes anything, even on an unattended run.

## 6.2.0 (2026-12-31): plans tracks its work and checks design and architecture

- **plans:** a request is sorted into an idea to prove, a large build or a change to a shipped feature. Tasks and test results stay in the project, under `work/plans/<slug>/`, kept by `track.py`. A ticket is optional: `plans` asks once and the default is no. #176
- **plans, design:** work with new or reworked screens closes only after its design check: approved colours and parts, every screen benched at three widths, nothing out of date. `design` now covers the whole product, from the system and user flow to the report. A working PoC with screens leads to a product plan of its own. #177
- **software-engineer:** a new `system-design` sub-skill writes `ARCHITECTURE.md` with the choices you make, before product code. For a product built from a PoC, or work that grows the system, the tracker won't start building until it passes, and PoC code reused in the product has to be listed. A sources list helps pick light, maintained packages. #178
- **plans:** a plan's questions can be answered on a local page. You step through them, see a countdown, and the answers go back to the agent. Settings go in `review.toon`. #179
- **security-team:** the ARTEX facts are corrected, the harness no longer sends the `allow` rule that stopped ARTEX recording other assets, and every example keeps the panel on this machine. #173
- **artex (in progress):** new and run only when you call it, for ARTEX on your own systems. Anything but this machine and the lab needs a scope file. #173
- **global-rules:** a `.claude` settings template turns off AI attribution in commits and PRs. #171
- **software-engineer:** the no-comments hook skips its whole-repo check after commands that only read. #172

**Before you update**

- `plans` now puts the spec, tasks and reports under `work/plans/<slug>/`, not the project root.
- A test evidence check (`qa/verify.md`) from an earlier version reads as out of date once. Run the check again.
- The new design and architecture checks can stop a build. `--no-design "<why>"` and `--no-architecture "<why>"` skip one, and the report says so.

## 6.1.0 (2026-12-29): exact words and output language in reports

- **global-rules report-style:** reports now name the exact thing (`1.4.2` is a version, `c3e2c87` is a commit, `web-api:1.4.2` is an image) and never use a word that then needs "X here means Y". One language per message, English by default; open-weight models that slip into Chinese get translated back. The supported output languages are English, Thai and Chinese, with `tubsub`'s `--lang` guard. Loaded at session start through `session.md`.
- **th3-skills front door:** "which word should I use" for a technical term, in Thai or English, routes to [tubsub](https://github.com/th3r-dev/tubsub).

## 6.0.1 (2026-12-23): plans builds through flow-coder

- **plans:** Phase 2 builds through `flow-coder`, with `flow.md` written before any code. The SRS lists where each value comes from, and adding one more item to any list must need only a data change. A planned build used to ship one code path per region (#166).
- **software-engineer:** the no-comments hook also runs after Bash and checks the lines that command added. Before, code written through Bash was never checked. `no_comments.py` names a missing path, or one outside the current folder, and exits 2 instead of reporting "no comments" (#166).
- **agent-kit rag:** `init` writes the claude-obsidian v1 marker and `.raw/`, so the plugin can use the same vault. Re-running `init` upgrades the old marker it used to write and keeps any other marker. For an existing vault, run `vault.py init --vault DIR` once (#167).

## 6.0.0 (2026-12-23): Thai and English writing moves to tubsub

- **global-rules:** `thai-mock-naming` is gone from this plugin. It now lives in [tubsub](https://github.com/th3r-dev/tubsub), next to the skill that writes Thai and English work text. The rules did not change.
- **Every skill that writes prose** (documentation, mom-report, marketing, social-media, qa, devops, release-docs, design, security-team) now uses `tubsub` for Thai and English. They used to point at `kien-thai` and `humanizer`. tubsub keeps work terms as the team says them (`ticket`, never `ตั๋ว`) and has a checker. Long Thai blog posts can still add `kien-thai`.
- **Repo hooks:** the mock-name check on every edit and the `thai-mock-names` pre-commit hook are removed here. tubsub ships both hooks.

**Before you update**

- Install tubsub: `/plugin marketplace add th3r-dev/tubsub`, then `/plugin install tubsub@tubsub`. Without it, the prose rules above fall back to the agent's memory.
- If you installed only that skill, `--skill thai-mock-naming` from th3-skills no longer works. Use `npx skills add th3r-dev/tubsub --skill thai-mock-naming`.
- If a project uses the `thai-mock-names` pre-commit hook, point its `repo:` at `https://github.com/th3r-dev/tubsub`.

## 5.3.2 (2026-12-21): cross-agent-skills moves into agent-kit

- **agent-kit:** `cross-agent-skills` is now its `cross-agent` sub-skill. The rules did not change. The plugin has nine skills instead of ten.
- **agent-kit:** a shorter description, so none of its trigger words are cut off.

**Before you update**

- With the full plugin there is nothing to do, except that `/th3-skills:cross-agent-skills` is gone. Use `/th3-skills:agent-kit`.
- If you installed only that skill, `--skill cross-agent-skills` no longer works. Use `--skill agent-kit`.
- This moves a skill, which would normally raise the first number. It is 5.3.2 because everything in it still ships with the plugin.

## 5.3.1 (2026-12-21): skill descriptions every tool can read

- **design, marketing, software-engineer:** five sub-skills had a description that strict tools could not read, so those tools could skip them. `design/core`, `marketing/listing`, `marketing/social-media/blog-cover`, `containers/images` and `containers/security-audit` now load everywhere. Their wording did not change.
- **plans:** the same fix in its `plan-tick` command template. If you copied that template into a project, copy it again.
- **Release notes:** the steps to change version now work when you already have the plugin. Before, they left you on the version you had.
- A check on every pull request stops this from coming back.

Nothing else to do when you update from 5.3.0.

## 5.3.0 (2026-12-21): prompt-brief and the releases page

**New**

- **global-rules:** `prompt-brief`, a translator between you and the AI. It works from a rough request in your own words, then teaches up to three exact terms and a better sentence to use next time. It writes a full brief only for another AI. #161
- **Releases:** every version now has a tag and notes, and from 5.3.0 on one zip per shipped skill, so you can stay on a version or go back to one. #162

**Before you update**

- `prompt-brief` adds a hook that runs on every message, on by default. In [the benchmark](https://github.com/th3r-dev/th3-skills/blob/v5.3.0/skills/shipped/global-rules/prompt-brief/examples/gold-landing/README.md) a rough request took about 38 seconds longer and cost about $0.21 more with it on. An empty `.no-prompt-brief` file in a project's root turns it off there.

**Why this is 5.3.0**

- The skills have carried a version number since 1.0.0 on 27 October 2026. It was only written inside the plugin's files, so the releases page stayed empty.
- The version before this one is 5.2.0. This one adds a skill and removes nothing, so only the second number goes up.
- It is version 5 because `game-dev` moved out to [th3 Game Studio](https://github.com/th3r-dev/th3-game-studio) in 5.0.0.
- All 25 earlier versions are listed in [the changelog](https://github.com/th3r-dev/th3-skills/blob/main/CHANGELOG.md).

**Everything in this version**

| Skill | What it does | Inside |
|---|---|---|
| `th3-skills` | The front door: reads the task and sends it to the right skill | |
| `plans` | Takes a loose idea to a tested pull request | poc-spec-driven-builder |
| `design` | Screens, flows and banners, with a check before hand-over | core, flow, banner-design, ref-library |
| `software-engineer` | Building, testing, shipping and running software | devops, qa, containers, dependency-vuln-explainer, release-docs, flow-coder, i18n |
| `documentation` | Documents, meeting minutes, man-day reports and PDFs | doc-style, mom-report, manday-evaluation, pdf-operations |
| `marketing` | Strategy, prices, listings, posts and a product's first run | strategy, pricing, listing, social-media, onboarding |
| `agent-kit` | Runs several agents without wasting tokens | cost, prompt-cache, team, rag, persist |
| `global-rules` | The rules that hold in every job | report-style, prompt-brief, thai-mock-naming |
| `cross-agent-skills` | Makes a skill work in Codex, Cursor, Gemini CLI and others | |
| `security-team` | Security checks on your own systems, only when you call it | |

## 5.2.0 (2026-12-20): you pick the design first

- **design, plans:** you pick the design before the build, from a board of working directions. The choice is saved in `design/system.toon`, and `system.py` fails code that leaves it. #157
- **design:** motion is part of the design, and `motion.py` finds a page that stays still. #158
- **design:** references start away from the usual answer. #159

**Before you update:** a `system.toon` that isn't `kind: tool` needs more fields. A build without an approved design stops to ask.

## 5.1.0 (2026-12-20): global rules, English and Thai

- **global-rules:** new skill, one report style for every job. #153
- **design:** each action gets the form its job needs, and the page structure is planned. #154
- **qa, design, flow-coder:** test ids are decided together with the screen. #151, #152
- **design, software-engineer:** English and Thai from the first screen, with the new `i18n` sub-skill. #150

**Before you update:** `thai-mock-naming` moved into `global-rules` and no longer installs by itself. The plugin prints nine lines of rules when a session starts; an empty `.no-global-rules` file turns that off.

## 5.0.3 (2026-12-20): a library of design references

- **design:** new `ref-library`, 134 brand DESIGN.md files and the taste-skill kit. #148
- `thumbnail-keyart` moved to th3 Game Studio.

## 5.0.2 (2026-12-20): goalcup kit can carry design

- **goalcup (in progress):** its kit can carry `design`. The shipped skills did not change. #146

## 5.0.1 (2026-12-20): event-setup, in progress

- **event-setup (in progress):** new, sets up a project from an event's official rules.
- **goalcup (in progress):** its kit can carry chosen skills. The shipped skills did not change. #143

## 5.0.0 (2026-12-20): game-dev moves to th3 Game Studio

**Breaking:** `game-dev` left this plugin. It now ships in [th3 Game Studio](https://github.com/th3r-dev/th3-game-studio). Every other skill stayed.

## 4.13.0 (2026-12-20): persistent mode

- **agent-kit:** persistent mode works without questions until its checks pass. It adds two hooks that do nothing unless a goal is open. #137
- **goalcup (in progress):** new. #138
- The last version with `game-dev`.

## 4.12.0 (2026-12-19): research first, before/after pairs

- **documentation:** checks how a type of document is normally written first, and gains a BCP / DR plan. Documents get a version only when you ask. #134
- **design:** a page that scores below 8 stops and asks. #126
- **flow-coder:** every case is run on the real app. #108
- **qa:** before/after pairs are read as one picture, and reports use a tester's wording. #132, #135

## 4.11.0 (2026-12-17): QA report as a workbook

- **qa:** the evidence report is a workbook with a summary, open items and captioned screenshots. The build stops on a step with no evidence. #129
- **qa:** paths read from export files stay inside the output folder. #128

## 4.10.0 (2026-12-17): first-run setup and marketing onboarding

- **th3-skills:** routes to `security-team`, and checks uv, git and gh on the first call in a project. #122, #123
- **marketing:** new `onboarding`, for planning a product's first run. #124

## 4.9.0 (2026-12-16): real screenshots only in QA

- **qa:** a screenshot must be a capture of the app, never a drawn card. #118
- **qa, agent-kit:** cheaper rounds of evidence. #119

## 4.8.0 (2026-12-16): QA evidence that proves the feature

- **qa:** evidence that proves the feature, and test design that starts from the business. #114, #115, #116

## 4.7.0 (2026-12-16): no comments in code, checked by a hook

- **software-engineer:** the no-comments check runs as a hook in every project; a `.allow-comments` file turns it off. #109
- **design:** lists what a project already has before anything is drawn. #110
- **containers:** `smoke.py` proves that a stack really runs. #111

## 4.6.0 (2026-12-15): run and secure a server

- **containers:** new `server`, runs a stack on one host. #104
- **devops:** new `server-setup`, secures a fresh Linux server. #105

## 4.5.0 (2026-12-15): meeting minutes and man-days

- **documentation:** PDF by default, plus the new `mom-report` and `manday-evaluation`. #96, #97, #98

## 4.4.0 (2026-12-13): flow-coder and security-team

- **software-engineer:** new `flow-coder`. #90
- **security-team:** new, runs only when you call it. #92
- **agent-kit:** agents no longer sit idle on a wait. #91

## 4.3.0 (2026-12-11): reports cut for each reader

- **documentation:** the same facts cut for each reader, and a new page for each section. #86, #87

## 4.2.0 (2026-12-11): system diagrams

- **devops:** new `system-diagram`. #82
- **design:** a review board for banner variants. #80
- **agent-kit:** web research goes through incsact. #81

## 4.1.0 (2026-12-08): design from a short prompt

- **design:** builds from a short prompt, and `glance.py` reports generic-looking design and access faults. An unwaived finding now fails the check. #75

## 4.0.0 (2026-12-01): software-engineer takes in devops, qa and containers

**Breaking:** `devops`, `qa`, `containers` and `dependency-vuln-explainer` no longer install on their own. Install `software-engineer`. #70

- **design:** a screen must be understood at a glance. #71
- No comments in code, in every skill.

## 3.2.0 (2026-11-27): the th3-skills front door

- **th3-skills:** new front door that sends a task to the right skill. #64

## 3.1.0 (2026-11-27): plans, from idea to pull request

- **plans:** new, takes an idea to a pull request. Use `--skill plans` in place of `--skill poc-spec-driven-builder`. #61
- **cross-agent-skills, software-engineer:** moved from in progress to shipped. #61

## 3.0.0 (2026-11-24): shipped and in-progress folders

- Skills are split into `shipped/` and `in-progress/` folders, so every path changed. #51
- **agent-kit:** the agent team loop. #51
- **game-dev:** lessons from a shipped Roblox game, and building with agents. #52, #54, #58

## 2.0.0 (2026-11-15): agent-kit and documentation

**Breaking:** `prompt-cache-kit` became part of `agent-kit`. `doc-style-builder` and `pdf-operations` became part of `documentation`. #24

Added under the same number, up to 23 November:

- **design** and **marketing** as groups of sub-skills. #28
- **game-dev:** Roblox, modeling, effects and game interfaces. #30, #34, #43, #45
- **software-engineer:** started with `release-docs`. #47
- **agent-kit:** `team` and `rag`.

## 1.0.0 (2026-10-27): the first plugin

- The first version that installs as a plugin. #5

Added under the same number, up to 15 November:

- `dependency-vuln-explainer`, `design-core`, `design-flow`, `qa` and `devops`. #6, #8, #14
- An icon and an animated picture for every skill. #18, #20
