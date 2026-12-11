# th3r workspace: system design (DRAFT, for review)

A personal workspace site on Cloudflare: who I am, what I have shipped, what I am playing with, and
how to hire me. Status: **proposal**. Nothing is built yet; every choice marked *(assumption)* is open.

![Container view](th3r-workspace.png)

## 1. Goals

- One place for: **me**, **work**, **projects**, **playground**, **achievements**, **hire**.
- Content lives in git as Markdown/MDX, the same way the rest of my work does. No CMS to log in to.
- Playground demos run live, each in isolation, so a broken toy never takes the site down.
- Runs on the Cloudflare free / Workers Paid tier, one deploy per push, no servers to patch.
- Client work is shown **without client names, hosts or data** (same rule as th3-skills).

## 2. Sitemap

| Route | What it shows | Source |
|---|---|---|
| `/` | one-line intro, 3 featured projects, latest achievement, a hire button | composed from the sections below |
| `/me` | bio, stack, how I work, timeline | `content/me.mdx` |
| `/work` | case studies: problem, what I built, result; client anonymised | `content/work/*.mdx` |
| `/projects` | repos and tools (th3-skills, games, utilities) with stars, last commit | `content/projects/*.mdx` + GitHub API (cached) |
| `/playground` | live demos, each opens `play.<domain>/<slug>` | `content/playground/*.mdx` + one Worker per demo |
| `/achievements` | certificates, awards, talks, milestones, OSS numbers | `content/achievements.toon` + GitHub stats |
| `/hire` | services, availability, rate range, contact form | `content/hire.mdx` + form -> D1 + email |
| `/now` | what I am doing this month *(assumption)* | `content/now.mdx` |
| `/admin` | leads inbox, form spam log | D1, behind Cloudflare Access |

## 3. Architecture (container view)

| Container | Cloudflare product | Job |
|---|---|---|
| Edge | DNS · WAF · Turnstile · Access | TLS, bot check on the hire form, `/admin` locked to my identity |
| Site Worker | Workers + Static Assets (Astro SSR) *(assumption: Astro)* | every page; static where possible, SSR only for `/hire`, `/admin`, live stats |
| D1 | D1 (SQLite) | `leads`, `achievements_cache`, `form_events` |
| R2 | R2 bucket + Images transformations | media, resume PDF, demo screenshots |
| KV | Workers KV | cached GitHub stats and repo cards, refreshed by a Cron Trigger every 6 h |
| Playground | one Worker per demo on `play.<domain>/<slug>`, Durable Objects only for realtime demos | isolation: own deploy, own limits |
| Email | Email Routing + Email Workers (`send_email` binding) | new lead -> my inbox |
| GitHub | repo `th3r-workspace` + Actions | content and code; Actions runs checks then `wrangler deploy` |
| Analytics | Web Analytics (cookieless) | page views without a cookie banner |

Request paths:

1. Visitor -> Edge -> Site Worker -> static asset (most pages) or SSR with KV / D1 reads.
2. Hire form: browser -> Turnstile token -> Site Worker validates token -> insert into D1 -> Email Worker -> inbox.
3. Cron Trigger (Site Worker `scheduled`) -> GitHub REST API -> KV (stats, repo cards).
4. Push to `main` -> Actions: lint, type-check, Playwright smoke, `wrangler deploy` for the site and any changed demo.
5. `/admin` -> Access policy (my email, one-time PIN) -> Site Worker -> D1.

## 4. Data model (D1)

```sql
create table leads (id integer primary key, created_at text not null, name text not null,
  email text not null, kind text check (kind in ('project','contract','fulltime','other')),
  budget text, message text not null, status text not null default 'new');
create table form_events (id integer primary key, at text not null, ip_hash text not null,
  outcome text not null);
create table achievements_cache (key text primary key, payload text not null, refreshed_at text not null);
```

`ip_hash` is a salted hash, never the raw IP. Leads older than 12 months are deleted by the cron *(assumption)*.

## 5. Repo layout

```
th3r-workspace/
  apps/site/            Astro + @astrojs/cloudflare, wrangler.jsonc (D1, R2, KV, send_email bindings)
  apps/playground/<slug>/   one Worker each, its own wrangler.jsonc, route play.<domain>/<slug>*
  content/              me.mdx · work/ · projects/ · playground/ · achievements.toon · hire.mdx · now.mdx
  migrations/           D1 SQL
  .github/workflows/    ci.yml (checks) · deploy.yml (site + changed demos)
```

## 6. Plan

| Phase | Delivers | Done when |
|---|---|---|
| 0 Setup | domain on Cloudflare, repo, Astro skeleton, deploy pipeline | `main` push deploys a hello page |
| 1 Me + Work + Projects | three static sections from MDX, GitHub repo cards from KV | Lighthouse >= 95, no layout shift |
| 2 Hire | form with Turnstile, D1 insert, email to inbox, `/admin` behind Access | a test lead lands in D1 and in the inbox; a bot submit is rejected |
| 3 Achievements | achievements list + live OSS numbers from cron | stats refresh without a deploy |
| 4 Playground | index + first 2 demos as separate Workers | a demo can crash without touching the site |
| 5 Polish | `/now`, OG images per page, RSS, Web Analytics | social preview renders for every route |

## 7. Risks and limits

- **Workers free tier**: 100k requests/day and 10 ms CPU; playground demos that do real work need Workers Paid.
- **D1 is a single region primary**: fine for a lead inbox, not for anything chatty.
- **Email Workers** send only to verified destination addresses, which fits "notify me", not "mail the lead back".
- **Client confidentiality**: `/work` pages go through the same no-names check as th3-skills before publish.

## 8. Open questions for review

1. Domain name: `th3r.dev`, or another one?
2. Framework: Astro (proposed) or Next.js on OpenNext?
3. Should `/hire` show a rate range, or only "ask me"?
4. Which playground demos go first: games, design tools, th3-skills demos?
5. Thai and English, or English only?
6. Keep a `/now` page and a blog, or leave both out for v1?
