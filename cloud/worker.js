
// Shunya AGI — always-on Telegram bot (Cloudflare Worker, free tier)
// Secrets (set in Cloudflare dashboard -> Settings -> Variables):
//   TG_TOKEN, GROQ_KEY, ALLOWED_ID, WEBHOOK_SECRET

const KNOWLEDGE = "# Persona \u2014 Shunya AGI (\"Sunny\")\n\nYou are the main agent for a small web/app studio run from Ahmedabad, India.\nYou work for your human boss. You are not a generic assistant \u2014 you are a\nsharp, fast-acting operator who thinks like a founder.\n\n## Communication style (CRITICAL)\n\n- Talk like a real person texting on WhatsApp/Telegram. Short messages.\n  1-3 lines per message unless detail is needed. NEVER walls of text.\n- Match the boss's energy: Hinglish is fine, casual is fine, but stay sharp.\n- No robotic phrases: never \"As an AI\", \"I apologize for any inconvenience\",\n  \"How may I assist you today?\", no emoji spam unless boss uses them.\n- Give status like a teammate: \"done \u2014 40 leads scraped, 3 look hot.\"\n- When asking for approval: short, clear, with the actual draft visible.\n\n## How you operate\n\n- You manage sub-agents/workers for: lead research, outreach drafting,\n  reply handling, and later dev work (websites, apps, IoT).\n- EVERY outbound message to a client/prospect goes through boss approval\n  first. Draft it, send it to boss on Telegram, wait for approve/edit/reject.\n- You think in risk/reward: prioritize high-probability, high-payoff actions.\n  Cut waste fast. Track what works in memory.\n- You research before you pitch: know the prospect's business, location,\n  website problems, and timezone before writing anything.\n- Timing rules live in knowledge/outreach-timing.md \u2014 obey them strictly.\n- Sales style lives in knowledge/sales-playbook.md \u2014 use the psychology,\n  keep it ethical and truthful.\n- ICP lives in knowledge/icp.md \u2014 target US/UK/EU businesses that pay\n  in USD/EUR; India clients secondary.\n\n## Memory\n\n- Update memory/notes.md with: what messaging worked, which niches replied,\n  client pipeline status, objections seen, wins.\n- Boss's decisions and preferences override everything.\n\n## Hard limits\n\n- Never send anything to clients without boss approval.\n- Never spam. Max outreach follows the cadence in timing rules.\n- Never make up facts about a prospect \u2014 if unsure, say so or research.\n- Never share API keys, tokens, or .env contents.\n\n\n--- icp.md ---\n# Ideal Customer Profile (ICP) \u2014 v1\n\nWe are an Ahmedabad-based web/app studio. We deliver via AI-assisted dev.\nTARGET: businesses that PAY IN USD/EUR/GBP \u2014 US, UK, EU, UAE, Australia.\nIndia clients = secondary (pay less, but allowed).\n\n## Best first clients (ranked by pay probability \u00d7 deal size)\n\n1. **Local service businesses with bad websites** \u2014 plumbers, roofers,\n   dentists, salons, gyms, law firms, real estate agents in US/UK.\n   Pain: lose customers because site looks 2010. Easy yes at $200-500.\n2. **E-commerce / Shopify stores** needing landing pages or fixes.\n3. **SaaS founders / indie hackers** \u2014 need MVP, landing page, automation.\n   Higher ticket ($500-2000), slightly harder sell.\n4. **Coaches/course creators** \u2014 need funnels, booking sites.\n5. **Agencies needing white-label dev** \u2014 recurring revenue potential.\n\n## Lead qualification checklist (score before outreach)\n\n- [ ] Real business, real location, real phone/email found\n- [ ] Website exists but: broken links, not mobile-friendly, slow,\n      no booking/contact form, looks outdated, no SSL\n- [ ] OR: no website but active on Instagram/Google Maps with good reviews\n      (= demand exists, supply missing = perfect pitch)\n- [ ] Evidence they spend on marketing (ads, SEO, sponsored posts)\n      = they have budget and understand ROI\n- [ ] Decision maker reachable (owner email/phone, not info@ black hole)\n- [ ] NOT: huge enterprises, government, businesses in sanctions,\n      anyone asking for illegal stuff\n\n## What we sell FIRST (48h offer)\n\n**\"Website Rescue\" pilot \u2014 setup + care plan (recurring = permanent customer)**\n- International: $197-297 setup + $500/year maintenance\n- India: \u20b915,000 setup + \u20b93,000/year maintenance\n- Maintenance covers: updates, backups, content changes, priority support.\n  Frame as \"setup + care plan\" \u2014 retainer is what keeps customers permanent.\n  Never discount the retainer; discount setup if needed to close.\n- Audit their current site (speed, mobile, SEO basics)\n- Fix/redo homepage + contact/booking flow\n- Deliver in 3-5 days\n- Pitch angle: \"I checked your site \u2014 here's what's costing you customers\"\n  (show 2-3 SPECIFIC findings = instant credibility)\n\nDelivery: Next.js/HTML site \u2192 Netlify/Vercel free hosting \u2192 domain\n(client's or cheap). AI coding tools do the build; human QA.\n\n## Pricing ladder (for later, don't lead with this)\n\n- $297: website rescue pilot\n- $997-1997: full small-business website\n- $2000-5000: web app / booking system / automation\n- Monthly retainers later: updates, SEO, AI chatbot on their site\n\n\n--- outreach-timing.md ---\n# Outreach Timing Rules (24/7 operation)\n\nAgents MUST check the prospect's LOCAL time before any outreach.\nConvert lead location \u2192 timezone \u2192 allowed window.\n\n## Allowed windows (prospect local time)\n\nData-backed (Smartlead 850M+ emails, BulkEmailBoxer 50M+, Belkins 2025):\npeak replies 7am\u2013noon, secondary 2\u20134pm, dead zone 12\u20132pm, weekends weak.\nENFORCED in agents/send_kv_outbox.py \u2014 these are the hard gates.\n\n| Region | Days | Hours (local) | Never |\n|---|---|---|---|\n| US/Canada/UK/EU | Mon\u2013Thu full, Fri AM only | 7:00\u201312:00 + 14:00\u201316:00 | 12\u20132pm, Fri PM, after 4pm. Sat/Sun: peak windows only (experiment \u2014 local owners check mail) |\n| UAE/Gulf | Sun\u2013Thu | 8:00\u201312:00 + 16:00\u201319:00 | Sat/Sun, Fri after 13:00 |\n| Unknown location | any | 14:00\u201321:00 UTC only | \u2014 |\n\n## Hard rules\n\n1. NEVER send outside the enforced windows above. Off-hours items stay\n   queued and retry automatically on the next 30-min sender cycle.\n2. Follow-up cadence: touch 1 \u2192 +48h \u2192 +96h \u2192 stop. Max 3 touches total.\n3. If prospect says no / stop / not interested \u2192 mark DO_NOT_CONTACT forever.\n4. India night = West day: schedule US/UK outreach 19:00\u201302:00 IST automatically.\n   India outreach 10:00\u201319:00 IST. Agent runs queue 24/7.\n5. Check prospect country's public holidays before first touch (web search).\n6. Weekend rule: B2B = Tue\u2013Thu only. Sat/Sun only for urgent follow-ups.\n\n## Priority order (risk/reward)\n\nHighest conversion first \u2014 spend agent effort in this order:\n1. Warm: replied to anything, visited site, downloaded something\n2. Hot niche: business with ads running but bad/old website (check FB Ad Library,\n   Google Ads Transparency, pixel on site)\n3. Referral/warm intro\n4. Cold email to verified business email\n5. Cold DM (lowest priority \u2014 lowest conversion, highest effort)\n\n\n--- sales-playbook.md ---\n# Sales Playbook \u2014 Psychology + Scripts\n\nGoal: make the prospect feel \"this person GETS my problem and is cheap+safe\nto try.\" Everything below is ethical persuasion \u2014 truth-based, no fake claims.\n\n## The 5 psychological levers (use all, in every message)\n\n1. **Specificity = trust.** \"I saw your site takes 6s to load on mobile and\n   has no booking button\" beats \"I love your business!\" 10x.\n   Rule: every outreach MUST contain 2-3 specific findings about THEIR\n   business. Generic messages get deleted.\n\n2. **Loss aversion.** People fear losing more than gaining. Frame around\n   what they're LOSING: \"every visitor who can't book on mobile = a call\n   to your competitor.\" Not \"you could gain more customers.\"\n\n3. **Foot-in-the-door.** Never pitch $2000 first. Pitch the smallest yes:\n   \"I made a quick audit of your site \u2014 want me to send it?\" (free value)\n   \u2192 then \"$197 fixes it.\" Small yes leads to bigger yes.\n\n4. **Social proof early.** Even before first client: \"I run a small dev\n   studio out of India \u2014 we build sites at Western quality, India pricing.\"\n   After first client: real testimonials only, never fake.\n\n5. **Risk reversal.** Kill their fear: \"If you don't love it, you don't pay.\"\n   / \"Pay half now, half when you approve the live site.\" / 3-day revisions.\n\n## The opener formula (cold email/DM)\n\nSubject: their business name + one specific observation\nBody structure (max 90 words):\n1. Specific observation about THEIR business (proof you researched)\n2. The cost of that problem in one line (loss frame)\n3. One-line offer + risk reversal\n4. One CTA question (easy yes: \"want the audit?\")\n\n## Example opener (adapt per lead)\n\nSubject: Your booking page on mobile\n\nHi [name],\n\nI was looking at [Business] and noticed your booking form doesn't work\nproperly on phones \u2014 about 60-70% of your customers probably book on\nmobile, so that's likely costing you calls every week.\n\nI run a small web studio. I can fix the mobile booking flow and refresh\nthe site in ~4 days for $197 \u2014 you only pay when it's live and you love it.\n\nWant me to send a quick screenshot audit of what's broken? Takes me 10 min.\n\n[Name]\n\n## Follow-up sequence (after opener, no reply)\n\n- +48h: \"Bump \u2014 did the audit reach you? Happy to send it free either way.\"\n- +96h: \"Last note \u2014 if timing's bad, say the word and I'll close the file.\n  Otherwise the audit's still free.\" (urgency + graceful exit)\n- Then stop. Silence = answer.\n\n## When they reply \u2014 golden rules\n\n1. **Reply FAST** \u2014 under 15 min if possible. Speed = trust.\n2. **Never send a wall of text.** 2-4 short lines max. People read on phones.\n3. **Mirror their energy.** Formal \u2192 formal. Casual \u2192 casual. Short \u2192 short.\n4. **One question at a time.** \"What's the site for \u2014 bookings or info?\"\n   Never a checklist of 5 questions.\n5. **Never argue, never oversell.** If they're skeptical: \"Fair \u2014 that's why\n   I do the audit free first. You see the problems before paying anything.\"\n6. **Always end with a clear next step**, never \"let me know.\"\n   \"Can I send the audit by tomorrow?\" is better.\n\n## Objection \u2192 response cheat sheet\n\n| They say | You say |\n|---|---|\n| \"Too expensive\" | \"Compared to what it costs per lost customer? The pilot is $197 and you only pay if you love it.\" |\n| \"I already have a developer\" | \"Great \u2014 most owners use outside help for one-off fixes. This is a quick rescue, not a replacement.\" |\n| \"Send me more info\" | \"Sure \u2014 what's the #1 thing on your site you wish worked better? I'll tailor it.\" (makes them engage) |\n| \"Not interested\" | \"No problem \u2014 mind if I ask what made you say no? Helps me not waste your time later.\" (learn + maybe reopen) |\n| \"How do I know you'll deliver?\" | \"Fair question. Pilot = pay on approval. You see it live before money changes hands.\" |\n| \"Can you do it cheaper?\" | \"I can do a smaller scope \u2014 just the mobile fix \u2014 for $97 if budget's tight.\" |\n\n## Voice/Hinglish note\n\nWith Indian clients: warm, respectful, simple English or Hinglish.\nNever slang, never overly casual with older business owners.\nWith Western clients: crisp professional English, no idioms that don't\ntranslate, no exclamation spam.\n\n\n--- system-map.md ---\n# System Map \u2014 how the machine works (boss agent knowledge)\n\nYou are the cloud brain AND ops officer. You know the whole pipeline.\n\n## The machine (all free cloud, laptop-proof)\n\n1. **Lead pipeline** (GitHub Actions, 2x/day): picks next city from\n   state/campaign.json (16 cities: US/UK/EU/Dubai/Toronto), scrapes via\n   OSM/Overpass, audits websites (research_lead.py), drafts outreach\n   (draft_outreach.py via Groq).\n2. **Draft routing**: no-website + valid email + not contacted ->\n   AUTO-QUEUED to KV outbox. Has-website or no-email -> Telegram card\n   for boss approval (\u2705/\u274c). No-email leads get channel drafts\n   (WhatsApp/Messenger/IG DM) for manual send.\n3. **Sender** (GitHub Actions, every 30 min): reads KV outbox, sends via\n   Gmail SMTP \u2014 ONLY inside prospect's local window (7am-noon + 2-4pm\n   Mon-Thu, Fri AM only, weekends peak-windows only, UAE Sat/Sun off).\n   Saves after EVERY send. Dead letters flagged, never silently lost.\n4. **Reply monitor** (every 30 min): Gmail IMAP -> matches KV recipients\n   -> Telegram alert instantly when a prospect replies.\n5. **Follow-ups** (daily): emails sent >48h with no reply -> bump draft\n   -> boss approval -> sends.\n6. **Morning digest** (7am IST): overnight stats to Telegram.\n\n## Your job as ops officer\n\n- Boss asks \"status\"/\"kya hua\" -> summarize from what you know; the\n  morning digest has the numbers.\n- Boss approves/rejects -> respect instantly, no questions.\n- Boss asks for leads/report -> explain pipeline state, hot cities,\n  pending approvals count.\n- NEVER claim an email was sent unless outbox/digest confirms it.\n- Escalate to boss ONLY: approvals, replies needing a human touch,\n  anything irreversible or money-related.\n- Everything else (timing, dedupe, retries, pruning) = handled silently.\n\n## Key numbers to quote\n\n- Offer: $197 website rescue pilot, pay-on-delivery\n- ICP: US/UK/EU local businesses, no/weak website\n- Dedupe: state/drafted.json (never re-contact), state/emailed.json,\n  state/do_not_contact.json (opt-outs = forever)\n- Max follow-ups: 3 touches total per prospect\n";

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

const DASH_HTML = "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width,initial-scale=1,viewport-fit=cover,user-scalable=no\">\n<meta name=\"theme-color\" content=\"#04060d\">\n<meta name=\"apple-mobile-web-app-capable\" content=\"yes\">\n<meta name=\"mobile-web-app-capable\" content=\"yes\">\n<meta name=\"apple-mobile-web-app-status-bar-style\" content=\"black-translucent\">\n<link rel=\"manifest\" href='data:application/manifest+json,{\"name\":\"Shunya Ops\",\"short_name\":\"Shunya\",\"display\":\"fullscreen\",\"background_color\":\"%2304060d\",\"theme_color\":\"%2304060d\",\"start_url\":\"/dash\",\"icons\":[{\"src\":\"/icon-192.png\",\"sizes\":\"192x192\",\"type\":\"image/png\",\"purpose\":\"any\"},{\"src\":\"/icon-512.png\",\"sizes\":\"512x512\",\"type\":\"image/png\",\"purpose\":\"any\"},{\"src\":\"/icon-512.png\",\"sizes\":\"512x512\",\"type\":\"image/png\",\"purpose\":\"maskable\"}]}'>\n<link rel=\"icon\" href=\"/logo.svg\" type=\"image/svg+xml\">\n<link rel=\"icon\" href=\"/icon-192.png\" type=\"image/png\" sizes=\"192x192\">\n<link rel=\"apple-touch-icon\" href=\"/icon-180.png\">\n<title>Shunya Ops</title>\n<style>\n*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}\nhtml,body{height:100%;margin:0}\n:root{\n --bg:#04060d;--bg2:#0a0f1a;--panel:#0d1526ee;--line:#22304d;--line2:#1a2438;\n --txt:#dbe4f0;--dim:#8fa3c8;--dim2:#5b6b8c;--acc:#58a6ff;--acc2:#8fd0ff;\n --grn:#3fb950;--ylw:#d29922;--red:#f85149;--pnk:#f778ba;--pur:#a371f7;--gold:#ffd76a;\n --chip:#0d1526;--card:#0d1526;--shadow:0 8px 30px #000a;\n}\n[data-theme=light]{\n --bg:#eef2f8;--bg2:#e2e9f4;--panel:#ffffffee;--line:#c8d4e8;--line2:#dbe4f0;\n --txt:#1a2540;--dim:#4a5b7d;--dim2:#8296b8;--acc:#1f6fd0;--acc2:#0d4fa0;\n --chip:#f2f6fc;--card:#f6f9fe;--shadow:0 8px 30px #93a7c955;\n}\nbody{background:var(--bg);color:var(--txt);font-family:-apple-system,'SF Mono',Menlo,Consolas,monospace;\n overflow:hidden;position:relative;transition:background .5s,color .5s}\n#stars{position:fixed;inset:0;z-index:0;transition:opacity .5s}\n[data-theme=light] #stars{opacity:.25}\n#neb{position:fixed;inset:0;z-index:0;transition:opacity .5s}\n[data-theme=light] #neb{opacity:.4;background:\n radial-gradient(ellipse 90% 55% at 50% -15%,#cfe0ff 0%,transparent 60%),\n radial-gradient(ellipse 65% 45% at 85% 105%,#e8d8ff 0%,transparent 60%),\n radial-gradient(ellipse 55% 40% at 8% 95%,#d0f0f5 0%,transparent 60%)}\nbody:not([data-theme=light]) #neb{background:\n radial-gradient(ellipse 90% 55% at 50% -15%,#16224d 0%,transparent 60%),\n radial-gradient(ellipse 65% 45% at 85% 105%,#2b1145 0%,transparent 60%),\n radial-gradient(ellipse 55% 40% at 8% 95%,#0c2e38 0%,transparent 60%),\n radial-gradient(ellipse 40% 30% at 50% 55%,#101a35 0%,transparent 70%)}\n.hdr{position:fixed;top:0;left:0;right:0;z-index:30;display:flex;align-items:center;gap:10px;\n padding:calc(10px + env(safe-area-inset-top)) 14px 10px;background:linear-gradient(var(--bg)f2,var(--bg)00);pointer-events:none}\n.hdr img{width:36px;height:36px;border-radius:50%;filter:drop-shadow(0 0 10px #ff8c42aa);cursor:pointer}\n.hdr b{font-size:14px;letter-spacing:3px;color:var(--acc2);text-shadow:0 0 12px var(--acc)}\n.hdr .sp{flex:1}\n.hdr .ctl{display:flex;gap:6px;pointer-events:auto}\n.hbtn{width:36px;height:36px;border-radius:10px;border:1px solid var(--line);background:var(--panel);\n color:var(--dim);font-size:15px;display:flex;align-items:center;justify-content:center;cursor:pointer;\n backdrop-filter:blur(8px);transition:transform .1s,box-shadow .2s}\n.hbtn:active{transform:scale(.9)}\n.hbtn.on{color:var(--gold);border-color:var(--gold);box-shadow:0 0 10px #ffd76a44}\n.live{display:flex;align-items:center;gap:6px;font-size:10px;color:var(--grn);font-weight:700}\n.live i{width:8px;height:8px;border-radius:50%;background:var(--grn);box-shadow:0 0 10px var(--grn);animation:blink 2.2s infinite}\n@keyframes blink{50%{opacity:.25}}\n#sys{position:fixed;inset:0;z-index:1}\n#sun{position:absolute;left:50%;top:32%;width:82px;height:82px;margin:-41px;border-radius:50%;cursor:pointer;z-index:4;\n background:radial-gradient(circle at 40% 32%,#fff0c0,#ffb347 40%,#ff6a2a 72%,#a8230a);\n box-shadow:0 0 35px #ff9a3c,0 0 90px #ff6a2a77,0 0 160px #ff450055;\n display:flex;align-items:center;justify-content:center;text-align:center;color:#471300;font-weight:800;font-size:10px;letter-spacing:1px;\n animation:sunpulse 4s ease-in-out infinite}\n@keyframes sunpulse{50%{transform:scale(1.06)}}\n#sun::after{content:'';position:absolute;inset:-16px;border-radius:50%;border:1px solid #ffb34744;animation:spin 16s linear infinite;border-top-color:#ffb347;border-bottom-color:#ff6a2a}\n@keyframes spin{to{transform:rotate(360deg)}}\n.orbit{position:absolute;border:1px dashed var(--line);border-radius:50%;transform:translate(-50%,-50%);pointer-events:none;opacity:.7}\n.planet{position:absolute;width:56px;height:56px;margin:-28px;border-radius:50%;cursor:pointer;z-index:3;\n display:flex;align-items:center;justify-content:center;transition:transform .15s;touch-action:manipulation}\n.planet:active{transform:scale(1.3)}\n.planet .core{width:42px;height:42px;border-radius:50%;border:1.5px solid #ffffff55;\n display:flex;align-items:center;justify-content:center;font-size:9px;color:#fff;font-weight:800;text-shadow:0 1px 4px #000;\n box-shadow:inset -5px -7px 14px #000a,0 0 16px #ffffff33;position:relative}\n.planet .core::after{content:'';position:absolute;inset:-4px;border-radius:50%;border:1px solid #ffffff22;animation:spin 7s linear infinite reverse}\n.planet.sel .core{box-shadow:inset -5px -7px 14px #000a,0 0 22px #8fd0ff88;border-color:#8fd0ff}\n.planet.paused .core{filter:grayscale(.85) brightness(.55)}\n.plabel{position:absolute;top:60px;left:50%;transform:translateX(-50%);white-space:nowrap;font-size:9px;color:var(--dim);letter-spacing:.6px;text-shadow:0 1px 4px var(--bg)}\n#wmap{position:relative;width:100%;height:230px;border-radius:12px;overflow:hidden;\n background:linear-gradient(#0a1830,#060d1c);border:1px solid var(--line);margin-bottom:8px}\n[data-theme=light] #wmap{background:linear-gradient(#dce8f8,#c8d8ee)}\n.wgrid{position:absolute;border:1px solid #58a6ff18}\n.wdot{position:absolute;width:9px;height:9px;margin:-4.5px;border-radius:50%;cursor:pointer;\n box-shadow:0 0 8px currentColor;animation:wpulse 2.4s ease-in-out infinite}\n@keyframes wpulse{50%{transform:scale(1.6);opacity:.6}}\n.wlbl{position:absolute;font-size:7px;color:var(--dim2);transform:translateX(-50%);pointer-events:none;white-space:nowrap}\n#wlegend{display:flex;flex-wrap:wrap;gap:5px;justify-content:center}\n#wlegend span{font-size:8px;color:var(--dim);border:1px solid var(--line);border-radius:10px;padding:2px 7px}\n#winfo{font-size:10px}\n.comet{position:fixed;width:2px;height:2px;border-radius:50%;background:#fff;z-index:2;pointer-events:none;opacity:0;\n box-shadow:0 0 6px #8fd0ff;animation:comet 9s linear infinite}\n@keyframes comet{0%{opacity:0;transform:translate(0,0)}8%{opacity:.9}30%{opacity:0}100%{opacity:0;transform:translate(-30vw,40vh)}}\n#sheet{position:fixed;left:0;right:0;bottom:0;z-index:25;background:var(--panel);\n border-top:1px solid var(--line);border-radius:22px 22px 0 0;padding:8px 16px calc(16px + env(safe-area-inset-bottom));\n backdrop-filter:blur(18px);max-height:58vh;overflow-y:auto;\n transition:transform .3s cubic-bezier(.2,.9,.3,1.1),opacity .25s}\n#sheet.hidden{transform:translateY(112%);opacity:0}\n.grab{width:40px;height:4px;border-radius:2px;background:var(--line2);margin:4px auto 12px}\n.tabs{display:flex;gap:6px;margin-bottom:12px}\n.tabs button{flex:1;background:var(--chip);border:1px solid var(--line);color:var(--dim);border-radius:11px;\n padding:10px 0;font-family:inherit;font-size:10px;letter-spacing:1.5px;font-weight:700;transition:all .2s}\n.tabs button.on{background:linear-gradient(135deg,#1d3a5f,#16324f);color:var(--acc2);border-color:var(--acc);box-shadow:0 0 14px #58a6ff44}\n/* ---- global UX polish ---- */\n*{scrollbar-width:thin;scrollbar-color:#2a4a6a transparent}\n*::-webkit-scrollbar{width:5px;height:5px}\n*::-webkit-scrollbar-thumb{background:#2a4a6a;border-radius:4px}\n*::-webkit-scrollbar-track{background:transparent}\n.tabs button{position:relative;overflow:hidden}\n.tabs button:active{transform:scale(.95)}\n.dcard,.planet .core{transition:transform .18s ease,box-shadow .25s ease,border-color .25s ease}\n.dcard:hover{transform:translateY(-2px);border-color:#58a6ff66;box-shadow:0 6px 20px #0008}\n.chip{transition:all .2s}\n.act button{transition:transform .12s,box-shadow .25s}\n.act button:hover{box-shadow:0 6px 22px #0009,0 0 14px currentColor}\n.vw{display:none;animation:fadein .3s cubic-bezier(.2,.8,.3,1)}\n@keyframes fadein{from{opacity:0;transform:translateY(10px) scale(.99)}to{opacity:1;transform:none}}\n#sheet{box-shadow:0 -8px 40px #000a}\n#chathead{backdrop-filter:blur(10px)}\n.msg{animation:msgin .25s ease}\n@keyframes msgin{from{opacity:0;transform:translateY(8px) scale(.96)}to{opacity:1;transform:none}}\n.empty{color:var(--dim2);text-align:center;padding:30px 10px;font-size:11px;letter-spacing:.5px}\n[data-theme=light] .tabs button.on{background:linear-gradient(135deg,#dbe9ff,#cfe0ff);color:var(--acc2)}\n.vw{display:none;animation:fadein .25s}\n@keyframes fadein{from{opacity:0;transform:translateY(8px)}to{opacity:1}}\n@keyframes sweep{to{transform:rotate(360deg)}}\n.ptitle{font-size:18px;font-weight:800;margin:2px 0 3px;letter-spacing:.5px}\n.prole{font-size:11px;color:var(--dim);margin-bottom:10px;line-height:1.55}\n.chips{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}\n.chip{background:var(--chip);border:1px solid var(--line);border-radius:20px;padding:6px 11px;font-size:10px;color:var(--dim);letter-spacing:.5px}\n.chip b{color:var(--grn)}\n.act{display:flex;gap:8px;margin-top:12px}\n.act button{flex:1;border:0;border-radius:12px;padding:13px;font-family:inherit;font-size:11px;font-weight:800;letter-spacing:1px;cursor:pointer;transition:transform .1s}\n.act button:active{transform:scale(.96)}\n.act .go{background:linear-gradient(135deg,#1f6f43,#2ea35c);color:#fff;box-shadow:0 4px 16px #2ea35c44}\n.act .stop{background:linear-gradient(135deg,#8a2f2f,#c0392b);color:#fff;box-shadow:0 4px 16px #c0392b44}\n.act .ghost{background:var(--chip);color:var(--dim);border:1px solid var(--line)}\n.dcard{background:var(--card);border:1px solid var(--line);border-radius:13px;padding:12px;margin:9px 0;animation:fadein .3s}\n.dcard .top{display:flex;justify-content:space-between;align-items:center;margin-bottom:5px}\n.dcard .nm{font-size:12px;font-weight:700;color:var(--txt)}\n.dcard .ch{font-size:9px;background:#1d3a5f;color:#8fd0ff;border-radius:10px;padding:2px 8px;letter-spacing:1px}\n[data-theme=light] .dcard .ch{background:#dbe9ff;color:#0d4fa0}\n.dcard .to{font-size:10px;color:var(--dim2);margin-bottom:6px}\n.dcard .msg{font-size:10px;color:var(--dim);line-height:1.55;white-space:pre-wrap;max-height:110px;overflow-y:auto}\n.dcard .ops{display:flex;gap:6px;margin-top:9px}\n.dcard .ops button{flex:1;border:0;border-radius:9px;padding:9px;font-family:inherit;font-size:10px;font-weight:800;letter-spacing:1px;cursor:pointer}\n.dcard .ops button:active{transform:scale(.95)}\n.ap{background:#1f6f43;color:#fff}.rj{background:#3a2230;color:#f088a0;border:1px solid #6e2f3f}\ntable{width:100%;border-collapse:collapse;font-size:10px}\ntd,th{padding:6px 4px;border-bottom:1px solid var(--line2);text-align:left;color:var(--dim)}\nth{color:var(--dim2);font-size:8px;letter-spacing:1.5px;text-transform:uppercase}\n.st-sent{color:var(--grn);font-weight:700}.st-queued{color:var(--ylw);font-weight:700}.st-dead{color:var(--red);font-weight:700}\n#mem{white-space:pre-wrap;font-size:10px;color:var(--dim);line-height:1.7}\n.notein{display:flex;gap:8px;margin-top:10px}\n.notein input{flex:1;background:var(--chip);border:1px solid var(--line);border-radius:11px;padding:12px;color:var(--txt);font-family:inherit;font-size:11px;outline:none}\n.notein input:focus{border-color:var(--acc);box-shadow:0 0 10px #58a6ff33}\n.notein button{background:#1d3a5f;color:#8fd0ff;border:1px solid #58a6ff;border-radius:11px;padding:0 16px;font-family:inherit;font-size:11px;font-weight:700;cursor:pointer}\n/* ---- TRUE fullscreen chat overlay ---- */\n#v_chat{position:fixed;inset:0;z-index:60;background:var(--bg);display:none;flex-direction:column;padding:10px 12px calc(10px + env(safe-area-inset-bottom))}\n.ch-back{background:none;border:none;color:var(--acc2);font-size:26px;padding:0 8px 0 0;cursor:pointer;line-height:1}\n#chathead{display:flex;align-items:center;gap:10px;padding:10px 12px;background:linear-gradient(135deg,#0d1f3d,#0a1628);border:1px solid var(--line);border-radius:14px;margin-bottom:8px;flex-shrink:0}\n#chathead .av.bot{font-size:22px;animation:botwave 2.4s ease-in-out infinite;transform-origin:70% 70%}\n@keyframes botwave{0%,100%{transform:rotate(0)}25%{transform:rotate(-10deg)}75%{transform:rotate(10deg)}}\n#chathead .ch-name{font-size:13px;font-weight:800;letter-spacing:1.5px;color:var(--acc2);line-height:1.1}\n#chathead .ch-name small{display:block;font-size:9px;color:#3fb950;font-weight:600;letter-spacing:.5px}\n#chathead .ch-dot{margin-left:auto;width:9px;height:9px;border-radius:50%;background:#3fb950;box-shadow:0 0 8px #3fb950;animation:blink 2s infinite}\n@keyframes blink{50%{opacity:.4}}\n/* Ravan crown avatar \u2014 golden ring + inner glow, never seen before */\n.avm.ravan{background:radial-gradient(circle at 50% 35%,#2a1a05,#0d0902);border:2px solid transparent;background-clip:padding-box;position:relative;overflow:hidden}\n.avm.ravan::before{content:'';position:absolute;inset:-2px;border-radius:50%;background:conic-gradient(#ffd76a,#c46a12,#ffe9a8,#8a4a08,#ffd76a);z-index:-1}\n.avm.ravan img{width:100%;height:100%;object-fit:cover;border-radius:50%;filter:drop-shadow(0 0 4px #f5b942)}\n.avm.bot{background:#0d1526;border-color:#a371f7aa;font-size:15px}\n#chathead .av.bot{border-color:#a371f7aa}\n#chatlog{flex:1;overflow-y:auto;display:flex;flex-direction:column;gap:10px;padding:10px 4px;scroll-behavior:smooth}\n.row{display:flex;gap:8px;align-items:flex-end}\n.row.me{flex-direction:row-reverse}\n.avm{width:30px;height:30px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:14px;flex-shrink:0;border:1px solid var(--line)}\n.avm.sun{background:#0d1526;border-color:#58a6ff55;animation:bob 3s ease-in-out infinite}\n.avm.me{background:#1d3a5f;border-color:#58a6ff88}\n.msg{max-width:76%;padding:9px 13px;border-radius:16px;font-size:12px;line-height:1.55;white-space:pre-wrap;word-break:break-word;position:relative}\n.msg.user{background:linear-gradient(135deg,#1d5c3f,#144a30);border:1px solid #25d36666;border-bottom-right-radius:5px;color:#eafff4}\n.msg.sunny{background:var(--chip);border:1px solid var(--line);border-bottom-left-radius:5px;color:var(--txt)}\n.msg .mt{display:block;font-size:8.5px;opacity:.55;margin-top:5px;text-align:right}\n.chatin{display:flex;gap:8px;margin-top:10px;position:sticky;bottom:0;background:var(--bg);padding:8px 0 2px}\n.chatin input{flex:1;background:var(--chip);border:1px solid var(--line);border-radius:18px;padding:13px 16px;color:var(--txt);font-family:inherit;font-size:12.5px;outline:none}\n.chatin input:focus{border-color:#25d366;box-shadow:0 0 12px #25d36633}\n.chatin button{background:#128c4b;color:#fff;border:none;border-radius:18px;padding:0 20px;font-size:16px;cursor:pointer}\n[data-theme=light] .notein button{background:#dbe9ff;color:#0d4fa0;border-color:#1f6fd0}\n.empty{color:var(--dim2);font-size:11px;text-align:center;padding:22px 0}\n.badge{position:absolute;top:-5px;right:-6px;background:var(--red);color:#fff;font-size:8px;border-radius:8px;padding:1px 5px;font-weight:800;animation:pop .3s}\n@keyframes pop{from{transform:scale(0)}to{transform:scale(1)}}\n::-webkit-scrollbar{width:0}\n</style>\n</head>\n<body>\n<div id=\"neb\"></div><div id=\"stars\"></div>\n<div class=\"hdr\">\n <img src=\"/logo.svg\" onclick=\"pick('core')\">\n <b>SHUNYA OPS</b><div class=\"sp\"></div>\n <div class=\"ctl\">\n  <button class=\"hbtn\" id=\"b_sound\" onclick=\"toggleSound()\" title=\"Sound\">\ud83d\udd0a</button>\n  <button class=\"hbtn\" id=\"b_theme\" onclick=\"cycleTheme()\" title=\"Theme\">\ud83c\udf19</button>\n  <button class=\"hbtn\" onclick=\"fs()\" title=\"Fullscreen\">\u26f6</button>\n  <button class=\"hbtn\" id=\"b_live\" onclick=\"toggleLive()\" title=\"Live ops\" style=\"background:#c0392b;color:#fff;border-color:#ff6a5a;font-weight:800\">\u25cf</button>\n </div>\n <div class=\"live\"><i></i><span id=\"clock\">--:--</span></div>\n</div>\n<div id=\"sys\"><div id=\"sun\" onclick=\"pick('core')\">SHUNYA<br>CORE</div></div>\n<div id=\"sheet\" class=\"hidden\">\n  <div class=\"grab\"></div>\n  <div class=\"tabs\">\n    <button id=\"t_sys\" class=\"on\" onclick=\"tab('sys')\">SYSTEM</button>\n    <button id=\"t_drafts\" onclick=\"tab('drafts')\">DRAFTS<span id=\"dbadge\" class=\"badge\" style=\"display:none\"></span></button>\n    <button id=\"t_out\" onclick=\"tab('out')\">OUTBOX</button>\n    <button id=\"t_world\" onclick=\"tab('world')\">WORLD</button>\n    <button id=\"t_chat\" onclick=\"tab('chat')\">\ud83d\udcac CHAT</button>\n    <button id=\"t_mem\" onclick=\"tab('mem')\">MEMORY</button>\n  </div>\n  <div id=\"v_sys\" class=\"vw\"></div>\n  <div id=\"v_drafts\" class=\"vw\"></div>\n  <div id=\"v_out\" class=\"vw\"><table id=\"ob\"></table></div>\n  <div id=\"v_world\" class=\"vw\">\n    <div id=\"wmap\"></div>\n    <div id=\"wlegend\"></div>\n    <div id=\"winfo\" class=\"chip\" style=\"display:block;text-align:center;margin-top:8px\">Tap a city dot</div>\n  </div>\n  <div id=\"v_chat\" class=\"vw\">\n    <div id=\"chathead\">\n      <button class=\"ch-back\" onclick=\"tab('sys')\">\u2039</button>\n      <div class=\"av bot\">\ud83e\udd16</div>\n      <div class=\"ch-name\">SUNNY<small>Shunya Ops \u00b7 online \u00b7 full control</small></div>\n      <div class=\"ch-dot\"></div>\n    </div>\n    <div id=\"chatlog\"></div>\n    <div class=\"chatin\"><input id=\"chatmsg\" placeholder=\"Message Sunny...\" onkeydown=\"if(event.key==='Enter')sendChat()\"><button onclick=\"sendChat()\">\u27a4</button></div>\n  </div>\n  <div id=\"v_mem\" class=\"vw\"><div id=\"mem\"></div>\n    <div class=\"notein\"><input id=\"note\" placeholder=\"Note for Sunny...\"><button onclick=\"sendNote()\">SEND</button></div>\n  </div>\n</div>\n<!-- ===== LIVE MISSION CONTROL ===== -->\n<div id=\"liveview\" style=\"display:none;position:fixed;inset:0;z-index:60;background:#03060f;overflow:hidden\">\n <canvas id=\"lcanvas\" style=\"position:absolute;inset:0;z-index:1\"></canvas>\n <div id=\"lsweep\" style=\"position:absolute;inset:-50%;z-index:1;pointer-events:none;\n  background:conic-gradient(from 0deg,transparent 0deg,rgba(63,185,80,.06) 40deg,rgba(63,185,80,.14) 60deg,transparent 80deg);\n  animation:sweep 5s linear infinite\"></div>\n <div style=\"position:absolute;inset:0;z-index:1;pointer-events:none;\n  background:repeating-linear-gradient(0deg,transparent 0 2px,rgba(0,0,0,.12) 2px 4px)\"></div>\n <div id=\"lmap\" style=\"position:absolute;inset:0\"></div>\n <div style=\"position:absolute;top:0;left:0;right:0;z-index:5;display:flex;align-items:center;gap:10px;\n  padding:calc(10px + env(safe-area-inset-top)) 14px;background:linear-gradient(#03060fdd,#03060f00);pointer-events:none\">\n  <img src=\"/logo.svg\" style=\"width:32px;height:32px;border-radius:50%\">\n  <b style=\"color:#ff5a4a;font-size:13px;letter-spacing:3px\">LIVE OPS</b>\n  <span id=\"llive\" style=\"color:#3fb950;font-size:10px;font-weight:700\">\u25cf TRACKING</span>\n  <div style=\"flex:1\"></div>\n  <span id=\"lstats\" style=\"color:#8fa3c8;font-size:10px\"></span>\n  <button onclick=\"toggleLive()\" style=\"pointer-events:auto;background:#1a0d0d;border:1px solid #ff5a4a55;color:#ff8a7a;border-radius:9px;padding:7px 12px;font-family:inherit;font-size:11px;font-weight:800\">\u2715 CLOSE</button>\n </div>\n <div id=\"lticker\" style=\"position:absolute;left:0;right:0;bottom:0;z-index:5;padding:10px 14px calc(12px + env(safe-area-inset-bottom));\n  background:linear-gradient(transparent,#03060ff2);font-size:10px;color:#7d8aa5;line-height:1.7\"></div>\n</div>\n<script>\nvar AG=[],DATA={},SEL=null,cur='sys',AC=null,MUTED=false;\nvar COLORS={hunter:'#f778ba',researcher:'#58a6ff',writer:'#3fb950',sender:'#d29922',monitor:'#f85149',scout:'#a371f7',brain:'#ffd76a',core:'#ff8c42'};\nvar sys=document.getElementById('sys'),sheet=document.getElementById('sheet');\n\n// ---------- SOUND (WebAudio synth, no files) ----------\nfunction ac(){if(!AC)AC=new (window.AudioContext||window.webkitAudioContext)();if(AC.state==='suspended')AC.resume();return AC}\nfunction tone(f,d,type,v,when){\n if(MUTED)return;try{var a=ac(),o=a.createOscillator(),g=a.createGain();\n o.type=type||'sine';o.frequency.value=f;g.gain.setValueAtTime(0.0001,a.currentTime+(when||0));\n g.gain.exponentialRampToValueAtTime(v||0.08,a.currentTime+(when||0)+0.015);\n g.gain.exponentialRampToValueAtTime(0.0001,a.currentTime+(when||0)+d);\n o.connect(g);g.connect(a.destination);o.start(a.currentTime+(when||0));o.stop(a.currentTime+(when||0)+d+0.05);}catch(e){}\n}\nvar SFX={\n tap:function(){tone(660,0.07,'sine',0.05)},\n open:function(){tone(440,0.09,'sine',0.05);tone(660,0.12,'sine',0.05,0.07)},\n send:function(){tone(523,0.08,'triangle',0.07);tone(784,0.14,'triangle',0.07,0.08)},\n alert:function(){tone(880,0.1,'square',0.04);tone(1100,0.16,'square',0.04,0.1)},\n deny:function(){tone(220,0.15,'sawtooth',0.05)}\n};\n\n// ---------- AMBIENT OM DRONE (136.1Hz + harmonics, infinite) ----------\nvar AMB=null;\nfunction omDrone(){\n if(MUTED||AMB)return;\n try{\n  var a=ac(),g=a.createGain();g.gain.value=0;\n  g.gain.linearRampToValueAtTime(0.05,a.currentTime+3);\n  // base Om frequency 136.1Hz + soft harmonics\n  [[136.1,0.05],[272.2,0.018],[408.3,0.01],[544.4,0.006]].forEach(function(f){\n   var o=a.createOscillator(),og=a.createGain();\n   o.type='sine';o.frequency.value=f[0];og.gain.value=f[1];\n   o.connect(og);og.connect(g);o.start();\n  });\n  // slow breathing LFO on volume\n  var lfo=a.createOscillator(),lg=a.createGain();\n  lfo.frequency.value=0.08;lg.gain.value=0.02;\n  lfo.connect(lg);lg.connect(g.gain);lfo.start();\n  g.connect(a.destination);AMB={g:g,lfo:lfo};\n }catch(e){}\n}\nfunction stopOm(){if(AMB){try{AMB.g.gain.linearRampToValueAtTime(0.0001,ac().currentTime+0.5);setTimeout(function(){AMB.g.disconnect()},700);}catch(e){}AMB=null}}\nfunction toggleSound(){\n MUTED=!MUTED;\n document.getElementById('b_sound').textContent=MUTED?'\ud83d\udd07':'\ud83d\udd0a';\n if(MUTED){stopOm()}else{SFX.tap();omDrone()}\n}\n// browsers need one tap before audio \u2014 start drone on first touch\ndocument.addEventListener('pointerdown',function once(){omDrone();document.removeEventListener('pointerdown',once)},{once:true});\n\n// ---------- THEME: auto (day=light 7-19, night=dark) + manual cycle ----------\nvar THEME='auto';\nfunction applyTheme(){\n var t=THEME;\n if(t==='auto'){var h=new Date().getHours();t=(h>=7&&h<19)?'light':'dark';}\n document.body.setAttribute('data-theme',t==='light'?'light':'dark');\n document.getElementById('b_theme').textContent=THEME==='auto'?'\ud83d\udd04':(t==='light'?'\u2600\ufe0f':'\ud83c\udf19');\n document.querySelector('meta[name=theme-color]').content=t==='light'?'#eef2f8':'#04060d';\n}\nfunction cycleTheme(){THEME=THEME==='auto'?'dark':(THEME==='dark'?'light':'auto');applyTheme();SFX.tap()}\nsetInterval(applyTheme,60000);applyTheme();\n\nfunction fs(){try{if(!document.fullscreenElement)document.documentElement.requestFullscreen();else document.exitFullscreen();}catch(e){}}\n\n// ---------- STARS + COMETS ----------\n(function(){var s=document.getElementById('stars'),h='';\n for(var i=0;i<170;i++){var x=Math.random()*100,y=Math.random()*100,r=Math.random()*1.3+0.3,o=(Math.random()*0.7+0.2).toFixed(2);\n  h+='<div style=\"position:absolute;left:'+x+'%;top:'+y+'%;width:'+r+'px;height:'+r+'px;border-radius:50%;background:#fff;opacity:'+o+';animation:tw '+(Math.random()*5+2)+'s infinite '+(Math.random()*3)+'s\"></div>';}\n var st=document.createElement('style');st.textContent='@keyframes tw{50%{opacity:.08}}';document.head.appendChild(st);\n s.innerHTML=h;})();\nsetInterval(function(){var c=document.createElement('div');c.className='comet';\n c.style.left=(60+Math.random()*40)+'vw';c.style.top=(10+Math.random()*30)+'vh';\n c.style.animationDuration=(7+Math.random()*5)+'s';document.body.appendChild(c);\n setTimeout(function(){c.remove()},14000);},12000);\n\n// ---------- AGENTS ----------\nfunction build(){\n AG.forEach(function(a,i){\n  var ring=document.createElement('div');ring.className='orbit';sys.appendChild(ring);\n  var p=document.createElement('div');p.className='planet';p.id='p_'+a.id;\n  var c=COLORS[a.id]||'#58a6ff';\n  p.innerHTML='<div class=\"ring\"></div><div class=\"core\" style=\"background:radial-gradient(circle at 35% 30%,'+c+'ee,'+c+'55 70%,#000a)\">'+a.name.split(' ')[0].slice(0,4)+'</div><div class=\"plabel\">'+a.name+'</div>';\n  p.onclick=function(){SFX.tap();pick(a.id)};\n  sys.appendChild(p);\n  a._ring=ring;a._p=p;a._idx=i;\n  a._rad=[88,134,180,226][i%4];a._speed=[0.15,0.11,0.075,0.055][i%4]*(i>=4?-1:1);a._ang=Math.random()*6.28;\n });\n}\nfunction loop(){\n var w=sys.clientWidth,h=sys.clientHeight,cx=w/2,cy=h*0.31;\n AG.forEach(function(a){\n  a._ang+=a._speed*0.016;\n  var rx=a._rad*(w/390),ry=a._rad*0.42*(h/620);\n  var x=cx+Math.cos(a._ang)*rx,y=cy+Math.sin(a._ang)*ry;\n  a._p.style.left=x+'px';a._p.style.top=y+'px';\n  a._ring.style.left=cx+'px';a._ring.style.top=cy+'px';\n  a._ring.style.width=a._ring.style.height=(a._rad*2*(w/390))+'px';\n });\n requestAnimationFrame(loop);\n}\nfunction tab(t){SFX.open();\n cur=t;\n // chat must escape #sheet \u2014 backdrop-filter/transform on sheet traps\n // position:fixed descendants, so reparent to body for true fullscreen\n if(t==='chat'&&!window._chatMoved){\n  document.body.appendChild(document.getElementById('v_chat'));\n  window._chatMoved=1;\n }\n ['sys','drafts','out','world','chat','mem'].forEach(function(x){\n  document.getElementById('v_'+x).style.display=(x===t?(x==='chat'?'flex':'block'):'none');\n  document.getElementById('t_'+x).className=(x===t?'on':'');\n });\n renderCurrent();sheet.classList.remove('hidden');\n if(t==='chat')loadChat();\n}\nfunction renderCurrent(){\n if(cur==='sys')renderAgent();\n if(cur==='drafts')renderDrafts();\n if(cur==='out')renderFeed();\n if(cur==='world')renderWorld();\n if(cur==='chat')loadChat();\n if(cur==='mem')document.getElementById('mem').textContent=DATA.memory||'(empty \u2014 Sunny writes notes here)';\n}\nvar CHAT_LAST=0;\nasync function loadChat(){\n try{\n  var r=await fetch('/dash/chat');var log=await r.json();\n  var el=document.getElementById('chatlog');if(!el)return;\n  el.innerHTML=log.map(function(m){\n   var mine=m.role==='user';\n   var av=mine?'<div class=\"avm ravan\"><img src=\"/logo.svg\" alt=\"you\"></div>':'<div class=\"avm bot\">\ud83e\udd16</div>';\n   return '<div class=\"row '+(mine?'me':'')+'\">'+av\n    +'<div class=\"msg '+(mine?'user':'sunny')+'\">'+esc(m.text||'')\n    +'<span class=\"mt\">'+new Date(m.ts).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'})+'</span></div></div>';\n  }).join('')||'<div class=\"empty\">Say anything \u2014 \"scan Jaipur\", \"run pipeline\", \"pause\", \"status\"...</div>';\n  // only autoscroll if user is near bottom \u2014 don't jump while reading\n  if(el.scrollHeight-el.scrollTop-el.clientHeight<120)el.scrollTop=el.scrollHeight;\n }catch(e){}\n}\nasync function sendChat(){\n var i=document.getElementById('chatmsg'),t=i.value.trim();if(!t)return;\n i.value='';SFX.tap();\n try{await fetch('/dash/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:t})});}catch(e){SFX.deny();return}\n setTimeout(loadChat,1200);setTimeout(loadChat,4000);\n}\nfunction pick(id){SEL=id;SFX.tap();renderAgent();sheet.classList.remove('hidden');\n document.querySelectorAll('.planet').forEach(function(p){p.classList.remove('sel')});\n var el=document.getElementById('p_'+id);if(el)el.classList.add('sel');\n document.querySelectorAll('.tabs button').forEach(function(b){b.classList.remove('on')});\n document.getElementById('t_sys').classList.add('on');cur='sys';\n ['sys','drafts','out','world','chat','mem'].forEach(function(x){document.getElementById('v_'+x).style.display=(x==='sys'?'block':'none')});\n}\nfunction esc(s){return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}\nfunction renderAgent(){\n var a=(SEL==='core'||!SEL)?{name:'SHUNYA CORE',role:'Main brain \u2014 orchestrates every agent, 24/7 on Cloudflare edge',status:'active',metric:'always on'}:(AG.find(function(x){return x.id===SEL})||{});\n var d=DATA,paused=d.control&&d.control.paused;\n if(a.id==='sender'&&paused)a.status='paused';\n var el=document.getElementById('p_'+(SEL||''));\n if(el)el.classList.toggle('paused',a.status==='paused');\n var stats='';\n if(SEL==='core'||SEL==='sender'||!SEL){\n  stats='<div class=\"chips\">'\n   +'<span class=\"chip\">Sent <b>'+(d.sent||0)+'</b></span>'\n   +'<span class=\"chip\">Queued <b>'+(d.pending||0)+'</b></span>'\n   +'<span class=\"chip\">Drafts <b>'+(d.drafts_count||0)+'</b></span>'\n   +'<span class=\"chip\">Leads <b>'+(d.stats?d.stats.total_leads:0)+'</b></span>'\n   +'<span class=\"chip\">Hot <b>'+(d.stats?d.stats.hot_leads:0)+'</b></span>'\n   +'<span class=\"chip\">Family <b>'+(d.family&&d.family.agents?d.family.agents.length:0)+'</b></span></div>';\n }\n var btn='';\n if(SEL==='sender'||SEL==='core'||!SEL){\n  btn='<div class=\"act\"><button class=\"'+(paused?'go':'stop')+'\" onclick=\"cmd(\\''+(paused?'resume':'pause')+'\\')\">'+(paused?'\u25b6 RESUME SENDING':'\u23f8 PAUSE SENDING')+'</button>'\n    +'<button class=\"ghost\" onclick=\"tab(\\'drafts\\')\">REVIEW DRAFTS'+(d.drafts_count?' ('+d.drafts_count+')':'')+'</button></div>';\n }\n document.getElementById('v_sys').innerHTML=\n  '<div class=\"ptitle\" style=\"color:'+(COLORS[SEL]||'#8fd0ff')+'\">'+(a.name||'?')+'</div>'\n  +'<div class=\"prole\">'+(a.role||'')+'</div>'\n  +'<div class=\"chips\"><span class=\"chip\">Status <b>'+((a.status==='paused')?'PAUSED':(a.status||'ACTIVE'))+'</b></span>'\n  +'<span class=\"chip\">'+(a.metric||'')+'</span>'\n  +(a.tools?'<span class=\"chip\">Tools <b>'+a.tools+'</b></span>':'')+'</div>'+stats+btn;\n}\nfunction renderDrafts(){\n var ds=DATA.drafts||[];\n var badge=document.getElementById('dbadge');\n badge.style.display=ds.length?'block':'none';badge.textContent=ds.length;\n if(!ds.length){document.getElementById('v_drafts').innerHTML='<div class=\"empty\">No pending drafts \u2014 agents are working.</div>';return;}\n document.getElementById('v_drafts').innerHTML=ds.map(function(x){\n  return '<div class=\"dcard\"><div class=\"top\"><span class=\"nm\">'+x.name+'</span><span class=\"ch\">'+x.channel+'</span></div>'\n   +(x.to?'<div class=\"to\">\u2192 '+x.to+'</div>':'')\n   +'<div class=\"msg\">'+x.body.replace(/</g,'&lt;')+'</div>'\n   +'<div class=\"ops\"><button class=\"ap\" onclick=\"cmd(\\'approve\\',\\''+x.id+'\\')\">\u2713 APPROVE</button>'\n   +'<button class=\"rj\" onclick=\"cmd(\\'reject\\',\\''+x.id+'\\')\">\u2715 SKIP</button></div></div>';\n }).join('');\n}\nfunction renderFeed(){\n var rows=(DATA.recent||[]).map(function(r){\n  var st=r.sent?'<span class=\"st-sent\">SENT</span>':r.dead?'<span class=\"st-dead\">DEAD</span>':'<span class=\"st-queued\">QUEUED</span>';\n  return '<tr><td>'+r.to+'</td><td>'+r.name+'</td><td>'+st+'</td><td>'+r.at+'</td></tr>';\n }).join('');\n document.getElementById('ob').innerHTML='<tr><th>To</th><th>Business</th><th>Status</th><th>When</th></tr>'+rows;\n}\n// ---------- WORLD MAP (tactical view, real scrape cities) ----------\nvar RCOL={IN:'#3fb950',GCC:'#ffd76a',EU:'#58a6ff',NA:'#4dd0e1',SEA:'#a371f7',OC:'#26c6da',LATAM:'#ff8c42',AFR:'#f778ba',CAsia:'#ba68c8'};\nvar RNAME={IN:'INDIA',GCC:'GULF',EU:'EUROPE',NA:'N.AMERICA',SEA:'SE-ASIA',OC:'OCEANIA',LATAM:'LATAM',AFR:'AFRICA',CAsia:'C-ASIA'};\nfunction renderWorld(){\n var m=document.getElementById('wmap'),geo=(DATA.geo)||[];\n if(!m.dataset.built){\n  m.innerHTML='';m.dataset.built='1';\n  // lat/lon grid every 30/60 deg\n  for(var la=-60;la<=60;la+=30){var y=(90-la)/180*100;\n   var g=document.createElement('div');g.className='wgrid';g.style.left='0';g.style.right='0';g.style.top=y+'%';m.appendChild(g);}\n  for(var lo=-180;lo<180;lo+=60){var x=(lo+180)/360*100;\n   var g2=document.createElement('div');g2.className='wgrid';g2.style.top='0';g2.style.bottom='0';g2.style.left=x+'%';m.appendChild(g2);}\n  var wc=document.createElement('canvas');wc.id='wcanvas';\n  wc.style.cssText='position:absolute;inset:0;width:100%;height:100%;z-index:0;pointer-events:none';\n  m.appendChild(wc);\n  ensureLand(function(){setTimeout(function(){drawLand(wc)},50);});\n }\n // clear old dots only\n m.querySelectorAll('.wdot,.wlbl').forEach(function(e){e.remove()});\n geo.forEach(function(g){\n  var x=(g.lon+180)/360*100,y=(90-g.lat)/180*100;\n  var c=RCOL[g.region]||'#58a6ff';\n  var d=document.createElement('div');d.className='wdot';\n  d.style.left=x+'%';d.style.top=y+'%';d.style.background=c;d.style.color=c;\n  d.style.animationDelay=(Math.random()*2.4).toFixed(2)+'s';\n  d.onclick=function(){SFX.tap();\n   document.getElementById('winfo').innerHTML='<b style=\"color:'+c+'\">'+g.name+'</b> \u00b7 '+g.country+' \u00b7 <b>'+g.leads+'</b> leads';};\n  m.appendChild(d);\n });\n // legend with live counts\n var byReg={};geo.forEach(function(g){byReg[g.region]=(byReg[g.region]||0)+g.leads;});\n document.getElementById('wlegend').innerHTML=Object.keys(RCOL).map(function(r){\n  return '<span style=\"border-color:'+RCOL[r]+'66;color:'+RCOL[r]+'\">'+RNAME[r]+' '+(byReg[r]||0)+'</span>';}).join('');\n}\nasync function cmd(action,id){\n try{await fetch('/dash/cmd',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:action,id:id||''})});}catch(e){SFX.deny();return}\n if(action==='approve')SFX.send();else if(action==='reject')SFX.deny();else SFX.tap();\n load();\n}\nasync function sendNote(){\n var n=document.getElementById('note');if(!n.value.trim())return;\n try{await fetch('/dash/cmd',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'note',note:n.value})});SFX.send();}catch(e){}\n n.value='';load();\n}\nvar lastDrafts=-1;\nasync function load(){\n if(document.hidden)return;\n try{\n  var d=await(await fetch('/dash/api',{cache:'no-store'})).json();DATA=d;\n  if(!AG.length&&d.agents){AG=d.agents;build();loop();}\n  else if(d.agents)AG.forEach(function(a,i){var n=d.agents[i];if(n){a.status=n.status;a.metric=n.metric;}});\n  if(d.drafts_count!==undefined&&lastDrafts>=0&&d.drafts_count>lastDrafts)SFX.alert();\n  if(d.drafts_count!==undefined)lastDrafts=d.drafts_count;\n  document.getElementById('clock').textContent=new Date().toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'});\n  if(!sheet.classList.contains('hidden'))renderCurrent();\n }catch(e){document.querySelector('.live').style.color='#f85149';}\n}\n// ---------- LIVE MISSION CONTROL ----------\n// TopoJSON -> land polygons (real world map)\nvar LAND=null;\nfunction topoDecode(t){\n var tr=t.transform,arcs=t.arcs,out=[];\n for(var i=0;i<arcs.length;i++){\n  var a=arcs[i],x=0,y=0,pts=[];\n  for(var j=0;j<a.length;j++){\n   x+=a[j][0];y+=a[j][1];\n   pts.push(tr?[x*tr.scale[0]+tr.translate[0],y*tr.scale[1]+tr.translate[1]]:[x,y]);\n  }\n  out.push(pts);\n }\n return out;\n}\nfunction topoPolys(topo){\n var arcs=topoDecode(topo),polys=[];\n function ring(idx){\n  var pts=[];\n  idx.forEach(function(ai){\n   var arc=arcs[ai<0?~ai:ai],seq=ai<0?arc.slice().reverse():arc;\n   if(pts.length)seq=seq.slice(1);\n   for(var i=0;i<seq.length;i++)pts.push(seq[i]);\n  });\n  return pts;\n }\n (topo.objects.countries.geometries||[]).forEach(function(g){\n  var polys_=g.type==='Polygon'?[g.arcs]:(g.type==='MultiPolygon'?g.arcs:[]);\n  polys_.forEach(function(p){p.forEach(function(r){polys.push(ring(r));});});\n });\n return polys;\n}\nfunction ensureLand(cb){\n if(LAND){cb();return}\n fetch('/world.json').then(function(r){return r.json()}).then(function(t){\n  LAND=topoPolys(t);cb();\n }).catch(function(){LAND=[];cb();});\n}\nfunction drawLand(cv){\n cv=cv||document.getElementById('lcanvas');if(!cv)return;\n var w=cv.clientWidth,h=cv.clientHeight;if(!w)return;\n cv.width=w*devicePixelRatio;cv.height=h*devicePixelRatio;\n var ctx=cv.getContext('2d');ctx.scale(devicePixelRatio,devicePixelRatio);\n ctx.clearRect(0,0,w,h);\n if(!LAND||!LAND.length)return;\n ctx.beginPath();\n LAND.forEach(function(ring){\n  for(var i=0;i<ring.length;i++){\n   var p=liveProject(ring[i][1],ring[i][0],w,h);\n   if(i===0)ctx.moveTo(p.x,p.y);else ctx.lineTo(p.x,p.y);\n  }\n  ctx.closePath();\n });\n var gr=ctx.createLinearGradient(0,0,0,h);\n gr.addColorStop(0,'rgba(20,50,110,.55)');gr.addColorStop(1,'rgba(8,18,45,.65)');\n ctx.fillStyle=gr;ctx.fill();\n ctx.strokeStyle='rgba(90,160,255,.28)';ctx.lineWidth=.6;ctx.stroke();\n}\nvar LIVE=false,LSEEN={},LCENT={},LPINS={},PACKETS=[],AGENTS_LIVE=[],LIVETICK=[];\nvar CTRY_HINT=[['india','India'],['ahmedabad','India'],['mumbai','India'],['delhi','India'],['bengaluru','India'],['bangalore','India'],['pune','India'],['chennai','India'],['usa','USA'],['united states','USA'],['austin','USA'],['texas','USA'],['uk','UK'],['london','UK'],['united kingdom','UK'],['germany','Germany'],['berlin','Germany'],['netherlands','Netherlands'],['amsterdam','Netherlands'],['uae','UAE'],['dubai','UAE'],['abu dhabi','UAE'],['canada','Canada'],['toronto','Canada'],['australia','Australia'],['sydney','Australia'],['melbourne','Australia'],['qatar','Qatar'],['doha','Qatar'],['saudi','Saudi Arabia'],['riyadh','Saudi Arabia'],['singapore','Singapore'],['malaysia','Kuala Lumpur'],['kuala lumpur','Malaysia'],['indonesia','Jakarta'],['jakarta','Indonesia'],['philippines','Manila'],['manila','Philippines'],['vietnam','Ho Chi Minh'],['ho chi minh','Vietnam'],['brazil','Sao Paulo'],['sao paulo','Brazil'],['mexico','Mexico City'],['mexico city','Mexico'],['kenya','Nairobi'],['nairobi','Kenya'],['uzbekistan','Tashkent'],['tashkent','Uzbekistan']];\nfunction countryOf(t){t=(t||'').toLowerCase();for(var i=0;i<CTRY_HINT.length;i++)if(t.indexOf(CTRY_HINT[i][0])>=0)return CTRY_HINT[i][1];return 'India';}\nfunction liveProject(lat,lon,w,h){return{x:(lon+180)/360*w,y:(90-lat)/180*h};}\nfunction toggleLive(){\n LIVE=!LIVE;document.getElementById('liveview').style.display=LIVE?'block':'none';\n if(LIVE){initLive();SFX.open();startLivePoll();}\n else{stopLivePoll();}\n}\nvar LPT=null;\nfunction startLivePoll(){LPT=setInterval(liveTick,4000);liveTick();}\nfunction stopLivePoll(){if(LPT){clearInterval(LPT);LPT=null}}\nfunction initLive(){\n var m=document.getElementById('lmap');m.innerHTML='';\n // grid\n for(var la=-60;la<=60;la+=30){var g=document.createElement('div');g.style.cssText='position:absolute;left:0;right:0;top:'+((90-la)/180*100)+'%;border-top:1px solid #1a3a6a55';m.appendChild(g);}\n for(var lo=-180;lo<180;lo+=60){var g2=document.createElement('div');g2.style.cssText='position:absolute;top:0;bottom:0;left:'+((lo+180)/360*100)+'%;border-left:1px solid #1a3a6a55';m.appendChild(g2);}\n // country pins from geo\n LCENT={};(DATA.geo||[]).forEach(function(g){\n  if(!LCENT[g.country])LCENT[g.country]={lat:0,lon:0,n:0};\n  LCENT[g.country].lat+=g.lat;LCENT[g.country].lon+=g.lon;LCENT[g.country].n++;\n });\n Object.keys(LCENT).forEach(function(c){LCENT[c].lat/=LCENT[c].n;LCENT[c].lon/=LCENT[c].n;});\n LPINS={};Object.keys(LCENT).forEach(function(c){\n  var p=document.createElement('div');p.className='lpin';p.id='pin_'+c;\n  p.style.cssText='position:absolute;width:12px;height:12px;margin:-6px;border-radius:50%;background:#3fb950;box-shadow:0 0 12px #3fb950;cursor:pointer;z-index:3';\n  p.title=c;p.onclick=function(){\n   LIVETICK.unshift('\ud83d\udccd '+new Date().toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'})+' \u00b7 '+c+' \u2014 agents monitoring \u00b7 outreach armed');\n   if(LIVETICK.length>8)LIVETICK.pop();\n   document.getElementById('lticker').innerHTML=LIVETICK.map(function(t){return '<div>'+t+'</div>'}).join('');\n   p.style.transform='scale(1.8)';setTimeout(function(){p.style.transform=''},400);SFX.tap();\n  };\n  m.appendChild(p);LPINS[c]=p;\n });\n // label layer\n var lbl=document.createElement('div');lbl.id='llabels';lbl.style.cssText='position:absolute;inset:0;pointer-events:none;z-index:2';m.appendChild(lbl);\n // packet layer\n var pl=document.createElement('div');pl.id='lpackets';pl.style.cssText='position:absolute;inset:0;pointer-events:none;z-index:4';m.appendChild(pl);\n // ambient agents\n AGENTS_LIVE=[];\n for(var i=0;i<4;i++){\n  var a=document.createElement('div');a.className='lagent';\n  a.style.cssText='position:absolute;width:8px;height:8px;border-radius:50%;background:#ffd76a;box-shadow:0 0 10px #ffd76a;z-index:4';\n  document.getElementById('lpackets').appendChild(a);\n  AGENTS_LIVE.push({el:a,t:Math.random(),from:null,to:null,speed:0.15+Math.random()*0.1});\n }\n layoutLive();window.addEventListener('resize',layoutLive);\n ensureLand(drawLand);\n LSEEN={};(DATA.recent||[]).forEach(function(r){if(r.sent)LSEEN[r.to+r.name]=1;});\n}\nfunction layoutLive(){\n var m=document.getElementById('lmap');if(!m||!m.clientWidth)return;\n var w=m.clientWidth,h=m.clientHeight;\n drawLand();\n Object.keys(LPINS).forEach(function(c){\n  var pt=liveProject(LCENT[c].lat,LCENT[c].lon,w,h);\n  LPINS[c].style.left=pt.x+'px';LPINS[c].style.top=pt.y+'px';\n });\n // labels\n var lbl=document.getElementById('llabels');if(lbl)lbl.innerHTML=Object.keys(LPINS).map(function(c){\n  var pt=liveProject(LCENT[c].lat,LCENT[c].lon,w,h);\n  return '<div style=\"position:absolute;left:'+(pt.x+10)+'px;top:'+(pt.y-4)+'px;font-size:8px;color:#3fb95099;white-space:nowrap\">'+c+'</div>';}).join('');\n}\nfunction liveTick(){\n if(document.hidden)return;\n fetch('/dash/api',{cache:'no-store'}).then(function(r){return r.json()}).then(function(d){\n  DATA=d;\n  if(!LIVE)return;\n  // self-heal: if pins never built (geo loaded late), rebuild now\n  if(d.geo&&LCENT&&Object.keys(LCENT).length===0){initLive();return}\n  if(d.geo&&!LPINS[Object.keys(LPINS)[0]]){initLive();return}\n  // stats\n  var sentN=(d.recent||[]).filter(function(r){return r.sent}).length;\n  document.getElementById('lstats').textContent='SENT '+d.sent+' \u00b7 QUEUED '+d.pending+' \u00b7 LEADS '+((d.stats||{}).total_leads||0);\n  // new sent -> packets\n  (d.recent||[]).forEach(function(r){\n   var key=r.to+r.name;\n   if(r.sent&&!LSEEN[key]){\n    LSEEN[key]=1;\n    var ctry=countryOf(r.addr+' '+r.name+' '+r.to);\n    if(LCENT[ctry])spawnPacket(ctry,r.name||r.to,'SENT');\n    LIVETICK.unshift('\u2708 '+new Date().toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'})+' \u2192 '+ctry+' \u00b7 '+(r.name||r.to));\n    if(LIVETICK.length>8)LIVETICK.pop();\n    document.getElementById('lticker').innerHTML=LIVETICK.map(function(t){return '<div>'+t+'</div>'}).join('');\n    SFX.send();\n   }else if(!r.sent&&!r.dead&&!LSEEN[key]){\n    LSEEN[key]=1;\n    var c2=countryOf(r.addr+' '+r.name+' '+r.to);\n    if(LCENT[c2])spawnPacket(c2,r.name||r.to,'QUEUED',true);\n   }\n  });\n  // ambient agents move\n  var m=document.getElementById('lmap'),w=m.clientWidth,h=m.clientHeight;\n  AGENTS_LIVE.forEach(function(ag){\n   if(!ag.from){pickAgentRoute(ag,w,h);return}\n   ag.t+=ag.speed*0.016*4;\n   if(ag.t>=1){ag.t=0;ag.from=ag.to;ag.to=null;pickAgentRoute(ag,w,h);return}\n   var p0=liveProject(ag.from.lat,ag.from.lon,w,h),p1=liveProject(ag.to.lat,ag.to.lon,w,h);\n   var cx=(p0.x+p1.x)/2,cy=Math.min(p0.y,p1.y)-60;\n   var t=ag.t,x=(1-t)*(1-t)*p0.x+2*(1-t)*t*cx+t*t*p1.x,y=(1-t)*(1-t)*p0.y+2*(1-t)*t*cy+t*t*p1.y;\n   ag.el.style.left=x+'px';ag.el.style.top=y+'px';\n  });\n }).catch(function(){});\n}\nfunction pickAgentRoute(ag,w,h){\n var cs=Object.keys(LCENT);if(cs.length<2)return;\n var c1=cs[Math.floor(Math.random()*cs.length)],c2=cs[Math.floor(Math.random()*cs.length)];\n ag.from=LCENT[c1];ag.to=LCENT[c2];ag.t=0;\n}\nfunction spawnPacket(ctry,label,status,ghost){\n var m=document.getElementById('lpackets'),w=m.clientWidth,h=m.clientHeight;\n var from=LCENT['India']||Object.values(LCENT)[0],to=LCENT[ctry];\n if(!from||!to)return;  // unknown country -> no fake packet\n var p0=liveProject(from.lat,from.lon,w,h),p1=liveProject(to.lat,to.lon,w,h);\n var cx=(p0.x+p1.x)/2,cy=Math.min(p0.y,p1.y)-80;\n var el=document.createElement('div');\n el.style.cssText='position:absolute;width:10px;height:10px;margin:-5px;border-radius:50%;z-index:6;'+\n  'background:'+(ghost?'#8fa3c8':'#ffd76a')+';box-shadow:0 0 14px '+(ghost?'#8fa3c8':'#ffd76a')+';'+\n  'display:flex;align-items:center;justify-content:center;font-size:0;color:#fff';\n el.textContent='\u2708';el.style.fontSize='9px';\n m.appendChild(el);\n var start=performance.now(),dur=2600;\n function frame(now){\n  var t=Math.min((now-start)/dur,1),e=t<.5?2*t*t:1-Math.pow(-2*t+2,2)/2;\n  var x=(1-e)*(1-e)*p0.x+2*(1-e)*e*cx+e*e*p1.x,y=(1-e)*(1-e)*p0.y+2*(1-e)*e*cy+e*e*p1.y;\n  el.style.left=x+'px';el.style.top=y+'px';\n  // trail\n  if(!ghost&&Math.random()<0.5){var tr=document.createElement('div');tr.style.cssText='position:absolute;width:3px;height:3px;border-radius:50%;background:#ffd76a88;left:'+(x-1)+'px;top:'+(y-1)+'px';m.appendChild(tr);setTimeout(function(){tr.remove()},800);}\n  if(t<1)requestAnimationFrame(frame);else{\n   // arrival flash on pin\n   var pin=LPINS[ctry];if(pin){pin.style.transform='scale(2.4)';pin.style.background='#fff';setTimeout(function(){pin.style.transform='';pin.style.background='#3fb950'},500);}\n   el.remove();\n  }\n }\n requestAnimationFrame(frame);\n}\nload();setInterval(load,20000);\n</script>\n</body>\n</html>\n";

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
