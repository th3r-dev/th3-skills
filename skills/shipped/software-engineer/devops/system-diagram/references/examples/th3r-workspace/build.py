"""Build the th3r workspace board in the house style.

    uv run --no-project python build.py
    uv run ../../../../network-diagram/scripts/drawio_board.py export th3r-workspace.drawio --version 0.1.0 --out . --name "{title} {version}"
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts"))
import drawio_kit as K  # noqa: E402

b = K.Board("th3r workspace System Diagram", version="0.1.0", updated="11/12/2026")

b.group(300, 130, 1700, 1500, "", K.GREY)
b.bar(320, 158, 1660, "Cloudflare account  ·  zone th3r.dev (assumption)  ·  Workers Paid", K.AMBER)
b.text(1500, 128, 425, 26, "TLS full (strict) · HSTS · Bot Fight Mode", size=13, align="right")
b.icon(1930, 128, 44, 30, K.FIREWALL)

b.group(320, 175, 1660, 190, "Edge (zone settings)", K.GREY, size=15, align="right")
edge_row = {}
for k, (name, tech, line) in enumerate([
        ("DNS + TLS", "th3r.dev · play.th3r.dev", "Port: 443 (80 -> 443)"),
        ("WAF", "managed rules + rate limit", "/hire POST: 5 / min / IP"),
        ("Turnstile", "widget on /hire", "siteverify in Site Worker"),
        ("Access", "one-time PIN · my email", "Path: /admin/*"),
        ("Web Analytics", "cookieless beacon", "no cookie banner")]):
    edge_row[name] = b.node(340 + k * 330, 222, 290, 120, name, tech, line, size=18)

b.group(320, 385, 1660, 1230, "", K.GREEN)
b.text(540, 390, 460, 24, "Workers  ·  deployed by GitHub Actions", size=15, bold=True, color="#000033")
row = {}
for k, (name, tech, line) in enumerate([
        ("Site Worker", "Astro SSR + static assets", "Route: th3r.dev/*"),
        ("D1", "SQLite · leads, form_events", "Binding: DB"),
        ("KV", "GitHub stats, repo cards", "Binding: CACHE · TTL 6 h"),
        ("R2", "media · resume.pdf", "Binding: MEDIA · Images"),
        ("Cron Trigger", "scheduled() · every 6 h", "GitHub API -> KV"),
        ("Email Worker", "send_email binding", "new lead -> my inbox")]):
    row[name] = b.node(365 + k * 266, 445, 240, 130, name, tech, line, size=19)

routes = b.group(335, 640, 1630, 470, "Site Worker routes", K.GREEN, size=17)
for k, (route, source, mode) in enumerate([
        ("/", "featured projects · latest achievement", "static"),
        ("/me", "content/me.mdx", "static"),
        ("/work", "content/work/*.mdx · client anonymised", "static"),
        ("/projects", "content/projects + KV repo cards", "SSR · KV"),
        ("/playground", "content/playground/*.mdx", "static · links play.*"),
        ("/achievements", "achievements.toon + KV stats", "SSR · KV"),
        ("/hire", "form · Turnstile · D1 · email", "SSR · POST"),
        ("/now", "content/now.mdx (assumption)", "static"),
        ("/admin", "leads inbox · behind Access", "SSR · D1")]):
    r, c = divmod(k, 5)
    b.node(345 + c * 326, 690 + r * 200, 300, 160 if r else 160, route, source, mode, size=20)

play = b.group(335, 1140, 1630, 460, "Playground  ·  play.th3r.dev/<slug>  ·  one Worker per demo", K.GREEN, size=17)
for k, (name, tech, line, dashed) in enumerate([
        ("demo Worker", "own wrangler.jsonc", "Route: play.th3r.dev/<slug>*", False),
        ("Durable Object", "realtime demos only", "WebSocket · per room", False),
        ("demo assets", "R2 prefix play/<slug>/", "Binding: MEDIA (read)", False),
        ("+ demo", "copy apps/playground/_template", "", True)]):
    b.node(360 + k * 400, 1260, 360, 140, name, tech, line, size=19, dashed=dashed)
b.text(360, 1420, 1580, 60,
       "A demo crashing or hitting its CPU limit never touches th3r.dev: separate Worker, separate deploy, separate limits.",
       size=15, color="#000033")

b.icon(40, 155, 30, 60, K.USER)
owner = b.node(85, 140, 175, 90, "Me (owner)", "git push · /admin", size=15)
b.icon(40, 250, 30, 60, K.USER)
visitor = b.node(85, 237, 175, 90, "Visitors", "recruiters · clients", size=15)

inbox = b.node(2040, 465, 270, 90, "My inbox", "Email Routing destination", size=17)
api = b.node(2040, 370, 270, 85, "GitHub REST API", "repos · stars · commits", size=17)
gh = b.node(2040, 1330, 270, 120, "GitHub", "th3r-workspace repo", "Actions: checks -> deploy", size=17)

b.edge(visitor, edge_row["DNS + TLS"], "443", exit_=(1, 0.5), entry=(0, 0.5))
b.edge(owner, edge_row["Access"], "/admin", points=[(285, 200), (1475, 200)], exit_=(1, 0.66), entry=(0.5, 0))
b.edge(owner, gh, "git push", points=[(172, 112), (2325, 112), (2325, 1390)], exit_=(0.5, 0), entry=(1, 0.5))
b.edge(edge_row["DNS + TLS"], row["Site Worker"], "th3r.dev", exit_=(0.5, 1), entry=(0.5, 0))
for name in ("D1", "KV", "R2"):
    b.edge(row["Site Worker"], row[name], "bindings" if name == "D1" else "",
           points=[(545, 600), (365 + ["D1", "KV", "R2"].index(name) * 266 + 266 + 120, 600)], exit_=(0.75, 1), entry=(0.5, 1))
b.edge(row["Site Worker"], routes, "", exit_=(0.25, 1), entry=(0.0552, 0))
b.edge(row["Cron Trigger"], row["KV"], "write stats", points=[(1501, 428), (1017, 428)], exit_=(0.3, 0), entry=(0.5, 0))
b.edge(row["Cron Trigger"], api, "443", points=[(1597, 412)], exit_=(0.7, 0), entry=(0, 0.5))
b.edge(row["Email Worker"], inbox, "SMTP", exit_=(1, 0.5), entry=(0, 0.5))
b.edge(gh, play, "deploy", exit_=(0, 0.5), entry=(1, 0.5435))

out = b.save(HERE / "th3r-workspace.drawio", name="th3r workspace")
print(out)
