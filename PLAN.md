# One-Main-Agent Business System — Plan (Budget: ₹0)

## LIVE STATUS (night of build)

- ✅ Sunny bot LIVE on Telegram (@Shunya_AGI_bot) — laptop mode
- ✅ Cloud pipeline PROVEN: GitHub Actions scraped US leads → audited
  websites → drafted outreach → sent to Telegram (run 43637398397, all green)
- ✅ Pipeline runs 2x daily automatically (cron) — works with laptop off
- ✅ Sunny-bot poller every 15 min on GitHub = always-on chat (~15min latency)
- ✅ Secrets on GitHub (GROQ_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_USER_ID)
- ✅ Repo: github.com/ojgauswami/shunyaAGI (private)
- ✅ Hermes Agent v0.23.1 installed at D:\hermes (CLI+gateway+TUI OK;
  web UI build OOM'd on 8GB — non-blocking)
- ✅ Cloudflare 24/7 worker code ready: cloud/worker.js + cloud/DEPLOY.md
  — needs user's free Cloudflare signup (10 min) for instant replies
- ⏳ gmaps_scraper.exe still downloading (backup scraper; OSM works)

## What you actually want (my understanding)

- **1 main "CEO agent"** that runs everything, controls it from phone + laptop
- **Sub-agents** that: find leads (maps/social), reach out, talk like a human,
  build websites/apps/IoT for clients, and alert you before replying to anyone
- **Human-in-the-loop**: agent drafts everything → you approve → it sends
- **Later**: spawn specialized teams (frontend / backend / security / IoT / dev→deploy)
- **Free/open-source only**

## Honest reality check first (important)

1. **"Agents better than humans"** — agents are better at *speed and volume*
   (research, outreach, follow-ups). They are NOT better at closing deals or
   building trust. Indian clients especially will detect fake/pushy bots and
   report them. Your human-approval gate is the right design — keep it forever,
   not just at the start.
2. **WhatsApp is risky.** Unofficial automation (WAHA, Evolution API, Baileys)
   works but Meta bans numbers — and in India your client number IS your
   business. Official WhatsApp Business API is legal but not free
   (~₹0.11–0.38 utility / ₹0.86+ marketing per message). Recommendation:
   start with Telegram + Email (both free), add official WhatsApp API once
   you earn first money.
3. **Free LLM tiers have limits.** Groq free = ~1,000 req/day, OpenRouter
   `:free` = 50 req/day, Gemini free = per-project caps. For real volume you
   eventually need either a cheap paid API or local models (Ollama) — a decent
   laptop can run 7–9B models for drafts.
4. **Scraping is legal-gray in India** (DPDP Act 2023). Public business data
   (name, phone, address from Google Maps) for B2B outreach is commonly done,
   but don't scrape personal data or spam. Keep outreach polite and opt-out-able.

---

## Recommended Architecture (all free)

```
PHONE/LAPTOP CONTROL
        │
        ▼
   TELEGRAM BOT  ←── alerts, approvals, commands (free, instant, 24/7)
        │
        ▼
   MAIN AGENT ("CEO")  ←── Hermes Agent or CrewAI orchestrator
        │
   ┌────┼──────────────┐
   ▼    ▼              ▼
LEAD   OUTREACH      CHAT/SALES
AGENT  AGENT         AGENT
   │    │              │
   ▼    ▼              ▼
maps  draft→Telegram→you approve→send
scraper               │
                       ▼
                CRM (leads, replies, status)
                       │
                       ▼
              PROJECT AGENTS (later):
              frontend / backend / IoT / dev→deploy
```

### Layer-by-layer stack

| Layer | Tool | Cost | Why |
|---|---|---|---|
| Main brain | **Hermes Agent** (Nous Research) or **CrewAI** | free | Hermes has built-in messaging gateway (Telegram/WhatsApp), memory, skills. CrewAI is simpler for role-based teams. |
| Orchestration glue | **n8n** (self-hosted community) or Python scripts | free | Visual workflows: scraper → LLM → Telegram approval → send |
| LLM (primary) | **Groq free tier** (`gpt-oss-120b`) or **Gemini API free** | free | Fast + decent. Groq 30 RPM / ~1K req/day |
| LLM (fallback) | **OpenRouter `:free` models** | free | 50 req/day, many models |
| LLM (backup/offline) | **Ollama** local model (`qwen2.5`, `gemma3`) | free | Runs on your laptop, private, unlimited |
| Lead scraping | **gosom/google-maps-scraper** (Go, has REST API) or **mahanaicoach/google-maps-scraper-kit** (Python) | free | Name, phone, email, website, socials, ratings → CSV/JSON |
| Extra lead sources | Google Maps scraper + Instagram/Facebook public pages, IndiaMART/Justdial scraping (careful) | free | Multi-source lead list |
| Alerts + approval channel | **Telegram Bot** (via @BotFather) | free | Better than WhatsApp for this — no ban risk, instant push to phone |
| Email outreach | **SMTP free** (Gmail app password, or Brevo/Resend free tier ~300 emails/day) | free | Safe, legal cold-outreach channel for B2B |
| WhatsApp (later) | Official **WhatsApp Business Cloud API** via a BSP, or WAHA/Evolution (ban risk) | ~paid | Only after revenue; start with utility templates (cheaper) |
| Inbox/CRM | **Chatwoot** (self-hosted) or Google Sheets → later **Twenty CRM** | free | Track every lead + conversation |
| Knowledge base ("learn from founders") | RAG: ingest books, YouTube transcripts, founder interviews, sales scripts → embeddings + local vector store | free | Build a `knowledge/` folder; agent retrieves relevant advice per task |
| Phone control | Telegram bot commands: `/leads`, `/approve`, `/status`, `/pause` | free | You approve from anywhere |
| Dashboard (later) | Streamlit / n8n UI on laptop | free | See pipeline + agent activity |

---

## The approval gate (your key requirement)

Every outbound action follows this loop:

1. Agent researches lead → writes personalized message
2. Sends draft to **your Telegram** with lead details + "Approve / Edit / Reject"
3. You tap approve → agent sends via chosen channel
4. Reply comes back → agent summarizes + suggests response → **again your approval**
5. Hot lead → agent alerts you instantly ("client replied, interested in website")

This is one n8n workflow or a LangGraph `interrupt` node. Non-negotiable — it
protects your number and your reputation.

## Phases

**Phase 1 — Brain + alerts (week 1)**
- Install Hermes Agent (or n8n + Ollama) on laptop
- Create Telegram bot → connect → test `/status`
- Connect one free LLM (Groq or Gemini)
- *Deliverable: you can chat with your agent from phone, it can read files/run tools*

**Phase 2 — Lead machine (week 2–3)**
- Run google-maps-scraper for "clinics in Pune", "restaurants in Mumbai" etc.
- Build `leads.csv` → dedupe → score (has website? bad reviews? no online presence = needs your service)
- Agent writes 1 personalized opener per lead → Telegram approval queue
- Email sending via free SMTP
- *Deliverable: daily batch of qualified Indian leads, you approve, outreach goes out*

**Phase 3 — Sales chat agent (week 3–4)**
- Reply-handling agent with your service catalog + pricing (you give it everything)
- Objection handling trained on your `knowledge/` folder (founder/sales content)
- Hot-lead detection → instant Telegram alert → you take over or approve AI reply
- *Deliverable: leads reply on email/Telegram, agent drafts human-sounding responses*

**Phase 4 — First client → first project (month 2)**
- When someone says yes: agent helps scope the project, generates proposal,
  breaks into tasks for dev agents
- You still do final delivery QA yourself at first

**Phase 5 — Agent dev teams (later)**
- Sub-agents for frontend (React/Next), backend (Node/Python), IoT (ESP32/Arduino —
  genuinely open-source ecosystem), security review, deploy (VPS/Netlify free tiers)
- Same approval pattern: agent builds → you review → ship

---

## "Learn from top founders" — how to actually do it free

- Create `knowledge/` folder: sales scripts, your service pricing, FAQ, objections,
  plus curated content (YouTube transcript scrapes of sales/founder talks, free
  business books via Project Gutenberg / PDF drive — respect copyright)
- Agent uses RAG: when writing outreach it retrieves "how top sellers handle
  price objection" etc.
- Keep a `memory.md` the agent updates: what messaging worked, which niches replied

## Files/folders to start with

```
makingaiagents/
├── PLAN.md            ← this file
├── knowledge/         ← sales knowledge, scripts, founder content
├── leads/             ← scraped CSVs (gitignored — personal data)
├── agents/            ← agent definitions (CrewAI crews or Hermes skills)
├── workflows/         ← n8n exported workflows
└── .env               ← API keys (never commit)
```

## Key repos found (verified real)

- `gosom/google-maps-scraper` — Go, MIT, CLI+REST API, ~120 places/min
- `mahanaicoach/google-maps-scraper-kit` — Python, no API key, exports socials+emails
- `ozhehkovski/geoleadscraper` — Chrome extension, CSV/XLSX, has MCP server
- `merdandt/SalesShortcut` — full multi-agent SDR system (lead finder + research + outreach + UI)
- `alinaqi/reachgenie` — open-source AI SDR platform
- `itbaans/sales-rep-agent` — LangGraph + voice sales agent
- `siddhashutosh/Dialoft` — voice SDR (Vapi/LiveKit)
- `LufeDigitalWave/open-source-whatsapp-stack` — Evolution API + Chatwoot + n8n docker stack
- n8n workflow templates for WhatsApp outreach + lead capture (n8n.io/workflows)

## Decisions locked in

- **Niche: B2B / professional services** — CAs, real estate agents, coaching
  classes, clinics, CA/law firms. High ticket, fewer clients needed.
  Lead filter: business HAS website but it's bad/old, OR has no online
  presence but pays for ads (check Google Ads pixel on their site — scraper
  can detect this = they already spend money on marketing = warm lead).
- **Laptop: 8GB RAM, no GPU** → cloud-first. Main brain = Groq free
  (`gpt-oss-120b`, 30 RPM / ~1K req/day) → fallback Gemini free → fallback
  OpenRouter `:free`. Ollama skipped (too weak on 8GB); revisit if needed.
- **Framework: Hermes Agent** (Nous Research) — built-in Telegram gateway for
  phone control + alerts, persistent memory, skills system, supports free
  OpenAI-compatible endpoints.

## What I need from you to start building Phase 1

1. **Telegram bot token** — only thing I can't do for you:
   - Install Telegram on phone → search `@BotFather` → send `/newbot` →
     name it (e.g. `MyAgentBot`) → copy the token it gives → paste here
   - Also send me your Telegram user ID (message `@userinfobot` → copy number)
2. **Free API key** — pick ONE to start:
   - Groq: console.groq.com → API Keys (fastest models)
   - or Google AI Studio: aistudio.google.com → Get API key (Gemini)
3. Later: list of services you'll sell + pricing (agent needs this to pitch)
