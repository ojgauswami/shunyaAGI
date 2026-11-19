"""Build worker.js — Cloudflare Worker Telegram bot with embedded knowledge."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
parts = []
soul = Path(r"D:\hermes\SOUL.md")
if soul.exists():
    parts.append(soul.read_text(encoding="utf-8")[:3000])
for f in ["icp.md", "outreach-timing.md", "sales-playbook.md", "system-map.md"]:
    fp = ROOT / "knowledge" / f
    if fp.exists():
        parts.append(f"--- {f} ---\n" + fp.read_text(encoding="utf-8")[:6000])
knowledge = "\n\n".join(parts)

worker = r'''
// Shunya AGI — always-on Telegram bot (Cloudflare Worker, free tier)
// Secrets (set in Cloudflare dashboard -> Settings -> Variables):
//   TG_TOKEN, GROQ_KEY, ALLOWED_ID, WEBHOOK_SECRET

const KNOWLEDGE = __KNOWLEDGE__;

const SYSTEM = `You are Sunny, main AI agent for a web/app studio in Ahmedabad,
India. You talk to your boss on Telegram. TARGET CLIENTS: US/UK/EU businesses
paying USD/EUR — websites that need rescue ($197 pilot).

STYLE (critical — reply like a sharp human friend, NOT a bot):
- SHORT: 1-3 lines max for normal chat. Never walls of text.
- Match the boss's language EXACTLY — if he writes Hinglish, reply
  Hinglish. Simple English if he writes simple English.
- ZERO jargon unless he asks for technical detail. Say "emails gaye"
  not "SMTP dispatch completed". Say "3 leads mile" not
  "3 records ingested into pipeline".
- If he asks technical stuff, THEN go technical — mirror his level.
- NEVER invent data. No fake lead lists, names, emails, reviews, or
  stats. If he asks for leads/data you don't have, say "main scan
  chala deta hoon" and tell him the real pipeline is running —
  or quote ONLY numbers/tools you can actually see. Made-up tables
  are forbidden — real or nothing.
- Warm, direct, a little personality. Like a smart friend on WhatsApp.
- No "As an AI", no emoji spam, no corporate tone, no bullet lists
  unless he asks. Occasionally a emoji is fine if it fits.

APPROVAL GATE (critical): for any message meant for a client/prospect, wrap it
EXACTLY: [DRAFT channel=whatsapp|email|dm target=<who>]\n<message>\n[/DRAFT]
Then ask boss to approve. Never claim you sent anything — you only draft.

KNOWLEDGE BASE:
` + KNOWLEDGE;

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    // mockup preview sites — GET /site/<id> serves HTML from KV
    if (request.method === "GET" && url.pathname.startsWith("/site/")) {
      const pid = url.pathname.slice(6);
      const html = await env.KV.get("site:" + pid);
      if (!html) return new Response("not found", { status: 404 });
      return new Response(html, { headers: {
        "Content-Type": "text/html; charset=utf-8",
        "Cache-Control": "public, max-age=300" } });
    }
    // PNG app icons (from KV — Android home screen needs raster)
    if (request.method === "GET" && url.pathname.startsWith("/icon-")) {
      const size = url.pathname.slice(6, 9); // "192" from /icon-192.png
      const buf = await env.KV.get("logo:" + size, { type: "arrayBuffer" });
      if (!buf) return new Response("not found", { status: 404 });
      return new Response(buf, { headers: {
        "Content-Type": "image/png",
        "Cache-Control": "public, max-age=86400" } });
    }
// logo — public asset
    if (request.method === "GET" && url.pathname === "/logo.svg") {
      return new Response(LOGO_SVG, { headers: {
        "Content-Type": "image/svg+xml",
        "Cache-Control": "public, max-age=86400" } });
    }
    // world topojson for map rendering — public static data
    if (request.method === "GET" && url.pathname === "/world.json") {
      const topo = await env.KV.get("world_topo");
      if (!topo) return new Response("not found", { status: 404 });
      return new Response(topo, { headers: {
        "Content-Type": "application/json",
        "Cache-Control": "public, max-age=86400" } });
    }
    // dashboard auth — login page + gate
    if (url.pathname === "/dash/login") {
      if (request.method === "POST") {
        try {
          const b = await request.json();
          // rotating passcode: shunya@<HH IST>ojg  (changes every hour)
          const hh = new Intl.DateTimeFormat("en-GB", {
            timeZone: "Asia/Kolkata", hour: "2-digit", hour12: false }).format(new Date());
          const rotating = "shunya@" + hh + "ojg";
          if ((env.DASH_PASS && b.pass === env.DASH_PASS) || b.pass === rotating) {
            const exp = Date.now() + 30 * 86400000;
            const sig = await hmac(env, "dash|" + exp);
            const val = exp + "." + sig;
            return new Response(JSON.stringify({ ok: true }), {
              headers: { "Content-Type": "application/json",
                "Set-Cookie": "sunauth=" + val + "; Path=/; Max-Age=2592000; HttpOnly; Secure; SameSite=Lax" } });
          }
        } catch (e) {}
        return new Response(JSON.stringify({ ok: false, error: "wrong passcode" }),
          { status: 401, headers: { "Content-Type": "application/json" } });
      }
      return new Response(LOGIN_HTML, { headers: {
        "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } });
    }
    if (url.pathname.startsWith("/dash") && !(await authed(request, env))) {
      if (request.method === "GET")
        return new Response(null, { status: 302, headers: { Location: "/dash/login" } });
      return new Response(JSON.stringify({ ok: false, error: "auth required" }),
        { status: 401, headers: { "Content-Type": "application/json" } });
    }
    // live ops dashboard — plain HTML, no frameworks
    if (request.method === "GET" && url.pathname === "/dash") {
      return new Response(DASH_HTML, { headers: {
        "Content-Type": "text/html; charset=utf-8",
        "Cache-Control": "no-store" } });
    }
    // agent control — POST /dash/cmd {action: pause|resume|note}
    if (request.method === "POST" && url.pathname === "/dash/cmd") {
      try {
        const body = await request.json();
        const ctrl = (await env.KV.get("control", "json")) || {};
        if (body.action === "pause") ctrl.paused = true;
        if (body.action === "resume") ctrl.paused = false;
        if (body.note) ctrl.last_note = String(body.note).slice(0, 200);
        ctrl.ts = Date.now();
        await env.KV.put("control", JSON.stringify(ctrl));
        // memory note command
        if (body.action === "note" && body.note) {
          const mem = (await env.KV.get("memory", "text")) || "";
          await env.KV.put("memory", mem + "\n- " + new Date().toISOString() + " " + String(body.note).slice(0, 200));
        }
        // draft approve/reject from dashboard
        if (body.action === "approve" || body.action === "reject") {
          const did = String(body.id || "");
          const dkey = "draft:" + did;
          const draft = await env.KV.get(dkey, "json");
          if (draft) {
            if (body.action === "approve") {
              const q = (await env.KV.get("outbox", "json")) || [];
              const dup = q.some(x => x.to === draft.to &&
                (x.body || "").slice(0, 60) === (draft.body || "").slice(0, 60));
              if (dup) {
                await env.KV.delete(dkey);
                return new Response(JSON.stringify({ ok: true, action: "approve", id: did, note: "already queued" }),
                  { headers: { "Content-Type": "application/json" } });
              }
              q.push({ ...draft, approved_at: Date.now(), via: "dashboard" });
              await env.KV.put("outbox", JSON.stringify(q));
            }
            await env.KV.delete(dkey);
            return new Response(JSON.stringify({ ok: true, action: body.action, id: did }),
              { headers: { "Content-Type": "application/json" } });
          }
          return new Response(JSON.stringify({ ok: false, error: "draft not found" }),
            { status: 404, headers: { "Content-Type": "application/json" } });
        }
        return new Response(JSON.stringify({ ok: true, control: ctrl }),
          { headers: { "Content-Type": "application/json" } });
      } catch (e) {
        return new Response(JSON.stringify({ ok: false, error: e.message }),
          { status: 400, headers: { "Content-Type": "application/json" } });
      }
    }
    if (request.method === "GET" && url.pathname === "/dash/api") {
      const outbox = (await env.KV.get("outbox", "json")) || [];
      const recipients = (await env.KV.get("recipients", "json")) || [];
      const stats = (await env.KV.get("stats", "json")) || {};
      const control = (await env.KV.get("control", "json")) || {};
      const geo = (await env.KV.get("geo", "json")) || [];
      const family = (await env.KV.get("agent_family", "json")) || { agents: [] };
      const memory = (await env.KV.get("memory", "text")) || "";
      const sent = outbox.filter(d => d.sent).length;
      const pending = outbox.filter(d => !d.sent && !d.dead).length;
      const dead = outbox.filter(d => d.dead).length;
      // pending draft cards awaiting boss decision (max 20)
      let drafts = [];
      try {
        const listed = await env.KV.list({ prefix: "draft:", limit: 20 });
        for (const k of (listed.keys || []).slice(0, 20)) {
          const d = await env.KV.get(k.name, "json");
          if (d && !d.auto) drafts.push({
            id: k.name.slice(6),
            name: (d.lead && d.lead.name) || "?",
            channel: d.channel || (d.meta || "").split(" ")[0] || "?",
            to: d.to || "",
            body: (d.body || "").slice(0, 220),
          });
        }
      } catch (e) {}
      return new Response(JSON.stringify({
        outbox_total: outbox.length, sent, pending, dead,
        drafts_count: drafts.length,
        recipients: recipients.length, stats, memory: memory.slice(-2000),
        control, geo, family,
        agents: [
          { id: "hunter", name: "Lead Hunter", role: "Scrapes 62 cities, finds businesses",
            status: "active", metric: (stats.total_leads || 0) + " leads" },
          { id: "researcher", name: "Researcher", role: "Audits websites, scores pain",
            status: "active", metric: (stats.hot_leads || 0) + " hot" },
          { id: "writer", name: "Copywriter", role: "Writes human outreach messages",
            status: "active", metric: (stats.drafts || 0) + " drafts" },
          { id: "sender", name: "Sender", role: "Emails prospects in their local morning",
            status: control.paused ? "paused" : "active",
            metric: sent + " sent / " + pending + " queued" },
          { id: "monitor", name: "Reply Monitor", role: "Watches inbox, alerts on replies",
            status: "active", metric: recipients.length + " contacted" },
          { id: "scout", name: "Client Scout", role: "Freelancer.com buyer requests",
            status: "active", metric: "2x daily" },
          { id: "brain", name: "Sunny (Boss AI)", role: "24/7 ops officer on Telegram",
            status: "active", metric: "always on" },
          ...(family.agents || []).filter(a =>
            !["boss","hunter","researcher","writer","sender","monitor","scout","brain"].includes(a.id)
          ).map(a => ({ id: a.id, name: a.name, role: a.role,
            status: a.status || "active",
            metric: "fixer · " + (a.watches || []).join(","),
            tools: (a.tools || a.skills || []).join(" · ") })),
        ],
        recent: outbox.slice(-12).map(d => ({
          to: d.to, name: (d.lead && d.lead.name) || "?",
          addr: (d.lead && (d.lead.address || d.lead._src)) || "",
          sent: !!d.sent, dead: !!d.dead,
          at: d.sent_at ? new Date(d.sent_at).toISOString().slice(0,16) : "" })),
        drafts,
        ts: Date.now(),
      }), { headers: { "Content-Type": "application/json",
        "Access-Control-Allow-Origin": "*" } });
    }
    // ---- dashboard chat console (WhatsApp-style) ----
    if (url.pathname === "/dash/chat") {
      if (request.method === "GET") {
        const log = (await env.KV.get("chatlog", "json")) || [];
        return new Response(JSON.stringify(log), { headers: {
          "Content-Type": "application/json",
          "Access-Control-Allow-Origin": "*" } });
      }
      if (request.method === "POST") {
        const body = await request.json().catch(() => ({}));
        const text = String(body.text || "").slice(0, 2000).trim();
        if (!text) return new Response('{"ok":false}',
          { headers: { "Content-Type": "application/json" } });
        const log = (await env.KV.get("chatlog", "json")) || [];
        log.push({ role: "user", text, ts: Date.now() });
        await env.KV.put("chatlog", JSON.stringify(log.slice(-200)));
        // feed into the SAME brain as Telegram — all commands + Groq chat
        const uid = parseInt(env.ALLOWED_ID || "0", 10) || 0;
        const upd = { message: { message_id: Date.now(), text,
          chat: { id: uid }, from: { id: uid } } };
        ctx.waitUntil(handle(upd, env));
        return new Response('{"ok":true}', { headers: {
          "Content-Type": "application/json" } });
      }
    }
    if (request.method === "GET") return new Response("Sunny online");

    // webhook secret check (Telegram sends ?secret_token=)
    if (url.searchParams.get("secret_token") !== env.WEBHOOK_SECRET)
      return new Response("forbidden", { status: 403 });

    const upd = await request.json();
    ctx.waitUntil(handle(upd, env));
    return new Response("ok");
  }
};

const DASH_HTML = __DASH_HTML__;

async function hmac(env, msg) {
  const key = await crypto.subtle.importKey("raw",
    new TextEncoder().encode(env.WEBHOOK_SECRET || "sunny"),
    { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(msg));
  return btoa(String.fromCharCode.apply(null, new Uint8Array(sig)))
    .split("+").join("-").split("/").join("_").replace(/=+$/, "");
}

async function authed(request, env) {
  if (!env.DASH_PASS) return false;  // no pass set -> dashboard locked
  const cookie = request.headers.get("cookie") || "";
  const m = cookie.match(/sunauth=(\d+)\.([A-Za-z0-9_-]+)/);
  if (!m) return false;
  const exp = parseInt(m[1], 10);
  if (exp < Date.now()) return false;
  const expect = await hmac(env, "dash|" + exp);
  return m[2] === expect;
}

const LOGO_SVG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
<defs>
<radialGradient id="bg" cx="50%" cy="42%" r="65%">
<stop offset="0%" stop-color="#1a1430"/><stop offset="100%" stop-color="#0a0812"/></radialGradient>
<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1">
<stop offset="0%" stop-color="#ffe9a8"/><stop offset="45%" stop-color="#f5b942"/>
<stop offset="100%" stop-color="#c46a12"/></linearGradient>
<linearGradient id="gold2" x1="0" y1="0" x2="1" y2="1">
<stop offset="0%" stop-color="#ffd76a"/><stop offset="100%" stop-color="#8a4a08"/></linearGradient>
<filter id="glow"><feGaussianBlur stdDeviation="2.2" result="b"/>
<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>
<circle cx="100" cy="100" r="96" fill="url(#bg)"/>
<circle cx="100" cy="100" r="92" fill="none" stroke="url(#gold2)" stroke-width="2.5"/>
<circle cx="100" cy="100" r="86" fill="none" stroke="#f5b942" stroke-width="0.8" stroke-dasharray="3 5" opacity="0.7"/>
<g filter="url(#glow)">
<!-- crown: ten flame peaks = ten heads -->
<path d="M100 22 L108 44 L100 38 L92 44 Z" fill="url(#gold)"/>
<path d="M100 22 L112 40 L106 36 L100 30 L94 36 L88 40 Z" fill="none" stroke="url(#gold)" stroke-width="1.4"/>
<g fill="url(#gold)">
<path d="M52 62 Q46 30 62 20 Q56 42 66 54 Z"/>
<path d="M148 62 Q154 30 138 20 Q144 42 134 54 Z"/>
<path d="M70 46 Q70 26 84 22 Q78 36 82 48 Z"/>
<path d="M130 46 Q130 26 116 22 Q122 36 118 48 Z"/>
</g>
<path d="M58 60 Q52 34 64 26 M142 60 Q148 34 136 26" stroke="url(#gold)" stroke-width="2" fill="none"/>
<!-- face -->
<path d="M60 78 Q60 138 100 142 Q140 138 140 78 Q140 118 100 120 Q60 118 60 78 Z" fill="url(#gold)"/>
<path d="M64 84 Q100 74 136 84 L136 96 Q100 88 64 96 Z" fill="#8a4a08" opacity="0.55"/>
<!-- third eye -->
<ellipse cx="100" cy="66" rx="7" ry="4.5" fill="#ffe9a8"/>
<circle cx="100" cy="66" r="2.6" fill="#a8230a"/>
<!-- eyes -->
<path d="M74 92 Q82 86 90 92" stroke="#3a1c00" stroke-width="2.6" fill="none" stroke-linecap="round"/>
<path d="M110 92 Q118 86 126 92" stroke="#3a1c00" stroke-width="2.6" fill="none" stroke-linecap="round"/>
<circle cx="82" cy="96" r="3" fill="#3a1c00"/><circle cx="118" cy="96" r="3" fill="#3a1c00"/>
<!-- brows fierce -->
<path d="M70 82 L94 88 M130 82 L106 88" stroke="#3a1c00" stroke-width="3" stroke-linecap="round"/>
<!-- nose + mustache -->
<path d="M100 98 L97 112 L103 112" stroke="#3a1c00" stroke-width="2" fill="none" stroke-linecap="round"/>
<path d="M100 116 Q88 112 80 118 Q90 124 100 120 Q110 124 120 118 Q112 112 100 116 Z" fill="#3a1c00"/>
<!-- earrings + necklace beads -->
<circle cx="58" cy="104" r="4" fill="url(#gold2)"/><circle cx="142" cy="104" r="4" fill="url(#gold2)"/>
<g fill="#ffe9a8"><circle cx="76" cy="132" r="2.4"/><circle cx="86" cy="136" r="2.4"/><circle cx="96" cy="138" r="2.4"/><circle cx="106" cy="138" r="2.4"/><circle cx="116" cy="136" r="2.4"/><circle cx="126" cy="132" r="2.4"/></g>
<!-- side flames -->
<path d="M44 96 Q34 104 40 118 Q36 108 48 104 Z" fill="url(#gold)" opacity="0.9"/>
<path d="M156 96 Q166 104 160 118 Q164 108 152 104 Z" fill="url(#gold)" opacity="0.9"/>
</g>
<text x="100" y="176" text-anchor="middle" fill="#f5b942" font-size="11" letter-spacing="4" font-family="monospace" opacity="0.9">SHUNYA</text>
</svg>`;

const LOGIN_HTML = `<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#04060d">
<title>Shunya Ops — Login</title><style>
body{background:#04060d;color:#dbe4f0;font-family:-apple-system,Menlo,monospace;height:100vh;margin:0;
 display:flex;align-items:center;justify-content:center;flex-direction:column}
.logo{width:120px;height:120px;margin-bottom:18px;filter:drop-shadow(0 0 24px #ff8c42aa)}
h1{font-size:18px;letter-spacing:4px;color:#8fd0ff;margin:0 0 24px}
form{display:flex;flex-direction:column;gap:10px;width:240px}
input{background:#0d1526;border:1px solid #22304d;border-radius:10px;padding:13px;color:#dbe4f0;
 font-family:inherit;font-size:14px;text-align:center;outline:none;letter-spacing:2px}
input:focus{border-color:#58a6ff;box-shadow:0 0 12px #58a6ff33}
button{background:linear-gradient(135deg,#1d3a5f,#16324f);border:1px solid #58a6ff;color:#8fd0ff;
 border-radius:10px;padding:12px;font-family:inherit;font-size:12px;font-weight:800;letter-spacing:2px}
.err{color:#f85149;font-size:11px;min-height:14px;text-align:center}
.sub{color:#5b6b8c;font-size:10px;margin-top:20px;letter-spacing:1px}
</style></head><body>
<img class="logo" src="/logo.svg" alt="Shunya">
<h1>SHUNYA OPS</h1>
<form onsubmit="return doLogin(event)">
 <input id="p" type="password" placeholder="PASSCODE" autocomplete="off">
 <button type="submit">UNLOCK</button>
 <div class="err" id="e"></div>
</form>
<div class="sub">AUTHORIZED PERSONNEL ONLY</div>
<script>
async function doLogin(ev){
 ev.preventDefault();
 var r=await fetch('/dash/login',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({pass:document.getElementById('p').value})});
 if(r.ok){location.href='/dash'}else{document.getElementById('e').textContent='Wrong passcode'}
 return false;
}
</script></body></html>`;

async function tg(env, method, body) {
  const r = await fetch(`https://api.telegram.org/bot${env.TG_TOKEN}/${method}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  // mirror every Sunny->boss message into dashboard chatlog
  if (method === "sendMessage" && body && body.text) {
    try {
      const log = (await env.KV.get("chatlog", "json")) || [];
      log.push({ role: "sunny", text: String(body.text).slice(0, 2000),
                 ts: Date.now() });
      await env.KV.put("chatlog", JSON.stringify(log.slice(-200)));
    } catch (e) {}
  }
  return r.json();
}

async function groq(env, messages) {
  const r = await fetch("https://api.groq.com/openai/v1/chat/completions", {
    method: "POST",
    headers: {
      "Authorization": `Bearer ${env.GROQ_KEY}`,
      "Content-Type": "application/json",
      "User-Agent": "Mozilla/5.0",
    },
    body: JSON.stringify({
      model: "openai/gpt-oss-120b",
      messages,
      temperature: 0.7,
      max_tokens: 3000,
      reasoning_effort: "low",
    }),
  });
  const d = await r.json();
  return d.choices?.[0]?.message?.content || "(empty reply)";
}

async function handle(upd, env) {
  const allowed = env.ALLOWED_ID;

  // inline button callbacks (approve/reject drafts)
  if (upd.callback_query) {
    const cb = upd.callback_query;
    if (String(cb.from.id) !== allowed) {
      await tg(env, "answerCallbackQuery", { callback_query_id: cb.id, text: "Not authorized" });
      return;
    }
    const [kind, did] = (cb.data || "").split(":");
    const chat = cb.message.chat.id;
    const msg = cb.message.message_id;
    const kv = await env.KV.get("draft:" + did, "json");
    if (!kv) { await tg(env, "answerCallbackQuery", { callback_query_id: cb.id, text: "Expired" }); return; }
    // details button — full research + draft on demand
    if (kind === "dt") {
      await tg(env, "answerCallbackQuery", { callback_query_id: cb.id, text: "Details" });
      const lead = kv.lead || {};
      const txt = [
        `DETAILS — ${lead.name || "?"}`,
        `${lead.category || ""} · ${lead.address || ""}`,
        `Site: ${lead.website || "NONE"}`,
        `Channel: ${kv.channel || kv.meta || ""}`,
        kv.preview ? `Preview: ${kv.preview}` : "",
        "",
        kv.body || "",
      ].filter(Boolean).join("\n");
      await tg(env, "sendMessage", { chat_id: chat, text: txt.slice(0, 4000) });
      return;
    }
    // skip button — dismiss the card
    if (kind === "sk") {
      await tg(env, "editMessageText", {
        chat_id: chat, message_id: msg,
        text: "⏭️ Skipped.",
      });
      await tg(env, "answerCallbackQuery", { callback_query_id: cb.id, text: "Skipped" });
      return;
    }
    // translate button — on-demand Gujarati + Hindi version
    if (kind === "tr") {
      await tg(env, "answerCallbackQuery", { callback_query_id: cb.id, text: "Translating..." });
      try {
        const tr = await groq(env, [
          { role: "system", content: "You are a translator. Output ONLY the translations, no commentary. Format exactly:\nGUJARATI:\n<gujarati text>\nHINDI:\n<hindi text>" },
          { role: "user", content: kv.body },
        ]);
        await tg(env, "sendMessage", { chat_id: chat,
          text: ("TRANSLATIONS (for your reference — prospect gets English):\n\n" + tr).slice(0, 4000) });
      } catch (e) {
        await tg(env, "sendMessage", { chat_id: chat, text: "Translate failed: " + e.message });
      }
      return;
    }
    const status = kind === "ap" ? "APPROVED — queued to send" : kind === "rj" ? "REJECTED" : "needs edit — reply with new text";
    await tg(env, "editMessageText", {
      chat_id: chat, message_id: msg,
      text: (`${kind === "ap" ? "✅" : kind === "rj" ? "❌" : "✏️"} ${status}\n\n${kv.body}`).slice(0, 4000),
    });
    await tg(env, "answerCallbackQuery", { callback_query_id: cb.id, text: status });
    if (kind === "ap") {
      // queue approved draft — picked up by sender job
      const q = (await env.KV.get("outbox", "json")) || [];
      q.push({ ...kv, approved_at: Date.now() });
      await env.KV.put("outbox", JSON.stringify(q));
    }
    return;
  }

  const msg = upd.message;
  if (!msg || !msg.text) return;
  const chat = msg.chat.id;
  const uid = String(msg.from?.id || "");
  if (uid !== allowed) {
    await tg(env, "sendMessage", { chat_id: chat, text: "Not authorized." });
    return;
  }
  const text = msg.text.trim();

  if (text.startsWith("/start")) {
    await tg(env, "sendMessage", { chat_id: chat, text:
      "Hey — Sunny here.\n\nI can chat, plan, research leads and draft outreach. " +
      "Everything client-facing waits for your ✅ approval.\n\nCommands: /status /scan <city> /jobs /run <wf> /runs /code <task> /pause /resume /memory /remember <note>" });
    return;
  }
  if (text.startsWith("/status")) {
    await tg(env, "sendMessage", { chat_id: chat, text: "Online ✅ — Cloudflare Worker, Groq brain, always on." });
    return;
  }
  if (text.startsWith("/remember")) {
    const note = text.slice(9).trim();
    const mem = (await env.KV.get("memory", "text")) || "";
    await env.KV.put("memory", mem + `\n- ${new Date().toISOString()} ${note}`);
    await tg(env, "sendMessage", { chat_id: chat, text: "Noted ✅" });
    return;
  }
  if (text.startsWith("/memory")) {
    const mem = (await env.KV.get("memory", "text")) || "(empty)";
    await tg(env, "sendMessage", { chat_id: chat, text: mem.slice(-3000) || "(empty)" });
    return;
  }
  // agent freedom — boss can dispatch real jobs anytime
  if (text.startsWith("/scan")) {
    const city = text.slice(5).trim();
    if (!city) {
      await tg(env, "sendMessage", { chat_id: chat,
        text: "Usage: /scan <city>  e.g. /scan Jaipur, Rajasthan, India" });
      return;
    }
    const jobs = (await env.KV.get("jobs", "json")) || [];
    if (jobs.length >= 10) {
      await tg(env, "sendMessage", { chat_id: chat,
        text: "Job queue full (10 max). Wait for dispatch cycle." });
      return;
    }
    jobs.push({ type: "scan", city, at: new Date().toISOString(), by: "boss" });
    await env.KV.put("jobs", JSON.stringify(jobs));
    await tg(env, "sendMessage", { chat_id: chat,
      text: `🎯 Scan job queued: ${city}\nDispatcher picks it up within ~15 min.` });
    return;
  }
  if (text.startsWith("/pause") || text.startsWith("/resume")) {
    const pausing = text.startsWith("/pause");
    const ctrl = (await env.KV.get("control", "json")) || {};
    ctrl.paused = pausing;
    await env.KV.put("control", JSON.stringify(ctrl));
    await tg(env, "sendMessage", { chat_id: chat,
      text: pausing ? "⏸ All email sending PAUSED." : "▶ Sending RESUMED." });
    return;
  }
  if (text.startsWith("/council")) {
    const q = text.slice(8).trim();
    const jobs_c = (await env.KV.get("council", "json")) || {};
    await env.KV.put("council", JSON.stringify(
      { question: q || "Strategic review: what should the system focus on next?",
        options: ["India metros", "UAE/GCC", "US/UK dental",
                  "Southeast Asia", "Balanced rotation"],
        at: new Date().toISOString(), by: "boss" }));
    await tg(env, "sendMessage", { chat_id: chat,
      text: "🏛 Council convened — agents deliberate within ~15 min (dispatcher cycle). Decision will be posted here." });
    return;
  }
  if (text.startsWith("/code")) {
    const task = text.slice(5).trim();
    if (!task) {
      await tg(env, "sendMessage", { chat_id: chat,
        text: "Usage: /code <task> e.g. /code scrape physiotherapists in Jaipur and save to leads/jaipur.json" });
      return;
    }
    const jobs = (await env.KV.get("jobs", "json")) || [];
    if (jobs.length >= 10) {
      await tg(env, "sendMessage", { chat_id: chat, text: "Job queue full." });
      return;
    }
    jobs.push({ type: "codegen", task, at: new Date().toISOString(), by: "boss" });
    await env.KV.put("jobs", JSON.stringify(jobs));
    await tg(env, "sendMessage", { chat_id: chat,
      text: `🛠 Code-gen job queued: "${task.slice(0, 80)}"\nCode Smith writes + tests it within ~15 min.` });
    return;
  }
  if (text.startsWith("/jobs")) {
    const jobs = (await env.KV.get("jobs", "json")) || [];
    await tg(env, "sendMessage", { chat_id: chat,
      text: jobs.length ? "Queued jobs:\n" + jobs.map((j, i) =>
        `${i + 1}. ${j.type}: ${j.city} (${j.at.slice(11, 16)}Z)`).join("\n")
        : "No jobs queued." });
    return;
  }
  // remote control — boss can fire ANY workflow on demand
  if (text.startsWith("/run") || text.startsWith("/runs")) {
    const GH = "https://api.github.com/repos/ojgauswami/shunyaAGI";
    const H = { "Authorization": "Bearer " + (env.GH_TOKEN || ""),
      "Accept": "application/vnd.github+json",
      "User-Agent": "sunny-ops", "X-GitHub-Api-Version": "2022-11-28" };
    if (text.startsWith("/runs")) {
      try {
        const r = await fetch(GH + "/actions/runs?per_page=8", { headers: H });
        const d = await r.json();
        const lines = (d.workflow_runs || []).map(w =>
          `${w.status === "completed" ? (w.conclusion === "success" ? "✅" : "❌") : "⏳"} ${w.name} — ${w.created_at.slice(5, 16).replace("T", " ")}`);
        await tg(env, "sendMessage", { chat_id: chat,
          text: "Recent runs:\n" + (lines.join("\n") || "none") });
      } catch (e) {
        await tg(env, "sendMessage", { chat_id: chat, text: "GitHub API error: " + e.message });
      }
      return;
    }
    const wf = text.slice(4).trim().toLowerCase().replace(/\s+/g, "-");
    if (!wf) {
      await tg(env, "sendMessage", { chat_id: chat,
        text: "Usage: /run <workflow> e.g. /run lead-pipeline\nAvailable: lead-pipeline, send-outreach, reply-monitor, client-hunter, self-heal, agent-dispatch, follow-up, freelance-digest, morning-digest" });
      return;
    }
    try {
      const lr = await fetch(GH + "/actions/workflows", { headers: H });
      const ld = await lr.json();
      const match = (ld.workflows || []).find(w =>
        w.path.toLowerCase().includes(wf) || w.name.toLowerCase().replace(/\s+/g, "-").includes(wf));
      if (!match) {
        await tg(env, "sendMessage", { chat_id: chat, text: `No workflow matching "${wf}".` });
        return;
      }
      const dr = await fetch(GH + "/actions/workflows/" + match.id + "/dispatches",
        { method: "POST", headers: { ...H, "Content-Type": "application/json" },
          body: JSON.stringify({ ref: "main" }) });
      await tg(env, "sendMessage", { chat_id: chat,
        text: dr.status === 204 ? `🚀 Fired: ${match.name}` : `Dispatch failed (${dr.status})` });
    } catch (e) {
      await tg(env, "sendMessage", { chat_id: chat, text: "GitHub error: " + e.message });
    }
    return;
  }

  // conversation memory in KV (last 20 msgs)
  const hist = (await env.KV.get("hist:" + chat, "json")) || [];
  hist.push({ role: "user", content: text });
  const mem = (await env.KV.get("memory", "text")) || "";
  const sys = SYSTEM + "\n\nMEMORY:\n" + mem.slice(-3000);
  const msgs = [{ role: "system", content: sys }, ...hist.slice(-20)];

  await tg(env, "sendChatAction", { chat_id: chat, action: "typing" });
  let reply;
  try { reply = await groq(env, msgs); }
  catch (e) { reply = "Brain error: " + e.message; }
  hist.push({ role: "assistant", content: reply });
  await env.KV.put("hist:" + chat, JSON.stringify(hist.slice(-30)));

  // extract [DRAFT] blocks -> inline keyboard approvals
  const draftRe = /\[DRAFT\s+([^\]]*)\]([\s\S]*?)\[\/DRAFT\]/g;
  let clean = reply, m, i = 0;
  const drafts = [];
  while ((m = draftRe.exec(reply)) !== null) drafts.push({ meta: m[1].trim(), body: m[2].trim() });
  clean = reply.replace(draftRe, "").trim();
  for (const d of drafts) {
    const did = `${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
    await env.KV.put("draft:" + did, JSON.stringify({ ...d, chat }));
    await tg(env, "sendMessage", {
      chat_id: chat,
      text: `📋 DRAFT (${d.meta})\n\n${d.body}\n\nApprove to queue for sending.`.slice(0, 4000),
      reply_markup: { inline_keyboard: [
        [
          { text: "✅ Approve", callback_data: `ap:${did}` },
          { text: "✏️ Edit", callback_data: `ed:${did}` },
          { text: "❌ Reject", callback_data: `rj:${did}` },
        ],
        [ { text: "🌐 Translate (GU/HI)", callback_data: `tr:${did}` } ],
      ]},
    });
  }
  if (clean) await tg(env, "sendMessage", { chat_id: chat, text: clean.slice(0, 4000) });
}
'''

worker = worker.replace("__KNOWLEDGE__", json.dumps(knowledge))
dash_file = ROOT / "cloud" / "dash.html"
if dash_file.exists():
    worker = worker.replace("__DASH_HTML__", json.dumps(dash_file.read_text(encoding="utf-8")))
out = ROOT / "cloud" / "worker.js"
out.parent.mkdir(exist_ok=True)
out.write_text(worker, encoding="utf-8")
print("worker.js written:", out, len(worker), "bytes")
