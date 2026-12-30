# Architecture: <product or system>

Approved: <user YYYY-MM-DD, what they picked; or assumed, why nobody could answer>
Challenged by: <fresh, who read it; or user; or nobody, why>

Fill every section. Each requirement id in the spec is written out in one Owns cell. A PoC file is in the product only
when it is listed under Code.

## Setup

| Question | Answer | Decided by |
|---|---|---|
| Platform and hosting | <where it runs, and the budget a month> | <user or assumed> |
| Stack | <language, framework, and the starter it begins from> | <user or assumed> |
| Data store | <where data lives, or none> | <user or assumed> |
| Users and sign-in | <each kind of user and what differs for it, how they sign in, which roles> | <user or assumed> |
| UI languages | <which, or no UI> | <user or assumed> |
| Repo and CI | <where the code lives, what CI runs> | <user or assumed> |
| The PoC | <kept read-only, archived or deleted; or there is none> | <user or assumed> |

## Context

<Who uses it, what it talks to, what it replaces.>

## Parts

| Part | Does | Owns | Interface |
|---|---|---|---|
| <name> | <one job> | <FR-1, KEEP-2> | <what the others call, and what they get back> |

## Data

<Each thing stored: the part that writes it, how long it is kept, who may read it, how it changes between versions. Or none.>

## Interfaces

<Each boundary: who calls whom, what goes in and out, how it fails and what the caller does then.>

## Quality targets

| Target | Number | Checked by |
|---|---|---|
| <first screen on a phone> | <seconds> | <test or command> |

## Deployment

<Environments, how a release goes out and how it is undone, what is backed up.>

## Decisions

| Question | Chosen | Instead of | Why |
|---|---|---|---|
| <an open choice> | <what was taken> | <the other option> | <the reason> |

## Challenge

| Objection from the reader | What changed, or why not |
|---|---|
| <what they found> | <answer> |

## Code

Both folders are read from the project root. Product file and Tests are read from the product folder, PoC file from the PoC's.

PoC code: <folder of the PoC or spike, or none>
Product code: <folder the product is built in, outside the PoC>

| Product file | PoC file | Part | Tests | Why |
|---|---|---|---|---|
