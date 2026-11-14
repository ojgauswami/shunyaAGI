# Deploy Sunny 24/7 on Cloudflare (FREE, always-on, ~10 min)

Laptop can sleep — Sunny stays online on Cloudflare's edge.
Free tier: 100k requests/day, plenty.

## Steps (dashboard only, no coding)

1. Go to https://dash.cloudflare.com → sign up FREE (email only, no card)
2. Left menu → **Workers & Pages** → **Create** → **Create Worker**
   - Name: `sunny-agI` → Deploy → you get a worker URL like
     `https://sunny-agi.<you>.workers.dev`
3. **Add KV storage** (for memory + draft approvals):
   - Workers & Pages → KV → Create namespace → name: `SUNNY_KV`
   - Back in your worker → Settings → Variables and Secrets:
     - **KV Namespace Bindings** → Add → Variable name: `KV`, namespace: `SUNNY_KV`
4. **Add secrets** (same page → Add → Secret):
   - `TG_TOKEN` = your bot token (9058366770:...)
   - `GROQ_KEY` = gsk_...
   - `ALLOWED_ID` = 5187503012
   - `WEBHOOK_SECRET` = any random string you invent (e.g. `sunny2026x`)
5. **Paste code**: Worker → Edit Code → delete everything → paste ALL of
   `cloud/worker.js` → Deploy
6. **Point Telegram at it** — run once in browser or terminal:
   ```
   https://api.telegram.org/bot<TG_TOKEN>/setWebhook?url=https://sunny-agi.<you>.workers.dev/?secret_token=<WEBHOOK_SECRET>
   ```
   (replace <TG_TOKEN>, url, <WEBHOOK_SECRET> with your values)
7. Message @Shunya_AGI_bot on Telegram → Sunny replies from the cloud. ✅

## IMPORTANT: laptop bot conflict

If both laptop bot AND cloud worker poll the same bot token → messages get
split randomly. Pick ONE:
- Cloud = 24/7 always → then STOP laptop bot: taskkill the python process
  or just don't run shunya_bot.py anymore.
- Laptop = dev/testing.

## What runs where (final architecture)

| Job | Where | Cost |
|---|---|---|
| Sunny chat + approvals (24/7) | Cloudflare Worker | free |
| Lead scrape → audit → drafts (2x daily) | GitHub Actions | free |
| Hermes full agent (sub-agents, skills) | laptop / later Oracle free VM | free |
| Actual email/WhatsApp sending | manual forward or SMTP (later) | free |
