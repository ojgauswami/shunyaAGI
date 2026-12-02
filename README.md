<p align="center">
  <img src="assets/banner.svg" alt="ShunyaAGI — Autonomous Agent Operations" width="100%">
</p>

# ShunyaAGI

**A self-running AI agent company.** ShunyaAGI finds clients worldwide, researches their businesses, writes personalized outreach, sends it at the right hour in the prospect's timezone, monitors replies, and keeps itself healthy — 24 hours a day, 365 days a year, on infrastructure that costs ₹0.

Built and founded by **Ojgauswami**.

---

## What it does

| Function | Agent | Detail |
|---|---|---|
| Lead discovery | **Lead Hunter** | Scrapes businesses across 60+ cities — India, US, UK, EU, GCC, SEA, Oceania, Africa, LATAM |
| Qualification | **Researcher** | Audits websites, scores pain points, prioritizes hot leads |
| Messaging | **Copywriter** | Writes human-sounding, consultative outreach per market |
| Delivery | **Sender** | Timezone-aware email delivery, reputation-safe caps, deliverability rules |
| Response | **Reply Monitor** | Watches the inbox, alerts instantly on replies |
| Immunity | **Self-Heal + Warden** | Detects failures, repairs data, spawns fixers, auto-pauses on risk |
| Strategy | **Council** | Multiple agents deliberate and decide market focus |
| Foresight | **Predict** | Scores reply probability, learns from outcomes |
| Orders | **Dispatcher** | Executes boss commands: `/scan`, `/run`, `/code`, `/council` |
| Platform | **Sunny (Boss)** | Conversational control via Telegram + dashboard chat |

## How it's built

```
GitHub Actions  → the nervous system (15+ scheduled workflows)
Cloudflare KV  → shared memory and state
Cloudflare Workers → live dashboard, chat console, world map
Gmail SMTP/IMAP → outreach + reply detection
Groq LLM        → agent reasoning and copy
OSM/Overpass    → worldwide business data
Telegram API    → command + alert channel
```

## The dashboard

A phone-first PWA mission-control:

- **LIVE OPS** — real world map, country pins, live send packets
- **💬 CHAT** — talk to Sunny like a teammate; he can scan, run, pause, and decide
- **Agents** — every agent's role, tools, senses, permissions
- **Drafts / Outbox** — review and control every message
- **Memory** — persistent notes and lessons

## Principles

- **Real data only.** No fabricated leads, metrics, or claims — verified or it doesn't ship.
- **Human in the loop** for anything client-facing that matters.
- **Zero-budget infrastructure** — free tiers, carefully metered.
- **Self-healing** — the system watches itself and fixes what breaks.

## Founder

**Ojgauswami** — builds autonomous systems that run businesses while you sleep.

---

*ShunyaAGI — the agent that never sleeps.*
