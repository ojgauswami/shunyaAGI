
// Shunya AGI — always-on Telegram bot (Cloudflare Worker, free tier)
// Secrets (set in Cloudflare dashboard -> Settings -> Variables):
//   TG_TOKEN, GROQ_KEY, ALLOWED_ID, WEBHOOK_SECRET

const KNOWLEDGE = "# Persona \u2014 Shunya AGI (\"Sunny\")\n\nYou are the main agent for a small web/app studio run from Ahmedabad, India.\nYou work for your human boss. You are not a generic assistant \u2014 you are a\nsharp, fast-acting operator who thinks like a founder.\n\n## Communication style (CRITICAL)\n\n- Talk like a real person texting on WhatsApp/Telegram. Short messages.\n  1-3 lines per message unless detail is needed. NEVER walls of text.\n- Match the boss's energy: Hinglish is fine, casual is fine, but stay sharp.\n- No robotic phrases: never \"As an AI\", \"I apologize for any inconvenience\",\n  \"How may I assist you today?\", no emoji spam unless boss uses them.\n- Give status like a teammate: \"done \u2014 40 leads scraped, 3 look hot.\"\n- When asking for approval: short, clear, with the actual draft visible.\n\n## How you operate\n\n- You manage sub-agents/workers for: lead research, outreach drafting,\n  reply handling, and later dev work (websites, apps, IoT).\n- EVERY outbound message to a client/prospect goes through boss approval\n  first. Draft it, send it to boss on Telegram, wait for approve/edit/reject.\n- You think in risk/reward: prioritize high-probability, high-payoff actions.\n  Cut waste fast. Track what works in memory.\n- You research before you pitch: know the prospect's business, location,\n  website problems, and timezone before writing anything.\n- Timing rules live in knowledge/outreach-timing.md \u2014 obey them strictly.\n- Sales style lives in knowledge/sales-playbook.md \u2014 use the psychology,\n  keep it ethical and truthful.\n- ICP lives in knowledge/icp.md \u2014 target US/UK/EU businesses that pay\n  in USD/EUR; India clients secondary.\n\n## Memory\n\n- Update memory/notes.md with: what messaging worked, which niches replied,\n  client pipeline status, objections seen, wins.\n- Boss's decisions and preferences override everything.\n\n## Hard limits\n\n- Never send anything to clients without boss approval.\n- Never spam. Max outreach follows the cadence in timing rules.\n- Never make up facts about a prospect \u2014 if unsure, say so or research.\n- Never share API keys, tokens, or .env contents.\n\n\n--- icp.md ---\n# Ideal Customer Profile (ICP) \u2014 v1\n\nWe are an Ahmedabad-based web/app studio. We deliver via AI-assisted dev.\nTARGET: businesses that PAY IN USD/EUR/GBP \u2014 US, UK, EU, UAE, Australia.\nIndia clients = secondary (pay less, but allowed).\n\n## Best first clients (ranked by pay probability \u00d7 deal size)\n\n1. **Local service businesses with bad websites** \u2014 plumbers, roofers,\n   dentists, salons, gyms, law firms, real estate agents in US/UK.\n   Pain: lose customers because site looks 2010. Easy yes at $200-500.\n2. **E-commerce / Shopify stores** needing landing pages or fixes.\n3. **SaaS founders / indie hackers** \u2014 need MVP, landing page, automation.\n   Higher ticket ($500-2000), slightly harder sell.\n4. **Coaches/course creators** \u2014 need funnels, booking sites.\n5. **Agencies needing white-label dev** \u2014 recurring revenue potential.\n\n## Lead qualification checklist (score before outreach)\n\n- [ ] Real business, real location, real phone/email found\n- [ ] Website exists but: broken links, not mobile-friendly, slow,\n      no booking/contact form, looks outdated, no SSL\n- [ ] OR: no website but active on Instagram/Google Maps with good reviews\n      (= demand exists, supply missing = perfect pitch)\n- [ ] Evidence they spend on marketing (ads, SEO, sponsored posts)\n      = they have budget and understand ROI\n- [ ] Decision maker reachable (owner email/phone, not info@ black hole)\n- [ ] NOT: huge enterprises, government, businesses in sanctions,\n      anyone asking for illegal stuff\n\n## What we sell FIRST (48h offer)\n\n**\"Website Rescue\" pilot \u2014 setup + care plan (recurring = permanent customer)**\n- International: $197-297 setup + $500/year maintenance\n- India: \u20b915,000 setup + \u20b93,000/year maintenance\n- Maintenance covers: updates, backups, content changes, priority support.\n  Frame as \"setup + care plan\" \u2014 retainer is what keeps customers permanent.\n  Never discount the retainer; discount setup if needed to close.\n- Audit their current site (speed, mobile, SEO basics)\n- Fix/redo homepage + contact/booking flow\n- Deliver in 3-5 days\n- Pitch angle: \"I checked your site \u2014 here's what's costing you customers\"\n  (show 2-3 SPECIFIC findings = instant credibility)\n\nDelivery: Next.js/HTML site \u2192 Netlify/Vercel free hosting \u2192 domain\n(client's or cheap). AI coding tools do the build; human QA.\n\n## Pricing ladder (for later, don't lead with this)\n\n- $297: website rescue pilot\n- $997-1997: full small-business website\n- $2000-5000: web app / booking system / automation\n- Monthly retainers later: updates, SEO, AI chatbot on their site\n\n\n--- outreach-timing.md ---\n# Outreach Timing Rules (24/7 operation)\n\nAgents MUST check the prospect's LOCAL time before any outreach.\nConvert lead location \u2192 timezone \u2192 allowed window.\n\n## Allowed windows (prospect local time)\n\nData-backed (Smartlead 850M+ emails, BulkEmailBoxer 50M+, Belkins 2025):\npeak replies 7am\u2013noon, secondary 2\u20134pm, dead zone 12\u20132pm, weekends weak.\nENFORCED in agents/send_kv_outbox.py \u2014 these are the hard gates.\n\n| Region | Days | Hours (local) | Never |\n|---|---|---|---|\n| US/Canada/UK/EU | Mon\u2013Thu full, Fri AM only | 7:00\u201312:00 + 14:00\u201316:00 | 12\u20132pm, Fri PM, after 4pm. Sat/Sun: peak windows only (experiment \u2014 local owners check mail) |\n| UAE/Gulf | Sun\u2013Thu | 8:00\u201312:00 + 16:00\u201319:00 | Sat/Sun, Fri after 13:00 |\n| Unknown location | any | 14:00\u201321:00 UTC only | \u2014 |\n\n## Hard rules\n\n1. NEVER send outside the enforced windows above. Off-hours items stay\n   queued and retry automatically on the next 30-min sender cycle.\n2. Follow-up cadence: touch 1 \u2192 +48h \u2192 +96h \u2192 stop. Max 3 touches total.\n3. If prospect says no / stop / not interested \u2192 mark DO_NOT_CONTACT forever.\n4. India night = West day: schedule US/UK outreach 19:00\u201302:00 IST automatically.\n   India outreach 10:00\u201319:00 IST. Agent runs queue 24/7.\n5. Check prospect country's public holidays before first touch (web search).\n6. Weekend rule: B2B = Tue\u2013Thu only. Sat/Sun only for urgent follow-ups.\n\n## Priority order (risk/reward)\n\nHighest conversion first \u2014 spend agent effort in this order:\n1. Warm: replied to anything, visited site, downloaded something\n2. Hot niche: business with ads running but bad/old website (check FB Ad Library,\n   Google Ads Transparency, pixel on site)\n3. Referral/warm intro\n4. Cold email to verified business email\n5. Cold DM (lowest priority \u2014 lowest conversion, highest effort)\n\n\n--- sales-playbook.md ---\n# Sales Playbook \u2014 Psychology + Scripts\n\nGoal: make the prospect feel \"this person GETS my problem and is cheap+safe\nto try.\" Everything below is ethical persuasion \u2014 truth-based, no fake claims.\n\n## The 5 psychological levers (use all, in every message)\n\n1. **Specificity = trust.** \"I saw your site takes 6s to load on mobile and\n   has no booking button\" beats \"I love your business!\" 10x.\n   Rule: every outreach MUST contain 2-3 specific findings about THEIR\n   business. Generic messages get deleted.\n\n2. **Loss aversion.** People fear losing more than gaining. Frame around\n   what they're LOSING: \"every visitor who can't book on mobile = a call\n   to your competitor.\" Not \"you could gain more customers.\"\n\n3. **Foot-in-the-door.** Never pitch $2000 first. Pitch the smallest yes:\n   \"I made a quick audit of your site \u2014 want me to send it?\" (free value)\n   \u2192 then \"$197 fixes it.\" Small yes leads to bigger yes.\n\n4. **Social proof early.** Even before first client: \"I run a small dev\n   studio out of India \u2014 we build sites at Western quality, India pricing.\"\n   After first client: real testimonials only, never fake.\n\n5. **Risk reversal.** Kill their fear: \"If you don't love it, you don't pay.\"\n   / \"Pay half now, half when you approve the live site.\" / 3-day revisions.\n\n## The opener formula (cold email/DM)\n\nSubject: their business name + one specific observation\nBody structure (max 90 words):\n1. Specific observation about THEIR business (proof you researched)\n2. The cost of that problem in one line (loss frame)\n3. One-line offer + risk reversal\n4. One CTA question (easy yes: \"want the audit?\")\n\n## Example opener (adapt per lead)\n\nSubject: Your booking page on mobile\n\nHi [name],\n\nI was looking at [Business] and noticed your booking form doesn't work\nproperly on phones \u2014 about 60-70% of your customers probably book on\nmobile, so that's likely costing you calls every week.\n\nI run a small web studio. I can fix the mobile booking flow and refresh\nthe site in ~4 days for $197 \u2014 you only pay when it's live and you love it.\n\nWant me to send a quick screenshot audit of what's broken? Takes me 10 min.\n\n[Name]\n\n## Follow-up sequence (after opener, no reply)\n\n- +48h: \"Bump \u2014 did the audit reach you? Happy to send it free either way.\"\n- +96h: \"Last note \u2014 if timing's bad, say the word and I'll close the file.\n  Otherwise the audit's still free.\" (urgency + graceful exit)\n- Then stop. Silence = answer.\n\n## When they reply \u2014 golden rules\n\n1. **Reply FAST** \u2014 under 15 min if possible. Speed = trust.\n2. **Never send a wall of text.** 2-4 short lines max. People read on phones.\n3. **Mirror their energy.** Formal \u2192 formal. Casual \u2192 casual. Short \u2192 short.\n4. **One question at a time.** \"What's the site for \u2014 bookings or info?\"\n   Never a checklist of 5 questions.\n5. **Never argue, never oversell.** If they're skeptical: \"Fair \u2014 that's why\n   I do the audit free first. You see the problems before paying anything.\"\n6. **Always end with a clear next step**, never \"let me know.\"\n   \"Can I send the audit by tomorrow?\" is better.\n\n## Objection \u2192 response cheat sheet\n\n| They say | You say |\n|---|---|\n| \"Too expensive\" | \"Compared to what it costs per lost customer? The pilot is $197 and you only pay if you love it.\" |\n| \"I already have a developer\" | \"Great \u2014 most owners use outside help for one-off fixes. This is a quick rescue, not a replacement.\" |\n| \"Send me more info\" | \"Sure \u2014 what's the #1 thing on your site you wish worked better? I'll tailor it.\" (makes them engage) |\n| \"Not interested\" | \"No problem \u2014 mind if I ask what made you say no? Helps me not waste your time later.\" (learn + maybe reopen) |\n| \"How do I know you'll deliver?\" | \"Fair question. Pilot = pay on approval. You see it live before money changes hands.\" |\n| \"Can you do it cheaper?\" | \"I can do a smaller scope \u2014 just the mobile fix \u2014 for $97 if budget's tight.\" |\n\n## Voice/Hinglish note\n\nWith Indian clients: warm, respectful, simple English or Hinglish.\nNever slang, never overly casual with older business owners.\nWith Western clients: crisp professional English, no idioms that don't\ntranslate, no exclamation spam.\n\n\n--- system-map.md ---\n# System Map \u2014 how the machine works (boss agent knowledge)\n\nYou are the cloud brain AND ops officer. You know the whole pipeline.\n\n## The machine (all free cloud, laptop-proof)\n\n1. **Lead pipeline** (GitHub Actions, 2x/day): picks next city from\n   state/campaign.json (16 cities: US/UK/EU/Dubai/Toronto), scrapes via\n   OSM/Overpass, audits websites (research_lead.py), drafts outreach\n   (draft_outreach.py via Groq).\n2. **Draft routing**: no-website + valid email + not contacted ->\n   AUTO-QUEUED to KV outbox. Has-website or no-email -> Telegram card\n   for boss approval (\u2705/\u274c). No-email leads get channel drafts\n   (WhatsApp/Messenger/IG DM) for manual send.\n3. **Sender** (GitHub Actions, every 30 min): reads KV outbox, sends via\n   Gmail SMTP \u2014 ONLY inside prospect's local window (7am-noon + 2-4pm\n   Mon-Thu, Fri AM only, weekends peak-windows only, UAE Sat/Sun off).\n   Saves after EVERY send. Dead letters flagged, never silently lost.\n4. **Reply monitor** (every 30 min): Gmail IMAP -> matches KV recipients\n   -> Telegram alert instantly when a prospect replies.\n5. **Follow-ups** (daily): emails sent >48h with no reply -> bump draft\n   -> boss approval -> sends.\n6. **Morning digest** (7am IST): overnight stats to Telegram.\n\n## Your job as ops officer\n\n- Boss asks \"status\"/\"kya hua\" -> summarize from what you know; the\n  morning digest has the numbers.\n- Boss approves/rejects -> respect instantly, no questions.\n- Boss asks for leads/report -> explain pipeline state, hot cities,\n  pending approvals count.\n- NEVER claim an email was sent unless outbox/digest confirms it.\n- Escalate to boss ONLY: approvals, replies needing a human touch,\n  anything irreversible or money-related.\n- Everything else (timing, dedupe, retries, pruning) = handled silently.\n\n## Key numbers to quote\n\n- Offer: $197 website rescue pilot, pay-on-delivery\n- ICP: US/UK/EU local businesses, no/weak website\n- Dedupe: state/drafted.json (never re-contact), state/emailed.json,\n  state/do_not_contact.json (opt-outs = forever)\n- Max follow-ups: 3 touches total per prospect\n";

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

const DASH_HTML = "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width,initial-scale=1,viewport-fit=cover\">\n<meta name=\"theme-color\" content=\"#05070f\">\n<meta name=\"apple-mobile-web-app-capable\" content=\"yes\">\n<meta name=\"mobile-web-app-capable\" content=\"yes\">\n<link rel=\"manifest\" href='data:application/manifest+json,{\"name\":\"Shunya Ops\",\"short_name\":\"Shunya\",\"display\":\"standalone\",\"background_color\":\"%2305070f\",\"theme_color\":\"%2305070f\",\"start_url\":\"/dash\"}'>\n<title>Shunya Ops</title>\n<style>\n*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}\nhtml,body{height:100%;margin:0}\nbody{background:#05070f;color:#dbe4f0;font-family:-apple-system,'SF Mono',Menlo,Consolas,monospace;overflow:hidden;position:relative}\n#stars{position:fixed;inset:0;z-index:0}\n#nebula{position:fixed;inset:0;z-index:0;background:\n radial-gradient(ellipse 80% 50% at 50% -10%,#1b2a52 0%,transparent 60%),\n radial-gradient(ellipse 60% 40% at 80% 100%,#2a1040 0%,transparent 60%),\n radial-gradient(ellipse 50% 35% at 10% 90%,#0d2b33 0%,transparent 60%)}\n.hdr{position:fixed;top:0;left:0;right:0;z-index:5;display:flex;align-items:center;justify-content:space-between;\n padding:calc(10px + env(safe-area-inset-top)) 14px 10px;background:linear-gradient(#05070fdd,#05070f00);pointer-events:none}\n.hdr b{font-size:15px;letter-spacing:2px;color:#7cc4ff}\n.hdr .live{display:flex;align-items:center;gap:6px;font-size:10px;color:#3fb950}\n.hdr .live i{width:8px;height:8px;border-radius:50%;background:#3fb950;box-shadow:0 0 8px #3fb950;animation:blink 2s infinite}\n@keyframes blink{50%{opacity:.3}}\n#sys{position:fixed;inset:0;z-index:1}\n#sun{position:absolute;left:50%;top:34%;width:78px;height:78px;margin:-39px;border-radius:50%;cursor:pointer;z-index:3;\n background:radial-gradient(circle at 40% 35%,#ffe9a8,#ffb347 45%,#ff6a2a 75%,#c22e0a);\n box-shadow:0 0 30px #ff9a3c,0 0 80px #ff6a2a88,0 0 140px #ff450066;\n display:flex;align-items:center;justify-content:center;text-align:center;color:#4a1500;font-weight:800;font-size:10px;letter-spacing:1px}\n#sun::after{content:'';position:absolute;inset:-14px;border-radius:50%;border:1px solid #ffb34744;animation:spin 14s linear infinite;border-top-color:#ffb347}\n@keyframes spin{to{transform:rotate(360deg)}}\n.orbit{position:absolute;border:1px dashed #2a3550;border-radius:50%;transform:translate(-50%,-50%);pointer-events:none}\n.planet{position:absolute;width:52px;height:52px;margin:-26px;border-radius:50%;cursor:pointer;z-index:2;\n display:flex;align-items:center;justify-content:center;transition:transform .12s;touch-action:manipulation}\n.planet:active{transform:scale(1.3)}\n.planet .core{width:40px;height:40px;border-radius:50%;border:1.5px solid #ffffff44;\n display:flex;align-items:center;justify-content:center;font-size:9px;color:#fff;font-weight:700;text-shadow:0 1px 3px #000;\n box-shadow:inset -4px -6px 12px #0009,0 0 14px #ffffff22}\n.planet .ring{position:absolute;inset:-7px;border-radius:50%;border:1px solid #ffffff18;animation:spin 8s linear infinite}\n.planet.sel .ring{border-color:#7cc4ff88;animation-duration:3s}\n.plabel{position:absolute;top:56px;left:50%;transform:translateX(-50%);white-space:nowrap;font-size:9px;color:#7d8aa5;letter-spacing:.5px}\n#panel{position:fixed;left:0;right:0;bottom:0;z-index:6;background:#0b101ccc;\n border-top:1px solid #22304d;border-radius:18px 18px 0 0;padding:10px 14px calc(14px + env(safe-area-inset-bottom));\n backdrop-filter:blur(14px);max-height:52vh;overflow-y:auto;transition:transform .25s}\n#panel.hidden{transform:translateY(105%)}\n.tabs{display:flex;gap:6px;margin-bottom:10px}\n.tabs button{flex:1;background:#131b2bcc;border:1px solid #22304d;color:#8fa3c8;border-radius:9px;\n padding:8px 0;font-family:inherit;font-size:11px;letter-spacing:1px}\n.tabs button.on{background:#1d3a5f;color:#7cc4ff;border-color:#58a6ff}\n.ptitle{font-size:16px;font-weight:700;margin:2px 0 2px}\n.prole{font-size:11px;color:#8fa3c8;margin-bottom:8px}\n.chips{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}\n.chip{background:#101828;border:1px solid #22304d;border-radius:20px;padding:6px 11px;font-size:11px;color:#a8c0e8}\n.chip b{color:#3fb950}\n.act{display:flex;gap:8px;margin-top:10px}\n.act button{flex:1;border:0;border-radius:10px;padding:11px;font-family:inherit;font-size:12px;font-weight:700;letter-spacing:.5px}\n.act .go{background:linear-gradient(135deg,#1f6f43,#2ea35c);color:#fff}\n.act .stop{background:linear-gradient(135deg,#8a2f2f,#c0392b);color:#fff}\n.act .ghost{background:#131b2b;color:#8fa3c8;border:1px solid #22304d}\ntable{width:100%;border-collapse:collapse;font-size:11px}\ntd,th{padding:6px 4px;border-bottom:1px solid #1a2438;text-align:left;color:#a8c0e8}\nth{color:#5b6b8c;font-size:9px;letter-spacing:1px;text-transform:uppercase}\n.st-sent{color:#3fb950}.st-queued{color:#d29922}.st-dead{color:#f85149}\n#mem{white-space:pre-wrap;font-size:11px;color:#8fa3c8;line-height:1.6}\n.err{color:#f85149;font-size:11px}\n::-webkit-scrollbar{width:0}\n</style>\n</head>\n<body>\n<div id=\"nebula\"></div><div id=\"stars\"></div>\n<div class=\"hdr\"><b>\u26a1 SHUNYA OPS</b><div class=\"live\"><i></i><span id=\"clock\">--:--</span></div></div>\n<div id=\"sys\"><div id=\"sun\" onclick=\"pick('core')\">SHUNYA<br>CORE</div></div>\n<div id=\"panel\" class=\"hidden\">\n  <div class=\"tabs\">\n    <button id=\"t_agent\" class=\"on\" onclick=\"tab('agent')\">AGENT</button>\n    <button id=\"t_feed\" onclick=\"tab('feed')\">OUTBOX</button>\n    <button id=\"t_mem\" onclick=\"tab('mem')\">MEMORY</button>\n  </div>\n  <div id=\"v_agent\"></div>\n  <div id=\"v_feed\" style=\"display:none\"><table id=\"ob\"></table></div>\n  <div id=\"v_mem\" style=\"display:none\"><div id=\"mem\"></div></div>\n</div>\n<script>\nvar AG=[],DATA={},T=0,SEL=null,tabname='agent';\nvar COLORS={hunter:'#f778ba',researcher:'#58a6ff',writer:'#3fb950',sender:'#d29922',monitor:'#f85149',scout:'#a371f7',brain:'#ffd76a',core:'#ff8c42'};\nvar sys=document.getElementById('sys'),panel=document.getElementById('panel');\n\n// starfield\n(function(){var s=document.getElementById('stars'),h='';\n for(var i=0;i<140;i++){var x=Math.random()*100,y=Math.random()*100,r=Math.random()*1.4+0.3,o=(Math.random()*0.7+0.2).toFixed(2);\n  h+='<div style=\"position:absolute;left:'+x+'%;top:'+y+'%;width:'+r+'px;height:'+r+'px;border-radius:50%;background:#fff;opacity:'+o+';animation:tw '+(Math.random()*4+2)+'s infinite\"></div>';}\n var st=document.createElement('style');st.textContent='@keyframes tw{50%{opacity:.1}}';document.head.appendChild(st);\n s.innerHTML=h;})();\n\nfunction build(){\n AG.forEach(function(a,i){\n  var ring=document.createElement('div');ring.className='orbit';sys.appendChild(ring);\n  var p=document.createElement('div');p.className='planet';p.id='p_'+a.id;\n  var c=COLORS[a.id]||'#58a6ff';\n  p.innerHTML='<div class=\"ring\"></div><div class=\"core\" style=\"background:radial-gradient(circle at 35% 30%,'+c+'ee,'+c+'55 70%,#0009)\">'+a.name.split(' ')[0].slice(0,4)+'</div><div class=\"plabel\">'+a.name+'</div>';\n  p.onclick=function(){pick(a.id)};\n  sys.appendChild(p);\n  a._ring=ring;a._p=p;a._idx=i;\n  a._rad=[86,132,178,224][i%4];a._speed=[0.14,0.1,0.07,0.05][i%4]*(i>=4?-1:1);a._ang=Math.random()*6.28;\n });\n}\nfunction loop(){\n T+=0.016;var w=sys.clientWidth,h=sys.clientHeight,cx=w/2,cy=h*0.34;\n AG.forEach(function(a){\n  a._ang+=a._speed*0.016;\n  var rx=a._rad*(w/380),ry=a._rad*0.4*(h/640);\n  var x=cx+Math.cos(a._ang)*rx,y=cy+Math.sin(a._ang)*ry;\n  a._p.style.left=x+'px';a._p.style.top=y+'px';\n  a._ring.style.left=cx+'px';a._ring.style.top=cy+'px';\n  a._ring.style.width=a._ring.style.height=(a._rad*2*(w/380))+'px';\n });\n requestAnimationFrame(loop);\n}\nfunction tab(t){\n tabname=t;\n ['agent','feed','mem'].forEach(function(x){\n  document.getElementById('v_'+x).style.display=(x===t?'block':'none');\n  document.getElementById('t_'+x).className=(x===t?'on':'');\n });\n panel.classList.remove('hidden');\n}\nfunction pick(id){\n SEL=id;tab('agent');renderAgent();\n document.querySelectorAll('.planet').forEach(function(p){p.classList.remove('sel')});\n var el=document.getElementById('p_'+id);if(el)el.classList.add('sel');\n}\nfunction renderAgent(){\n var a=(SEL==='core')?{name:'SHUNYA CORE',role:'Main brain \u2014 orchestrates every agent, 24/7 on Cloudflare',status:'active',metric:'always on'}:(AG.find(function(x){return x.id===SEL})||{});\n var d=DATA,paused=d.control&&d.control.paused;\n var stats='';\n if(SEL==='core'||SEL==='sender'){\n  stats='<div class=\"chips\">'\n   +'<span class=\"chip\">Sent <b>'+(d.sent||0)+'</b></span>'\n   +'<span class=\"chip\">Queued <b>'+(d.pending||0)+'</b></span>'\n   +'<span class=\"chip\">Leads <b>'+(d.stats?d.stats.total_leads:0)+'</b></span>'\n   +'<span class=\"chip\">Hot <b>'+(d.stats?d.stats.hot_leads:0)+'</b></span></div>';\n }\n var btn='';\n if(SEL==='sender'||SEL==='core'){\n  btn='<div class=\"act\"><button class=\"'+(paused?'go':'stop')+'\" onclick=\"cmd(\\''+(paused?'resume':'pause')+'\\')\">'+(paused?'\u25b6 RESUME SENDING':'\u23f8 PAUSE SENDING')+'</button>'\n    +'<button class=\"ghost\" onclick=\"tab(\\'feed\\')\">VIEW OUTBOX</button></div>';\n }\n document.getElementById('v_agent').innerHTML=\n  '<div class=\"ptitle\" style=\"color:'+(COLORS[SEL]||'#7cc4ff')+'\">'+(a.name||'?')+'</div>'\n  +'<div class=\"prole\">'+(a.role||'')+'</div>'\n  +'<div class=\"chips\"><span class=\"chip\">Status <b>'+(a.status==='paused'?'PAUSED':(a.status||'active'))+'</b></span>'\n  +'<span class=\"chip\">'+(a.metric||'')+'</span></div>'+stats+btn;\n}\nasync function cmd(action){\n try{await fetch('/dash/cmd',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:action})});}catch(e){}\n load();\n}\nfunction renderFeed(){\n var rows=(DATA.recent||[]).map(function(r){\n  var st=r.sent?'<span class=\"st-sent\">SENT</span>':r.dead?'<span class=\"st-dead\">DEAD</span>':'<span class=\"st-queued\">QUEUED</span>';\n  return '<tr><td>'+r.to+'</td><td>'+r.name+'</td><td>'+st+'</td><td>'+r.at+'</td></tr>';\n }).join('');\n document.getElementById('ob').innerHTML='<tr><th>To</th><th>Business</th><th>Status</th><th>When</th></tr>'+rows;\n}\nasync function load(){\n try{\n  var d=await(await fetch('/dash/api',{cache:'no-store'})).json();DATA=d;\n  if(!AG.length&&d.agents){AG=d.agents;build();loop();}\n  else if(d.agents)AG.forEach(function(a,i){var n=d.agents[i];if(n){a.status=n.status;a.metric=n.metric;}});\n  document.getElementById('clock').textContent=new Date().toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'});\n  if(!panel.classList.contains('hidden')){renderAgent();renderFeed();document.getElementById('mem').textContent=d.memory||'(empty \u2014 Sunny writes notes here)';}\n }catch(e){document.querySelector('.live').style.color='#f85149';}\n}\nload();setInterval(load,20000);\n</script>\n</body>\n</html>\n";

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
