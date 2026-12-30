# UI map

The console is embedded in the Go binary. Default address `http://127.0.0.1:8787`; first run is
`/setup` (one-time setup token printed at startup), then `/login`. The user name of the seeded
break-glass account is `ARTEX`.

## Sidebar

| Group | Pages |
|---|---|
| **Overview** | Dashboard · Chat |
| **Engagements** | Tasks · Findings · Assets · Asset Sync · Workspace |
| **Evidence** | Traffic · Browser · Tool Execution · LLM Recording |
| **AI & Tools** | LLM · Agent · Skill · Tools · MCP |
| **Guardrails** | Interception Rules · Asset Interception · Approval Records |
| **Administration** | Notifications · Chat bot · Logs · System Settings |

The **company switcher** in the sidebar filters the whole app to one company's scope.

## Task detail tabs

`Overview` · `Sessions` · `Graph` · `Findings` · `Assets` · `Coverage graph` · `Intercept` ·
`Report` · `Retests` · `Credentials` · `Broadcast`

## Which page answers what

| Question | Page |
|---|---|
| "is the task running, paused, done?" | Tasks list; task **Overview** |
| "what is the agent doing right now?" | task **Sessions** (live tool calls, SSE) |
| "what has been tried and why?" | task **Graph** (exploration graph: goal → intent → fact → finding) |
| "what is left in scope?" | task **Coverage graph** (and `/api/tasks/{id}/coverage`) |
| "what assets were found?" | **Assets**; **Asset Sync** (ScopeSentry import) |
| "did something ask for approval?" | **Guardrails → Approval Records**; task **Intercept** |
| "is this finding real / verified?" | **Findings**; task **Findings** (POE + verification badge) |
| "show the request/response" | **Evidence → Traffic**; finding detail |
| "what tools ran, what did the model see?" | **Evidence → Tool Execution**, **LLM Recording** |
| "export the report" | task **Report** tab |
| "did the fix hold?" | task **Retests** |
| "test accounts" | task **Credentials** |
| "steer the run" | **Chat** (main agent), task sessions, or **Broadcast** |
| "which LLM is this task using?" | **AI & Tools → LLM**; task preview via `/api/tasks/{id}/llm/resolution` |
| "system health and backend log" | **Administration → Logs**, **System Settings** |

## First-run order in the UI

1. **AI & Tools → LLM**: add and test a profile (base URL rule in
   [`install.md`](install.md)).
2. **Administration → System Settings**: concurrent workers (≥ 2 for rotation), noise profile,
   budgets, traffic retention.
3. Company switcher → **Manage companies**: create the company and its scope.
4. **Tasks → create** (see [`prompting.md`](prompting.md) for the fields).
5. Watch **Sessions**, **Graph**, **Coverage graph**; answer approvals when Turbo is off.
6. Read **Findings**, replay **Traffic**, export **Report**, confirm with **Retests**.
7. **Chat** to steer; **Tool Execution** / **LLM Recording** / **Logs** for the audit trail.
