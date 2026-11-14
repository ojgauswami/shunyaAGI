# Outreach Timing Rules (24/7 operation)

Agents MUST check the prospect's LOCAL time before any outreach.
Convert lead location → timezone → allowed window.

## Allowed windows (prospect local time)

Data-backed (Smartlead 850M+ emails, BulkEmailBoxer 50M+, Belkins 2025):
peak replies 7am–noon, secondary 2–4pm, dead zone 12–2pm, weekends weak.
ENFORCED in agents/send_kv_outbox.py — these are the hard gates.

| Region | Days | Hours (local) | Never |
|---|---|---|---|
| US/Canada/UK/EU | Mon–Thu full, Fri AM only | 7:00–12:00 + 14:00–16:00 | 12–2pm, Fri PM, after 4pm. Sat/Sun: peak windows only (experiment — local owners check mail) |
| UAE/Gulf | Sun–Thu | 8:00–12:00 + 16:00–19:00 | Sat/Sun, Fri after 13:00 |
| Unknown location | any | 14:00–21:00 UTC only | — |

## Hard rules

1. NEVER send outside the enforced windows above. Off-hours items stay
   queued and retry automatically on the next 30-min sender cycle.
2. Follow-up cadence: touch 1 → +48h → +96h → stop. Max 3 touches total.
3. If prospect says no / stop / not interested → mark DO_NOT_CONTACT forever.
4. India night = West day: schedule US/UK outreach 19:00–02:00 IST automatically.
   India outreach 10:00–19:00 IST. Agent runs queue 24/7.
5. Check prospect country's public holidays before first touch (web search).
6. Weekend rule: B2B = Tue–Thu only. Sat/Sun only for urgent follow-ups.

## Priority order (risk/reward)

Highest conversion first — spend agent effort in this order:
1. Warm: replied to anything, visited site, downloaded something
2. Hot niche: business with ads running but bad/old website (check FB Ad Library,
   Google Ads Transparency, pixel on site)
3. Referral/warm intro
4. Cold email to verified business email
5. Cold DM (lowest priority — lowest conversion, highest effort)
