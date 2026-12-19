<p align="center"><img src="assets/hero.svg" width="100%" alt="th3-skills: the front door to the toolkit. One command routes your task to the skill that owns it, plans by default for a build."></p>

# th3-skills

The front door to the whole toolkit. Read the task, route it to the skill that owns it — `plans` for a
build, `design` for UI, `qa` / `devops` for test and infra, and so on. It routes; the owning skill does
the work. It's the default way to start a job in any project that has th3-skills installed.

On the first call in a project it onboards: [`scripts/onboard.py`](scripts/onboard.py) checks for uv, git and gh and saves the result outside the repo, so it runs once per project per machine.

The routing table and rules are in [SKILL.md](SKILL.md).

```
npx skills@latest add th3r-dev/th3-skills --skill th3-skills
```
