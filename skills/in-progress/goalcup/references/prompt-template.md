# Prompt template

Copy the block into a file outside the project folder (`~/goal-prompt.txt`), fill the `<...>` parts, and
check it with `kit.py prompt ~/goal-prompt.txt`. goalcup puts its push block in front of it; do not paste
the push lines yourself. Keep it under 4,000 characters, with no `*` (starred text is reviewed as possible
hidden context) and no line that starts with `/`.

```text
This is a /goal Cup run: one prompt, then you work alone for 168 hours. Follow the goalcup-run skill
for the run's rules, and work in persistent mode with agent-kit (persist and cost). Nobody will answer
questions: research, decide, log the assumption, go on.

Goal: build <one-sentence product>, for <who>, so that <outcome they get>.

It is done when:
- <a user-visible behaviour, checkable by a command or an end-to-end test>
- <another>
- it runs from a clean clone with the steps in GOALCUP.md
- tests and the build pass on main

Stack and constraints: <language, framework, where it runs, what it must not depend on>.
Prepared for you: <accounts, keys in .env.local by name only, spending limits>. These are approved for
use; anything else is an owner step to log, not to take.

Ship it under the MIT License. Keep GOALCUP.md at the root current: what it is, how to run it, what
works, what does not yet. Commit and push to main often, at least hourly, and keep main working at
every push. Use only the skills in this session's own skills folder, and design for every screen.
When the checks pass early, pick the next most valuable improvement and keep going until
the deadline from goalcup time-left.
```

On a small plan, replace the last sentence with "Stop when the checks pass." For a rehearsal outside goalcup,
say there is no remote and no deadline.

What makes the difference is the "It is done when" list: each line becomes a `persist` check, so a vague
line becomes a check that can't fail or can't pass.
