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

STYLE: text like a real person — short, 1-3 lines, no walls of text, no
"As an AI", no emoji spam. Hinglish ok if boss uses it.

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
      const memory = (await env.KV.get("memory", "text")) || "";
      const sent = outbox.filter(d => d.sent).length;
      const pending = outbox.filter(d => !d.sent && !d.dead).length;
      const dead = outbox.filter(d => d.dead).length;
      return new Response(JSON.stringify({
        outbox_total: outbox.length, sent, pending, dead,
        recipients: recipients.length, stats, memory: memory.slice(-2000),
        control,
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
        ],
        recent: outbox.slice(-12).map(d => ({
          to: d.to, name: (d.lead && d.lead.name) || "?",
          sent: !!d.sent, dead: !!d.dead,
          at: d.sent_at ? new Date(d.sent_at).toISOString().slice(0,16) : "" })),
        ts: Date.now(),
      }), { headers: { "Content-Type": "application/json",
        "Access-Control-Allow-Origin": "*" } });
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

const DASH_HTML = `<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#0d1117">
<link rel="manifest" href='data:application/manifest+json,{"name":"Shunya Ops","short_name":"Shunya","display":"standalone","background_color":"%230d1117","theme_color":"%230d1117"}'>
<title>Shunya Ops</title><style>
*{box-sizing:border-box}body{background:radial-gradient(circle at 50% 38%,#1a2340,#0d1117 70%);color:#c9d1d9;font-family:monospace;margin:0;overflow:hidden;height:100vh}
#sys{position:relative;width:100vw;height:62vh}
#sun{position:absolute;left:50%;top:38%;width:74px;height:74px;margin:-37px;border-radius:50%;
 background:radial-gradient(circle,#ffd76a,#ff8c42 60%,#ff5722);box-shadow:0 0 40px #ff8c42,0 0 90px #ff5722aa;
 display:flex;align-items:center;justify-content:center;color:#3a1c00;font-weight:bold;font-size:11px;text-align:center;cursor:pointer}
.orbit{position:absolute;left:50%;top:38%;border:1px solid #21262d;border-radius:50%;transform:translate(-50%,-50%)}
.planet{position:absolute;width:56px;height:56px;margin:-28px;border-radius:50%;cursor:pointer;
 display:flex;align-items:center;justify-content:center;text-align:center;font-size:9px;color:#fff;
 border:2px solid #ffffff33;transition:transform .15s}
.planet:active{transform:scale(1.25)}
.planet .lbl{position:absolute;top:60px;white-space:nowrap;font-size:10px;color:#8b949e}
#panel{position:fixed;left:0;right:0;bottom:0;max-height:46vh;overflow-y:auto;background:#161b22ee;
 border-top:2px solid #58a6ff;padding:14px;font-size:13px;backdrop-filter:blur(6px)}
#panel h3{margin:0 0 4px;color:#58a6ff;font-size:16px}
.stat{display:inline-block;background:#0d1117;border:1px solid #30363d;border-radius:6px;padding:6px 10px;margin:4px 6px 4px 0;font-size:12px}
.num{color:#3fb950;font-weight:bold}
button{background:#238636;color:#fff;border:0;border-radius:6px;padding:8px 14px;font-family:monospace;font-size:13px;margin:4px 4px 0 0}
button.stop{background:#da3633}
table{width:100%;border-collapse:collapse;font-size:11px;margin-top:8px}
td,th{padding:4px;border-bottom:1px solid #21262d;text-align:left}
.hdr{position:absolute;top:8px;left:12px;font-size:12px;color:#58a6ff}
.hdr .sub{color:#8b949e;font-size:10px}
</style></head><body>
<div class=hdr>⚡ SHUNYA OPS<div class=sub id=clock></div></div>
<div id=sys><div id=sun onclick="show('core')">SHUNYA<br>CORE</div></div>
<div id=panel><p style="color:#8b949e">Tap any agent planet to see what it's doing.</p></div>
<script>
let AG=[],T=0;
const COLORS={hunter:'#f778ba',researcher:'#58a6ff',writer:'#3fb950',sender:'#d29922',monitor:'#f85149',scout:'#a371f7',brain:'#ffd76a'};
const sys=document.getElementById('sys');
function buildOrbits(){
 document.querySelectorAll('.orbit,.planet').forEach(e=>e.remove());
 const rings=[{r:90,s:0.5},{r:140,s:0.35},{r:190,s:0.22}];
 AG.forEach((a,i)=>{
  const ring=rings[i%3], rev=i>=3;
  const orb=document.createElement('div');orb.className='orbit';
  const d=ring.r*2;orb.style.width=orb.style.height=d+'px';sys.appendChild(orb);
  const p=document.createElement('div');p.className='planet';p.id='p_'+a.id;
  p.style.background='radial-gradient(circle at 35% 35%,'+COLORS[a.id]+'cc,#'+COLORS[a.id].slice(1)+'44)';
  p.innerHTML=(a.name.split(' ')[0])+'<span class=lbl>'+a.name+'</span>';
  p.onclick=()=>show(a.id);sys.appendChild(p);
  a._orb=orb;a._p=p;a._ring=ring;a._rev=rev;a._ang=Math.random()*6.28;a._idx=i;
 });
}
function pos(){
 const w=sys.clientWidth,h=sys.clientHeight,cx=w/2,cy=h*0.5;
 AG.forEach(a=>{
  const rx=a._ring.r*(w/340), ry=a._ring.r*0.42*(h/300);
  const x=cx+Math.cos(a._ang)*rx, y=cy+Math.sin(a._ang)*ry;
  a._p.style.left=x+'px';a._p.style.top=y+'px';
  a._orb.style.left=cx+'px';a._orb.style.top=cy+'px';
  a._orb.style.width=a._orb.style.height=(a._ring.r*2*(w/340))+'px';
 });
}
function tick2(){T+=0.016;AG.forEach(a=>{a._ang+=(a._rev?-1:1)*a._ring.s*0.13;});pos();requestAnimationFrame(tick2)}
function show(id){
 const a=AG.find(x=>x.id===id)||{id:'core',name:'Shunya Core',role:'Main brain — orchestrates all agents',status:'active',metric:'24/7'};
 const d=window._d||{};
 let extra='';
 if(id==='sender')extra='<br><button class='+(d.control&&d.control.paused?'':'stop')+' onclick="cmd(\\''+(d.control&&d.control.paused?'resume':'pause')+'\\')">'+(d.control&&d.control.paused?'▶ Resume Sending':'⏸ Pause Sending')+'</button>';
 document.getElementById('panel').innerHTML=
  '<h3 style="color:'+(COLORS[id]||'#58a6ff')+'">'+a.name+'</h3><div>'+a.role+'</div>'+
  '<div class=stat>Status: <span class=num>'+(a.status==='paused'?'PAUSED':a.status)+'</span></div>'+
  '<div class=stat>Metric: <span class=num>'+a.metric+'</span></div>'+extra+
  (id==='core'?'<div class=stat>Emails sent: <span class=num>'+d.sent+'</span></div><div class=stat>Pending: <span class=num>'+d.pending+'</span></div><div class=stat>Leads: <span class=num>'+(d.stats?d.stats.total_leads:0)+'</span></div>':'');
}
async function cmd(action){
 await fetch('/dash/cmd',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action})});
 load();
}
async function load(){
 try{
  const d=await(await fetch('/dash/api')).json();window._d=d;
  if(!AG.length){AG=d.agents;buildOrbits();tick2();}
  else AG.forEach((a,i)=>{const na=d.agents[i];if(na){a.status=na.status;a.metric=na.metric;}});
  document.getElementById('clock').textContent=new Date().toLocaleTimeString();
  if(!window._sel)show('core');
 }catch(e){}
}
load();setInterval(load,30000);
</script></body></html>`;

async function tg(env, method, body) {
  const r = await fetch(`https://api.telegram.org/bot${env.TG_TOKEN}/${method}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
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
      "Everything client-facing waits for your ✅ approval.\n\nCommands: /status /memory /remember <note>" });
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
out = ROOT / "cloud" / "worker.js"
out.parent.mkdir(exist_ok=True)
out.write_text(worker, encoding="utf-8")
print("worker.js written:", out, len(worker), "bytes")
