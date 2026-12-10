import { resolve, join, sep } from "node:path";

type Ref = { src: string; note: string };
type Variant = { id: string; style: string; art: string; final: string; phone?: string; bench?: string[]; pass?: boolean };
type Group = { id: string; name: string; intent: string; plan: string; refs: Ref[]; variants: Variant[] };
type Manifest = { title: string; brief?: string; groups: Group[] };
export type Feedback = { picks: string[]; notes: Record<string, string>; overall: string };

const USAGE = `Review board for banner variants: plan -> artwork -> reference -> final, per making method and colour style.

Run: bun scripts/review.ts <dir with review.json> [--port 4173] [--no-open] [--keep]
       opens the board in the browser and waits; the reviewer picks variants, writes notes and presses
       Send review. The feedback is saved to <dir>/feedback.json, printed as one line starting with
       REVIEW_FEEDBACK, and the server exits (--keep: keeps serving).
     bun scripts/review.ts <dir> --html     write <dir>/index.html and exit (static, no Send)
     bun scripts/review.ts --selftest

review.json: {"title", "brief"?, "groups": [{"id", "name", "intent", "plan", "refs": [{"src", "note"}],
  "variants": [{"id", "style", "art", "final", "phone"?, "bench"?: [lines], "pass"?: bool}]}]}
Paths are relative to <dir>.`;

const esc = (s: unknown) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

export function validate(m: Manifest): string[] {
  const errors: string[] = [];
  if (!m.title) errors.push("title missing");
  if (!Array.isArray(m.groups) || !m.groups.length) errors.push("groups missing");
  for (const g of m.groups ?? []) {
    for (const k of ["id", "name", "plan"] as const) if (!g[k]) errors.push(`group ${g.id ?? "?"}: ${k} missing`);
    if (!g.variants?.length) errors.push(`group ${g.id}: no variants`);
    for (const v of g.variants ?? []) for (const k of ["id", "style", "art", "final"] as const) if (!v[k]) errors.push(`variant ${v.id ?? "?"}: ${k} missing`);
  }
  return errors;
}

export function render(m: Manifest): string {
  const styles = [...new Set(m.groups.flatMap((g) => g.variants.map((v) => v.style)))];
  const stage = (n: number, name: string, body: string) =>
    `<figure class="stage"><figcaption><b>${n}</b>${esc(name)}</figcaption>${body}</figure>`;
  const groups = m.groups.map((g) => {
    const refs = g.refs.length
      ? g.refs.map((r) => `<div class="ref"><img src="${esc(r.src)}" alt="" loading="lazy"><p>${esc(r.note)}</p></div>`).join("")
      : `<p class="none">No reference</p>`;
    const variants = g.variants.map((v) => {
      const bench = v.bench?.length ? `<pre>${esc(v.bench.join("\n"))}</pre>` : "";
      const badge = v.pass === undefined ? "" : `<span class="badge ${v.pass ? "ok" : "bad"}">${v.pass ? "bench pass" : "bench fail"}</span>`;
      return `<div class="variant" data-style="${esc(v.style)}">
        <div class="pipe">
          ${stage(1, "Plan", `<img src="${esc(g.plan)}" alt="Wireframe for ${esc(g.name)}">`)}
          ${stage(2, "Artwork", `<img src="${esc(v.art)}" alt="Artwork layer, ${esc(v.id)}">`)}
          ${stage(3, "Reference", `<div class="refs">${refs}</div>`)}
          ${stage(4, "Final", `<img src="${esc(v.final)}" alt="Final banner, ${esc(v.id)}">`)}
        </div>
        <div class="out">
          <img class="big" src="${esc(v.final)}" alt="">
          <div class="side">${v.phone ? `<img class="phone" src="${esc(v.phone)}" alt=""><span>Phone width</span>` : ""}${badge}${bench}<code>${esc(v.id)}</code>
            <button class="pick" data-id="${esc(v.id)}" aria-pressed="false">Pick this</button>
            <textarea class="note" data-id="${esc(v.id)}" rows="3" placeholder="Note on ${esc(v.id)}" aria-label="Note on ${esc(v.id)}"></textarea></div>
        </div>
      </div>`;
    }).join("");
    return `<section class="group" id="${esc(g.id)}"><header><h2>${esc(g.name)}</h2><p>${esc(g.intent)}</p></header>${variants}</section>`;
  }).join("");
  const overview = m.groups.map((g) =>
    `<div class="row"><a href="#${esc(g.id)}" data-method="${esc(g.id)}">${esc(g.name)}</a>${g.variants.map((v) =>
      `<button class="thumb" data-method="${esc(g.id)}" data-style="${esc(v.style)}" aria-label="${esc(g.name)}, ${esc(v.style)}"><img src="${esc(v.final)}" alt=""></button>`).join("")}</div>`).join("");
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(m.title)}</title><style>
:root{color-scheme:light dark;--bg:light-dark(#EDEDEA,#161616);--card:light-dark(#fff,#222);--ink:light-dark(#141414,#ececea);--mute:light-dark(#5b5b55,#a0a09a);--line:light-dark(#d5d5cf,#383838)}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:1400px;margin:0 auto;padding:24px max(4vw,16px) 64px}h1{font-size:32px;line-height:1.1;margin:0 0 6px}
.brief{color:var(--mute);margin:0 0 18px;max-width:70ch}
.bar{position:sticky;top:0;z-index:2;background:var(--bg);padding:10px 0;display:flex;flex-wrap:wrap;gap:8px;border-bottom:1px solid var(--line)}
.bar button{min-height:40px;padding:0 14px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--ink);font:inherit;cursor:pointer}
.bar button[aria-pressed=true]{background:var(--ink);color:var(--bg)}
.overview{display:grid;gap:8px;margin:18px 0 8px}.row{display:grid;grid-template-columns:110px repeat(${styles.length},minmax(0,1fr));gap:8px;align-items:center}
.row a{color:var(--ink);font-weight:600;text-decoration:none}.thumb{padding:0;border:2px solid transparent;border-radius:6px;background:none;cursor:pointer}
.thumb[aria-current=true]{border-color:var(--ink)}.thumb img{display:block;width:100%;border-radius:4px}
.group{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;margin-top:22px;scroll-margin-top:70px}
.group header{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline;margin-bottom:12px}.group h2{margin:0;font-size:22px}.group header p{margin:0;color:var(--mute)}
.variant{display:none}.variant.on{display:block}
.pipe{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;counter-reset:s}
.stage{margin:0;position:relative}.stage figcaption{font-size:13px;color:var(--mute);margin-bottom:4px;display:flex;gap:6px;align-items:center}
.stage figcaption b{display:inline-grid;place-items:center;width:20px;height:20px;border-radius:50%;background:var(--ink);color:var(--bg);font-size:11px}
.stage:not(:last-child)::after{content:"";position:absolute;right:-9px;top:50%;border:5px solid transparent;border-left-color:var(--mute)}
.stage img{display:block;width:100%;border-radius:6px;border:1px solid var(--line)}
.refs{display:grid;gap:6px}.ref img{border:1px solid var(--line)}.ref p{margin:2px 0 0;font-size:12px;color:var(--mute)}.none{color:var(--mute)}
.out{display:grid;grid-template-columns:minmax(0,1fr) 220px;gap:14px;margin-top:14px}.big{width:100%;border-radius:8px;display:block}
.side{display:flex;flex-direction:column;gap:6px;font-size:13px;color:var(--mute)}.phone{width:200px;border-radius:4px}
pre{margin:0;font-size:11px;white-space:pre-wrap;color:var(--mute)}code{font-size:12px}
.pick{min-height:40px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink);font:inherit;font-weight:600;cursor:pointer}
.pick[aria-pressed=true]{background:#1f7a3a;border-color:#1f7a3a;color:#fff}.thumb.picked{outline:3px solid #1f7a3a;outline-offset:1px}
.note,#overall{width:100%;font:inherit;font-size:13px;border:1px solid var(--line);border-radius:8px;padding:8px;background:var(--bg);color:var(--ink)}
.send{position:sticky;bottom:0;z-index:2;margin-top:22px;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:10px;align-items:center}
.send button{min-height:44px;padding:0 20px;border-radius:10px;border:0;background:var(--ink);color:var(--bg);font:inherit;font-weight:700;cursor:pointer}
.send button:disabled{opacity:.5;cursor:default}.send p{margin:0;grid-column:1/-1;font-size:13px;color:var(--mute)}
.static .send{display:none}
.badge{align-self:flex-start;padding:2px 8px;border-radius:999px;font-size:12px;font-weight:600}.ok{background:#1f7a3a;color:#fff}.bad{background:#a3261a;color:#fff}
@media(max-width:900px){.pipe{grid-template-columns:repeat(2,minmax(0,1fr))}.out{grid-template-columns:minmax(0,1fr)}.stage::after{display:none}}
</style></head><body><main>
<h1>${esc(m.title)}</h1>${m.brief ? `<p class="brief">${esc(m.brief)}</p>` : ""}
<div class="bar" role="group" aria-label="Colour style">${styles.map((s, i) => `<button data-pick="${esc(s)}" aria-pressed="${i === 0}">${esc(s)}</button>`).join("")}</div>
<div class="overview">${overview}</div>${groups}
<form class="send" id="send"><textarea id="overall" rows="2" placeholder="Overall note" aria-label="Overall note"></textarea><button type="submit" id="sendbtn">Send review</button><p id="status">Nothing picked yet.</p></form>
</main><script>{
if(location.protocol==="file:")document.body.classList.add("static");
const picks=new Set();const status=document.getElementById("status");
const sync=()=>{for(const b of document.querySelectorAll(".pick"))b.setAttribute("aria-pressed",String(picks.has(b.dataset.id)));
for(const t of document.querySelectorAll(".thumb"))t.classList.toggle("picked",picks.has(t.dataset.method+"-"+t.dataset.style));
status.textContent=picks.size?"Picked: "+[...picks].join(", "):"Nothing picked yet."};
for(const b of document.querySelectorAll(".pick"))b.addEventListener("click",()=>{picks.has(b.dataset.id)?picks.delete(b.dataset.id):picks.add(b.dataset.id);sync()});
document.getElementById("send").addEventListener("submit",async(e)=>{e.preventDefault();const btn=document.getElementById("sendbtn");btn.disabled=true;
const notes={};for(const n of document.querySelectorAll(".note"))if(n.value.trim())notes[n.dataset.id]=n.value.trim();
const body={picks:[...picks],notes,overall:document.getElementById("overall").value.trim()};
try{const r=await fetch("/feedback",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(body)});
if(!r.ok)throw new Error(await r.text());status.textContent="Sent. The agent has your review; you can close this tab."}
catch(err){btn.disabled=false;status.textContent="Not sent: "+err.message}});
const pick=(s)=>{for(const b of document.querySelectorAll("[data-pick]"))b.setAttribute("aria-pressed",String(b.dataset.pick===s));
for(const v of document.querySelectorAll(".variant"))v.classList.toggle("on",v.dataset.style===s);
for(const t of document.querySelectorAll(".thumb"))t.setAttribute("aria-current",String(t.dataset.style===s));
try{localStorage.setItem("review-style",s)}catch{}};
for(const b of document.querySelectorAll("[data-pick]"))b.addEventListener("click",()=>pick(b.dataset.pick));
for(const t of document.querySelectorAll(".thumb"))t.addEventListener("click",()=>{pick(t.dataset.style);document.getElementById(t.dataset.method).scrollIntoView({behavior:"smooth"})});
let saved=null;try{saved=localStorage.getItem("review-style")}catch{}
pick(${JSON.stringify(styles)}.includes(saved)?saved:${JSON.stringify(styles[0] ?? "")});
}</script></body></html>`;
}

export function parseFeedback(raw: unknown, ids: Set<string>): Feedback {
  const o = (raw ?? {}) as Record<string, unknown>;
  const picks = Array.isArray(o.picks) ? o.picks.filter((p): p is string => typeof p === "string" && ids.has(p)) : [];
  const notes: Record<string, string> = {};
  if (o.notes && typeof o.notes === "object")
    for (const [k, v] of Object.entries(o.notes as Record<string, unknown>)) if (ids.has(k) && typeof v === "string") notes[k] = v.slice(0, 4000);
  const overall = typeof o.overall === "string" ? o.overall.slice(0, 8000) : "";
  return { picks, notes, overall };
}

function openBrowser(url: string) {
  const cmd = process.platform === "darwin" ? ["open", url] : process.platform === "win32" ? ["cmd", "/c", "start", "", url] : ["xdg-open", url];
  try {
    Bun.spawn(cmd, { stdout: "ignore", stderr: "ignore" });
  } catch {
    console.log(`open ${url} in a browser`);
  }
}

async function load(dir: string): Promise<Manifest> {
  const m = (await Bun.file(join(dir, "review.json")).json()) as Manifest;
  const errors = validate(m);
  if (errors.length) throw new Error(`review.json: ${errors.join("; ")}`);
  return m;
}

function selftest() {
  const m: Manifest = {
    title: "T <x>",
    groups: [{ id: "pixel", name: "Pixel", intent: "cells", plan: "p.svg", refs: [{ src: "r.png", note: "n" }],
      variants: [{ id: "pixel-night", style: "night", art: "a.svg", final: "f.png", bench: ["ok"], pass: true }] }],
  };
  const html = render(m);
  const checks: [boolean, string][] = [
    [validate(m).length === 0, "valid manifest passes"],
    [validate({ title: "", groups: [] } as Manifest).length === 2, "empty manifest fails twice"],
    [html.includes("T &lt;x&gt;"), "title escaped"],
    [["Plan", "Artwork", "Reference", "Final"].every((s) => html.includes(`</b>${s}</figcaption>`)), "four stages"],
    [html.includes('data-style="night"') && html.includes("bench pass"), "variant and badge"],
    [html.includes('class="pick" data-id="pixel-night"') && html.includes('id="send"'), "pick button and send form"],
    [JSON.stringify(parseFeedback({ picks: ["pixel-night", "nope", 3], notes: { "pixel-night": "ok", x: "y" }, overall: 1 }, new Set(["pixel-night"])))
      === JSON.stringify({ picks: ["pixel-night"], notes: { "pixel-night": "ok" }, overall: "" }), "feedback keeps only known ids"],
  ];
  const failed = checks.filter(([ok]) => !ok);
  for (const [ok, name] of checks) console.log(`${ok ? "ok  " : "FAIL"} ${name}`);
  process.exit(failed.length);
}

async function main() {
  const args = Bun.argv.slice(2);
  if (args.includes("--selftest")) return selftest();
  const dir = args.find((a) => !a.startsWith("--"));
  if (!dir || args.includes("--help")) {
    console.log(USAGE);
    process.exit(dir ? 0 : 2);
  }
  const root = resolve(dir!);
  if (args.includes("--html")) {
    await Bun.write(join(root, "index.html"), render(await load(root)));
    console.log(join(root, "index.html"));
    return;
  }
  const pi = args.indexOf("--port");
  const port = pi >= 0 ? Number(args[pi + 1]) : 4173;
  const keep = args.includes("--keep");
  const server = Bun.serve({
    port,
    hostname: "127.0.0.1",
    async fetch(req) {
      const path = decodeURIComponent(new URL(req.url).pathname);
      if (path === "/feedback" && req.method === "POST") {
        const m = await load(root);
        const ids = new Set(m.groups.flatMap((g) => g.variants.map((v) => v.id)));
        let fb: Feedback;
        try {
          fb = parseFeedback(await req.json(), ids);
        } catch {
          return new Response("bad json", { status: 400 });
        }
        await Bun.write(join(root, "feedback.json"), JSON.stringify(fb, null, 1));
        console.log(`REVIEW_FEEDBACK ${JSON.stringify(fb)}`);
        if (!keep) setTimeout(() => process.exit(0), 300);
        return new Response("ok");
      }
      if (path === "/") {
        try {
          return new Response(render(await load(root)), { headers: { "content-type": "text/html; charset=utf-8" } });
        } catch (e) {
          return new Response(String(e), { status: 500 });
        }
      }
      const file = resolve(root, "." + path);
      if (!file.startsWith(root + sep)) return new Response("forbidden", { status: 403 });
      const f = Bun.file(file);
      return (await f.exists()) ? new Response(f) : new Response("not found", { status: 404 });
    },
  });
  const url = `http://127.0.0.1:${server.port}/`;
  console.log(`review board: ${url}  (reads ${join(root, "review.json")} on every load; waiting for Send review)`);
  if (!args.includes("--no-open")) openBrowser(url);
}

if (import.meta.main) await main();
