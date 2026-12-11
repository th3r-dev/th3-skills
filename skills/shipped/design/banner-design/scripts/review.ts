import { resolve, join, sep } from "node:path";

type Ref = { src: string; note: string };
type Variant = { id: string; style: string; art: string; final: string; phone?: string; bench?: string[]; pass?: boolean };
type Group = { id: string; name: string; intent: string; plan: string; refs: Ref[]; variants: Variant[] };
type Manifest = { title: string; brief?: string; groups: Group[] };
export type Feedback = { picks: string[]; notes: Record<string, string>; overall: string };

const USAGE = `Review board for banner variants: plan -> artwork -> reference -> final, per making method and colour style.

Run: bun scripts/review.ts <dir with review.json> [--no-open]
       with Plannotator installed (default): writes <dir>/board.html and opens it in
       "plannotator annotate --gate --json"; the reviewer marks up any variant, then approves or sends
       feedback, and Plannotator closes the session.
     bun scripts/review.ts <dir> --own [--port 4173] [--keep]
       the board's own server instead: Pick and a note per variant, then Send review.
     Either way the result is saved to <dir>/feedback.json, printed as one line starting with
     REVIEW_FEEDBACK, and the command exits.
     bun scripts/review.ts <dir> --html     write <dir>/index.html and exit (static, no Send)
     bun scripts/review.ts --selftest

review.json: {"title", "brief"?, "groups": [{"id", "name", "intent", "plan", "refs": [{"src", "note"}],
  "variants": [{"id", "style", "art", "final", "phone"?, "bench"?: [lines], "pass"?: bool}]}]}
Paths are relative to <dir>.`;

const ICONS: Record<string, [number, number, string]> = {"arrow-right":[448,512,"M438.6 278.6c12.5-12.5 12.5-32.8 0-45.3l-160-160c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3L338.8 224 32 224c-17.7 0-32 14.3-32 32s14.3 32 32 32l306.7 0L233.4 393.4c-12.5 12.5-12.5 32.8 0 45.3s32.8 12.5 45.3 0l160-160z"],"check":[448,512,"M438.6 105.4c12.5 12.5 12.5 32.8 0 45.3l-256 256c-12.5 12.5-32.8 12.5-45.3 0l-128-128c-12.5-12.5-12.5-32.8 0-45.3s32.8-12.5 45.3 0L160 338.7 393.4 105.4c12.5-12.5 32.8-12.5 45.3 0z"],"compass-drafting":[512,512,"M352 96c0 14.3-3.1 27.9-8.8 40.2L396 227.4c-23.7 25.3-54.2 44.1-88.5 53.6L256 192c0 0 0 0 0 0s0 0 0 0l-68 117.5c21.5 6.8 44.3 10.5 68.1 10.5c70.7 0 133.8-32.7 174.9-84c11.1-13.8 31.2-16 45-5s16 31.2 5 45C428.1 341.8 347 384 256 384c-35.4 0-69.4-6.4-100.7-18.1L98.7 463.7C94 471.8 87 478.4 78.6 482.6L23.2 510.3c-5 2.5-10.9 2.2-15.6-.7S0 501.5 0 496l0-55.4c0-8.4 2.2-16.7 6.5-24.1l60-103.7C53.7 301.6 41.8 289.3 31.2 276c-11.1-13.8-8.8-33.9 5-45s33.9-8.8 45 5c5.7 7.1 11.8 13.8 18.2 20.1l69.4-119.9c-5.6-12.2-8.8-25.8-8.8-40.2c0-53 43-96 96-96s96 43 96 96zm21 297.9c32.6-12.8 62.5-30.8 88.9-52.9l43.7 75.5c4.2 7.3 6.5 15.6 6.5 24.1l0 55.4c0 5.5-2.9 10.7-7.6 13.6s-10.6 3.2-15.6 .7l-55.4-27.7c-8.4-4.2-15.4-10.8-20.1-18.9L373 393.9zM256 128a32 32 0 1 0 0-64 32 32 0 1 0 0 64z"],"flag-checkered":[448,512,"M32 0C49.7 0 64 14.3 64 32l0 16 69-17.2c38.1-9.5 78.3-5.1 113.5 12.5c46.3 23.2 100.8 23.2 147.1 0l9.6-4.8C423.8 28.1 448 43.1 448 66.1l0 279.7c0 13.3-8.3 25.3-20.8 30l-34.7 13c-46.2 17.3-97.6 14.6-141.7-7.4c-37.9-19-81.3-23.7-122.5-13.4L64 384l0 96c0 17.7-14.3 32-32 32s-32-14.3-32-32l0-80 0-66L0 64 0 32C0 14.3 14.3 0 32 0zM64 187.1l64-13.9 0 65.5L64 252.6 64 318l48.8-12.2c5.1-1.3 10.1-2.4 15.2-3.3l0-63.9 38.9-8.4c8.3-1.8 16.7-2.5 25.1-2.1l0-64c13.6 .4 27.2 2.6 40.4 6.4l23.6 6.9 0 66.7-41.7-12.3c-7.3-2.1-14.8-3.4-22.3-3.8l0 71.4c21.8 1.9 43.3 6.7 64 14.4l0-69.8 22.7 6.7c13.5 4 27.3 6.4 41.3 7.4l0-64.2c-7.8-.8-15.6-2.3-23.2-4.5l-40.8-12 0-62c-13-3.8-25.8-8.8-38.2-15c-8.2-4.1-16.9-7-25.8-8.8l0 72.4c-13-.4-26 .8-38.7 3.6L128 173.2 128 98 64 114l0 73.1zM320 335.7c16.8 1.5 33.9-.7 50-6.8l14-5.2 0-71.7-7.9 1.8c-18.4 4.3-37.3 5.7-56.1 4.5l0 77.4zm64-149.4l0-70.8c-20.9 6.1-42.4 9.1-64 9.1l0 69.4c13.9 1.4 28 .5 41.7-2.6l22.3-5.2z"],"images":[576,512,"M160 32c-35.3 0-64 28.7-64 64l0 224c0 35.3 28.7 64 64 64l352 0c35.3 0 64-28.7 64-64l0-224c0-35.3-28.7-64-64-64L160 32zM396 138.7l96 144c4.9 7.4 5.4 16.8 1.2 24.6S480.9 320 472 320l-144 0-48 0-80 0c-9.2 0-17.6-5.3-21.6-13.6s-2.9-18.2 2.9-25.4l64-80c4.6-5.7 11.4-9 18.7-9s14.2 3.3 18.7 9l17.3 21.6 56-84C360.5 132 368 128 376 128s15.5 4 20 10.7zM192 128a32 32 0 1 1 64 0 32 32 0 1 1 -64 0zM48 120c0-13.3-10.7-24-24-24S0 106.7 0 120L0 344c0 75.1 60.9 136 136 136l320 0c13.3 0 24-10.7 24-24s-10.7-24-24-24l-320 0c-48.6 0-88-39.4-88-88l0-224z"],"layer-group":[576,512,"M264.5 5.2c14.9-6.9 32.1-6.9 47 0l218.6 101c8.5 3.9 13.9 12.4 13.9 21.8s-5.4 17.9-13.9 21.8l-218.6 101c-14.9 6.9-32.1 6.9-47 0L45.9 149.8C37.4 145.8 32 137.3 32 128s5.4-17.9 13.9-21.8L264.5 5.2zM476.9 209.6l53.2 24.6c8.5 3.9 13.9 12.4 13.9 21.8s-5.4 17.9-13.9 21.8l-218.6 101c-14.9 6.9-32.1 6.9-47 0L45.9 277.8C37.4 273.8 32 265.3 32 256s5.4-17.9 13.9-21.8l53.2-24.6 152 70.2c23.4 10.8 50.4 10.8 73.8 0l152-70.2zm-152 198.2l152-70.2 53.2 24.6c8.5 3.9 13.9 12.4 13.9 21.8s-5.4 17.9-13.9 21.8l-218.6 101c-14.9 6.9-32.1 6.9-47 0L45.9 405.8C37.4 401.8 32 393.3 32 384s5.4-17.9 13.9-21.8l53.2-24.6 152 70.2c23.4 10.8 50.4 10.8 73.8 0z"],"palette":[512,512,"M512 256c0 .9 0 1.8 0 2.7c-.4 36.5-33.6 61.3-70.1 61.3L344 320c-26.5 0-48 21.5-48 48c0 3.4 .4 6.7 1 9.9c2.1 10.2 6.5 20 10.8 29.9c6.1 13.8 12.1 27.5 12.1 42c0 31.8-21.6 60.7-53.4 62c-3.5 .1-7 .2-10.6 .2C114.6 512 0 397.4 0 256S114.6 0 256 0S512 114.6 512 256zM128 288a32 32 0 1 0 -64 0 32 32 0 1 0 64 0zm0-96a32 32 0 1 0 0-64 32 32 0 1 0 0 64zM288 96a32 32 0 1 0 -64 0 32 32 0 1 0 64 0zm96 96a32 32 0 1 0 0-64 32 32 0 1 0 0 64z"],"paper-plane":[512,512,"M498.1 5.6c10.1 7 15.4 19.1 13.5 31.2l-64 416c-1.5 9.7-7.4 18.2-16 23s-18.9 5.4-28 1.6L284 427.7l-68.5 74.1c-8.9 9.7-22.9 12.9-35.2 8.1S160 493.2 160 480l0-83.6c0-4 1.5-7.8 4.2-10.8L331.8 202.8c5.8-6.3 5.6-16-.4-22s-15.7-6.4-22-.7L106 360.8 17.7 316.6C7.1 311.3 .3 300.7 0 288.9s5.9-22.8 16.1-28.7l448-256c10.7-6.1 23.9-5.5 34 1.4z"]};

const ico = (name: string, cls = "i") => {
  const [w, h, d] = ICONS[name];
  return `<svg class="${cls}" viewBox="0 0 ${w} ${h}" aria-hidden="true" focusable="false"><path d="${d}"/></svg>`;
};

const esc = (s: string | number | undefined | null) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

const missing = <T,>(o: T, keys: readonly (keyof T)[], label: string) =>
  keys.filter((k) => !o[k]).map((k) => `${label}: ${String(k)} missing`);

function groupErrors(g: Group): string[] {
  const errors = missing(g, ["id", "name", "plan"], `group ${g.id ?? "?"}`);
  if (!g.variants?.length) errors.push(`group ${g.id}: no variants`);
  for (const v of g.variants ?? []) errors.push(...missing(v, ["id", "style", "art", "final"], `variant ${v.id ?? "?"}`));
  return errors;
}

export function validate(m: Manifest): string[] {
  const errors: string[] = [];
  if (!m.title) errors.push("title missing");
  if (!Array.isArray(m.groups) || !m.groups.length) errors.push("groups missing");
  for (const g of m.groups ?? []) errors.push(...groupErrors(g));
  return errors;
}

export function render(m: Manifest, staticBoard = false): string {
  const styles = [...new Set(m.groups.flatMap((g) => g.variants.map((v) => v.style)))];
  const STAGE_ICON: Record<string, string> = { Plan: "compass-drafting", Artwork: "palette", Reference: "images", Final: "flag-checkered" };
  const stage = (n: number, name: string, body: string) =>
    `<figure class="stage"><figcaption><span class="chip">${ico(STAGE_ICON[name])}<b>${n}</b>${esc(name)}</span></figcaption>${body}</figure>`;
  const groups = m.groups.map((g) => {
    const refs = g.refs.length
      ? g.refs.map((r) => `<div class="ref"><img src="${esc(r.src)}" alt="" loading="lazy"><p>${esc(r.note)}</p></div>`).join("")
      : `<p class="none">No reference</p>`;
    const variants = g.variants.map((v) => {
      const phone = v.phone ? `<img class="phone" src="${esc(v.phone)}" alt=""><span>Phone width</span>` : "";
      const bench = v.bench?.length ? `<pre>${esc(v.bench.join("\n"))}</pre>` : "";
      const verdict = v.pass ? ["ok", "bench pass"] : ["bad", "bench fail"];
      const badge = v.pass === undefined ? "" : `<span class="badge ${verdict[0]}">${verdict[1]}</span>`;
      return `<div class="variant" data-style="${esc(v.style)}">
        <div class="pipe">
          ${stage(1, "Plan", `<img src="${esc(g.plan)}" alt="Wireframe for ${esc(g.name)}">`)}
          ${stage(2, "Artwork", `<img src="${esc(v.art)}" alt="Artwork layer, ${esc(v.id)}">`)}
          ${stage(3, "Reference", `<div class="refs">${refs}</div>`)}
          ${stage(4, "Final", `<img src="${esc(v.final)}" alt="Final banner, ${esc(v.id)}">`)}
        </div>
        <div class="out">
          <img class="big" src="${esc(v.final)}" alt="">
          <div class="side">${phone}${badge}${bench}<code>${esc(v.id)}</code>
            <button class="pick" data-id="${esc(v.id)}" aria-pressed="false">${ico("check")}Pick this</button>
            <textarea class="note" data-id="${esc(v.id)}" rows="3" placeholder="Note on ${esc(v.id)}" aria-label="Note on ${esc(v.id)}"></textarea></div>
        </div>
      </div>`;
    }).join("");
    return `<section class="group" id="${esc(g.id)}"><header><h2>${esc(g.name)}</h2><p>${esc(g.intent)}</p></header>${variants}</section>`;
  }).join("");
  const overview = m.groups.map((g) =>
    `<div class="row"><a href="#${esc(g.id)}" data-method="${esc(g.id)}">${ico("layer-group")}${esc(g.name)}</a>${g.variants.map((v) =>
      `<button class="thumb" data-method="${esc(g.id)}" data-style="${esc(v.style)}" aria-label="${esc(g.name)}, ${esc(v.style)}"><img src="${esc(v.final)}" alt=""></button>`).join("")}</div>`).join("");
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(m.title)}</title><style>
:root{color-scheme:light dark;--bg:light-dark(#E9E9E5,#121212);--card:light-dark(#fff,#1E1E1E);--ink:light-dark(#141414,#ececea);--mute:light-dark(#5b5b55,#a0a09a);--line:light-dark(#dcdcd6,#333);--lift:light-dark(0 1px 2px rgba(0,0,0,.06),0 1px 2px rgba(0,0,0,.4));--float:light-dark(0 10px 30px -12px rgba(0,0,0,.22),0 14px 34px -14px rgba(0,0,0,.7));--go:#1f7a3a}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
.i{width:1em;height:1em;fill:currentColor;flex:none}
main{max-width:1440px;margin:0 auto;padding:40px max(4vw,16px) 140px}h1{font-size:34px;line-height:1.1;margin:0 0 8px}
.brief{color:var(--mute);margin:0 0 24px;max-width:70ch}
.bar{position:sticky;top:12px;z-index:3;display:inline-flex;flex-wrap:wrap;gap:6px;padding:6px;background:var(--card);border-radius:999px;box-shadow:var(--float)}
.bar button{min-height:40px;padding:0 16px;border-radius:999px;border:0;background:transparent;color:var(--ink);font:inherit;font-weight:600;cursor:pointer}
.bar button[aria-pressed=true]{background:var(--ink);color:var(--bg)}
.overview{display:grid;gap:14px;margin:28px 0 8px}.row{display:grid;grid-template-columns:170px repeat(${styles.length},minmax(0,1fr));gap:14px;align-items:center}
.row a{display:flex;gap:8px;align-items:center;color:var(--ink);font-weight:600;text-decoration:none}.row a .i{color:var(--mute)}
.thumb{padding:0;border:0;border-radius:10px;background:none;cursor:pointer;box-shadow:var(--lift);transition:transform .15s,box-shadow .15s}
.thumb:hover,.thumb:focus-visible{transform:translateY(-3px);box-shadow:var(--float)}
.thumb[aria-current=true]{outline:2px solid var(--ink);outline-offset:3px}.thumb img{display:block;width:100%;border-radius:10px}
.group{margin-top:56px;scroll-margin-top:80px}
.group header{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline;margin-bottom:18px}.group h2{margin:0;font-size:24px}.group header p{margin:0;color:var(--mute)}
.variant{display:none}.variant.on{display:block}
.pipe{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:28px;align-items:start}
.stage{margin:0;position:relative;background:var(--card);border-radius:16px;padding:12px;box-shadow:var(--float)}
.stage figcaption{margin-bottom:10px}
.chip{display:inline-flex;gap:8px;align-items:center;padding:4px 12px 4px 10px;border-radius:999px;background:var(--bg);font-size:13px;font-weight:600}
.chip .i{width:15px;height:15px}.chip b{display:inline-grid;place-items:center;width:18px;height:18px;border-radius:50%;background:var(--ink);color:var(--bg);font-size:10px}
.stage:not(:last-child)::after{content:"";position:absolute;right:-20px;top:50%;width:12px;height:12px;border-top:2px solid var(--mute);border-right:2px solid var(--mute);transform:translateY(-50%) rotate(45deg)}
.stage img{display:block;width:100%;border-radius:10px}
.refs{display:grid;gap:10px}.ref p{margin:4px 0 0;font-size:12px;color:var(--mute)}.none{color:var(--mute)}
.out{display:grid;grid-template-columns:minmax(0,1fr) 240px;gap:28px;margin-top:28px;align-items:start}.big{width:100%;border-radius:16px;display:block;box-shadow:var(--float)}
.side{display:flex;flex-direction:column;gap:10px;font-size:13px;color:var(--mute);background:var(--card);border-radius:16px;padding:14px;box-shadow:var(--float)}.phone{width:100%;border-radius:8px}
pre{margin:0;font-size:11px;white-space:pre-wrap;color:var(--mute)}code{font-size:12px}
.pick{display:inline-flex;gap:8px;align-items:center;justify-content:center;min-height:44px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--ink);font:inherit;font-weight:700;cursor:pointer}
.pick .i{opacity:.35}.pick[aria-pressed=true]{background:var(--go);border-color:var(--go);color:#fff}.pick[aria-pressed=true] .i{opacity:1}
.thumb.picked{outline:3px solid var(--go);outline-offset:3px}
.note,#overall{width:100%;font:inherit;font-size:13px;border:1px solid var(--line);border-radius:12px;padding:10px;background:var(--bg);color:var(--ink);resize:vertical}
.send{position:fixed;left:50%;bottom:20px;transform:translateX(-50%);z-index:4;width:min(860px,calc(100% - 32px));background:var(--card);border-radius:20px;padding:12px;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:10px;align-items:center;box-shadow:0 18px 50px -12px rgba(0,0,0,.45)}
.send button{display:inline-flex;gap:8px;align-items:center;min-height:48px;padding:0 22px;border-radius:14px;border:0;background:var(--ink);color:var(--bg);font:inherit;font-weight:700;cursor:pointer}
.send button:disabled{opacity:.5;cursor:default}.send p{margin:0;grid-column:1/-1;font-size:13px;color:var(--mute)}
.static .send,.static .bar,.static .pick,.static .note{display:none}
.static .variant{display:block;margin-top:28px}.static .variant+.variant .pipe{display:none}
.static .hint{display:flex}.hint{display:none;gap:10px;align-items:center;margin:0 0 20px;padding:12px 16px;border-radius:14px;background:var(--card);box-shadow:var(--float);font-weight:600}
.done{position:fixed;inset:0;z-index:9;display:none;place-items:center;background:var(--bg)}.done.on{display:grid}.done div{text-align:center}.done .i{width:56px;height:56px;color:var(--go)}
.done h2{margin:12px 0 4px;font-size:28px}.done p{margin:0;color:var(--mute)}
.retry{display:none;gap:8px;grid-column:1/-1}.retry.on{display:flex}.retry button{min-height:40px;padding:0 14px;font-size:14px}
.badge{align-self:flex-start;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:600}.ok{background:var(--go);color:#fff}.bad{background:#a3261a;color:#fff}
@media(max-width:900px){.pipe{grid-template-columns:repeat(2,minmax(0,1fr))}.out{grid-template-columns:minmax(0,1fr)}.stage::after{display:none}.row{grid-template-columns:repeat(2,minmax(0,1fr))}.row a{grid-column:1/-1}}
@media(prefers-reduced-motion:reduce){.thumb{transition:none}.thumb:hover{transform:none}}
</style></head><body class="${staticBoard ? "static" : ""}"><main>
<h1>${esc(m.title)}</h1>${m.brief ? `<p class="brief">${esc(m.brief)}</p>` : ""}
<p class="hint">${ico("check")}Select any banner or label to comment, then Approve or Send feedback.</p>
<div class="bar" role="group" aria-label="Colour style">${styles.map((s, i) => `<button data-pick="${esc(s)}" aria-pressed="${i === 0}">${esc(s)}</button>`).join("")}</div>
<div class="overview">${overview}</div>${groups}
<form class="send" id="send"><textarea id="overall" rows="2" placeholder="Overall note" aria-label="Overall note"></textarea><button type="submit" id="sendbtn">${ico("paper-plane")}Send review</button><p id="status">Nothing picked yet.</p><div class="retry" id="retry"><button type="submit">Try again</button><button type="button" id="copy">Copy review</button></div></form>
<div class="done" id="done" role="status"><div>${ico("check")}<h2>Review sent</h2><p>The agent has it. This tab closes itself; if it stays open, close it.</p></div></div>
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
try{localStorage.setItem("review-draft",JSON.stringify(body))}catch{}
try{const r=await fetch("/feedback",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(body)});
if(!r.ok)throw new Error(await r.text());try{localStorage.removeItem("review-draft")}catch{}
document.getElementById("done").classList.add("on");setTimeout(()=>window.close(),800)}
catch(err){btn.disabled=false;document.getElementById("retry").classList.add("on");
status.textContent="Not sent: the review server is not running. Your picks and notes are kept here; start the board again and press Try again, or copy the review."}});
document.getElementById("copy").addEventListener("click",async()=>{const notes={};for(const n of document.querySelectorAll(".note"))if(n.value.trim())notes[n.dataset.id]=n.value.trim();
try{await navigator.clipboard.writeText(JSON.stringify({picks:[...picks],notes,overall:document.getElementById("overall").value.trim()}));status.textContent="Copied. Paste it to the agent."}catch{status.textContent="Copy was refused by the browser."}});
try{const d=JSON.parse(localStorage.getItem("review-draft")||"null");if(d){for(const id of d.picks||[])picks.add(id);
for(const n of document.querySelectorAll(".note"))if(d.notes&&d.notes[n.dataset.id])n.value=d.notes[n.dataset.id];
if(d.overall)document.getElementById("overall").value=d.overall;sync()}}catch{}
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

async function viaPlannotator(root: string, m: Manifest, noOpen: boolean) {
  const board = join(root, "board.html");
  await Bun.write(board, render(m, true));
  const cmd = ["plannotator", ...(noOpen ? ["--browser", "none"] : []), "annotate", board, "--title", m.title, "--gate", "--json"];
  const proc = Bun.spawn(cmd, { stdout: "pipe", stderr: "inherit" });
  const out = await new Response(proc.stdout).text();
  const code = await proc.exited;
  let decision: unknown = out.trim();
  try {
    decision = JSON.parse(out);
  } catch {}
  const result = { source: "plannotator", board, decision };
  await Bun.write(join(root, "feedback.json"), JSON.stringify(result, null, 1));
  console.log(`REVIEW_FEEDBACK ${JSON.stringify(result)}`);
  process.exit(code);
}

function openBrowser(url: string) {
  const OPENERS: Record<string, string[]> = { darwin: ["open", url], win32: ["cmd", "/c", "start", "", url] };
  const cmd = OPENERS[process.platform] ?? ["xdg-open", url];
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
    [["Plan", "Artwork", "Reference", "Final"].every((s) => html.includes(`</b>${s}</span></figcaption>`)), "four stages"],
    [html.includes('data-style="night"') && html.includes("bench pass"), "variant and badge"],
    [html.includes('class="pick" data-id="pixel-night"') && html.includes('id="send"'), "pick button and send form"],
    [render(m, true).includes('<body class="static">') && !html.includes('<body class="static">'), "static board for Plannotator"],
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
  if (!args.includes("--own") && Bun.which("plannotator")) return viaPlannotator(root, await load(root), args.includes("--no-open"));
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
