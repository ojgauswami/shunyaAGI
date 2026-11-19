"""
Outreach drafter — reads enriched hot leads, writes personalized
first-touch messages via Groq, saves to leads/drafts.md AND sends
them to Telegram for boss approval.

Usage: python draft_outreach.py [max_leads]
"""
import json, re, sys, time, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEADS = ROOT / "leads"
ENV = {}
ENV_FILE = ROOT / ".env"
if ENV_FILE.exists():
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1); ENV[k.strip()] = v.strip()
import os
for k in ("GROQ_API_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_USER_ID",
          "CF_TOKEN", "CF_ACCOUNT_ID", "CF_KV_ID"):
    if os.environ.get(k):
        ENV[k] = os.environ[k]

CF_API = (f"https://api.cloudflare.com/client/v4/accounts/"
          f"{ENV.get('CF_ACCOUNT_ID','')}/storage/kv/namespaces/"
          f"{ENV.get('CF_KV_ID','')}")

def kv_get(key):
    if not (ENV.get("CF_TOKEN") and ENV.get("CF_ACCOUNT_ID")
            and ENV.get("CF_KV_ID")):
        return None
    try:
        req = urllib.request.Request(
            f"{CF_API}/values/{urllib.parse.quote(key, safe='')}",
            headers={"Authorization": f"Bearer {ENV['CF_TOKEN']}"})
        return urllib.request.urlopen(req, timeout=20).read().decode()
    except Exception:
        return None


def council_strategy():
    """Council->pipeline wire: agents' deliberated decision steers
    drafting angle/priority. Only used if fresh (<72h)."""
    raw = kv_get("strategy")
    if not raw:
        return ""
    try:
        s = json.loads(raw)
        at = s.get("at", "")
        # freshness: ISO 'YYYY-MM-DDTHH:MM' — reject if >72h old
        try:
            from datetime import datetime, timezone, timedelta
            ts = datetime.fromisoformat(at).replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) - ts > timedelta(hours=72):
                return ""
        except Exception:
            pass
        dec = (s.get("decision") or "")[:400]
        return (f"COUNCIL STRATEGY (agent council decided — align angle "
                f"and emphasis): {dec}\n") if dec else ""
    except Exception:
        return ""


def kv_put(key, obj):
    """Best-effort KV write so card buttons work immediately —
    no dependence on a separate push step or state-commit timing."""
    if not (ENV.get("CF_TOKEN") and ENV.get("CF_ACCOUNT_ID")
            and ENV.get("CF_KV_ID")):
        return
    try:
        req = urllib.request.Request(
            f"{CF_API}/values/{urllib.parse.quote(key, safe='')}",
            method="PUT", data=json.dumps(obj).encode(),
            headers={"Authorization": f"Bearer {ENV['CF_TOKEN']}",
                     "Content-Type": "text/plain"})
        urllib.request.urlopen(req, timeout=20).read()
    except Exception as e:
        print("kv_put fail", key, e)

GROQ = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"
TG = f"https://api.telegram.org/bot{ENV['TELEGRAM_BOT_TOKEN']}"
CHAT = int(ENV["TELEGRAM_USER_ID"])
UA = {"User-Agent": "Mozilla/5.0"}

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mockup_site import make_preview, WORKER as PREVIEW_BASE

def groq(prompt, max_tokens=600):
    body = json.dumps({"model": MODEL, "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": prompt}],
        "temperature": 0.8, "max_tokens": 3000,
        "reasoning_effort": "low"}).encode()
    req = urllib.request.Request(GROQ, data=body, headers={
        "Authorization": f"Bearer {ENV['GROQ_API_KEY']}",
        "Content-Type": "application/json", **UA})
    return json.loads(urllib.request.urlopen(req, timeout=60).read()
                      )["choices"][0]["message"]["content"]

def tg_send(text):
    data = urllib.parse.urlencode({"chat_id": CHAT, "text": text[:4000]}).encode()
    urllib.request.urlopen(urllib.request.Request(TG + "/sendMessage",
                          data=data, headers=UA), timeout=30)

SYSTEM = """You write cold outreach for a small web studio (Ahmedabad, India)
targeting US/UK/EU local businesses. Two pitch types:

A) HAS BAD WEBSITE: open with ONE specific site problem (not mobile-friendly,
   no booking path, outdated). Cost = lost customers. Offer the rescue
   package (region pricing applies — see REGION note), pay only when live,
   plus a small yearly care/maintenance plan for updates and changes.

B) NO WEBSITE: open with the fact they have NO website — they rely on
   Google Business/Instagram only, so they miss all Google search traffic.
   Cost = invisible to thousands of searches. Offer: a clean one-page site
   + Google-friendly setup (region pricing), pay only when live,
   plus a small yearly care/maintenance plan.

Rules for both:
- Max 90 words. Plain text, no markdown, max 1 emoji.
- ONE specific observation, loss-framed cost, risk-reversed offer, one CTA.
- The CTA is a CONSULTATIVE QUESTION, not a command. End by asking
  their opinion — e.g. "Don't you think seeing a quick preview would
  make it easier to decide?" or "Would a demo of your site be useful?"
  This makes them feel like the expert choosing, not a buyer being
  sold to — it lifts reply rates. Vary the phrasing every time, never
  reuse the same question. Never send links or previews unprompted.
- A short P.S. line after the signature is allowed and encouraged —
  one curious question or a small honest detail (e.g. "P.S. I build
  these in about a week, so there's no long wait either way.")
- Sign as "Om Puri" (Shunya InfoTech). Always end with contact line:
  "WhatsApp +91 93135 54995" and "ojgauswami@zohomail.com" on separate
  short lines so prospects can reach on their preferred channel.
  Human founder tone, never salesy, never lie, no fake familiarity.

ANTI-SPAM / ANTI-AI-DETECTION (critical - inbox + must read 100% human):
- NEVER include links, URLs, or email addresses other than sign-off.
- NEVER use: "free", "guarantee", "act now", "limited time", "cheap",
  ALL CAPS words, multiple exclamation marks, emoji anywhere.
- NO markdown: no asterisks, no bullets, no bold, no dashes as list
  markers. Plain sentences only - like a real person typed it.
- Vary openings and sentence rhythm per lead - avoid template feel.
- Sound like a busy founder writing personally: short natural sentences,
  contractions ok (I'm, don't, you're), zero sales jargon.
- Subject line: plain and specific, e.g. "Question about {business} website"
  - never clickbait, never "opportunity", never their name + promo.
- No attachments, no HTML, no images. Plain text only.
- Read it back mentally: if it looks templated or AI-written, rewrite."""

def main(max_leads=10):
    files = sorted(LEADS.glob("enriched/*.jsonl"))
    if not files:
        print("No enriched leads yet. Run research_lead.py first.")
        return
    hot = []
    for fp in files:
        for line in fp.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            r["_src"] = fp.stem.lower()  # e.g. osm_ahmedabad__gujarat__india
            has_contact = (r.get("email") or r.get("phone")
                           or r.get("facebook") or r.get("instagram"))
            if r.get("score", 0) >= 4 and has_contact:
                hot.append(r)
    hot.sort(key=lambda x: (0 if not x.get("website") else 1, -x["score"]))
    # skip leads already drafted in previous runs (save Groq calls too)
    # NOTE: filter BEFORE truncating, else drafted leads eat the quota
    dp = ROOT / "state" / "drafted.json"
    done = set(json.loads(dp.read_text()) if dp.exists() else [])
    hot = [r for r in hot
           if f"{(r.get('name') or '').lower()}|{r.get('address','')}"
           not in done]
    hot = hot[:max_leads]
    strat_note = council_strategy()
    if strat_note:
        print("council strategy loaded -> steering drafts")
    print(f"{len(hot)} hot leads -> drafting (no-website first)...")
    drafts = []
    for r in hot:
        pitch = ("NO WEBSITE — pitch type B" if not r.get("website")
                 else f"WEBSITE PROBLEMS: {'; '.join(r['findings'][:3])}")
        # India leads get INR pricing + WhatsApp-friendly angle
        is_india = ("india" in (r.get("_src") or "")
                    or "ahmedabad" in (r.get("_src") or "")
                    or "gandhinagar" in (r.get("_src") or "")
                    or "delhi" in (r.get("_src") or "")
                    or "mumbai" in (r.get("_src") or "")
                    or "+91" in (r.get("phone") or "")
                    or "india" in (r.get("address") or "").lower()
                    or r.get("address", "").strip().startswith(
                        ("Ahmedabad", "Delhi", "Mumbai", "Bangalore",
                         "Bengaluru", "Pune", "Chennai", "Hyderabad",
                         "Kolkata", "Gurgaon", "Gurugram", "Noida")))
        region_note = ("REGION: INDIA — pricing structure: ₹15,000 one-time "
                       "website setup + ₹3,000/year maintenance plan "
                       "(updates, backups, small changes). Frame it as "
                       "'setup + care plan' so they see ongoing value, not "
                       "just a one-time cost. Write the message in ENGLISH "
                       "ONLY — clean, simple, professional. Mention "
                       "WhatsApp as the easy contact channel. The boss "
                       "can request Gujarati/Hindi translation separately "
                       "via button — do NOT include translations in "
                       "the message itself."
                       if is_india else
                       "REGION: international — quote USD $197 setup + "
                       "$500/year maintenance plan.")
        prompt = (f"Business: {r['name']}\nCategory: {r['category']}\n"
                  f"Location: {r['address']}\nSite: {r.get('website') or 'NONE'}\n"
                  f"Facebook: {r.get('facebook','')} | Instagram: {r.get('instagram','')}\n"
                  f"{pitch}\n{region_note}\n{strat_note}"
                  f"Rating: {r.get('rating','')} | "
                  f"Email: {r.get('email','')} | Phone: {r.get('phone','')}\n\n"
                  f"Write the first-touch message.")
        try:
            msg = groq(prompt)
            if msg.startswith("[draft failed"):
                print(f"  skipped (draft failed): {r['name']}")
                continue
        except Exception as e:
            print(f"  skipped (draft error): {r['name']} {e}")
            continue
        drafts.append({"lead": r, "message": msg})
        print(f"  drafted: {r['name']}")
        time.sleep(0.5)
    # save all
    out = LEADS / "drafts.json"
    out.write_text(json.dumps(drafts, indent=2, ensure_ascii=False),
                   encoding="utf-8")

    state_dir = ROOT / "state"; state_dir.mkdir(exist_ok=True)
    emailed_path = state_dir / "emailed.json"
    emailed = set(json.loads(emailed_path.read_text())
                  if emailed_path.exists() else [])
    dnc_path = state_dir / "do_not_contact.json"
    dnc = set(json.loads(dnc_path.read_text())
              if dnc_path.exists() else [])

    pend_path = state_dir / "drafts.json"
    pend = json.loads(pend_path.read_text()) if pend_path.exists() else {}
    # prune pending drafts older than 7 days (never actioned)
    # did format: pipe_<epoch>_<i> — parse epoch from key
    cutoff = time.time() - 7 * 86400
    def _age(k):
        try:
            return int(str(k).split("_")[1])
        except Exception:
            return time.time()
    pend = {k: v for k, v in pend.items() if _age(k) > cutoff} if pend else {}
    auto_path = state_dir / "auto_outbox.json"
    auto_out = json.loads(auto_path.read_text()) if auto_path.exists() else []
    mc_path = state_dir / "manual_channels.json"
    mc_done = set(json.loads(mc_path.read_text()) if mc_path.exists() else [])
    drafted_path = state_dir / "drafted.json"
    drafted = set(json.loads(drafted_path.read_text())
                  if drafted_path.exists() else [])

    # prune auto_outbox — keep only recent entries (max 200)
    auto_out = auto_out[-200:]

    auto_count = 0
    manual_cards = []
    for i, d in enumerate(drafts):
        r = d["lead"]
        dkey = f"{(r.get('name') or '').lower()}|{r.get('address','')}"
        if dkey in drafted:
            continue  # already drafted in a previous run
        drafted.add(dkey)
        email = (r.get("email") or "").strip().lower()
        has_site = bool(r.get("website")) and not r.get("social_only")
        valid_email = bool(re.match(r"^[\w.+-]+@[\w-]+\.[\w.]+$", email))
        already = email in emailed or email in dnc

        # RULE: valid email + not contacted -> AUTO queue (FULL AUTO mode —
        #       boss opted out of manual approval for ALL email outreach)
        #       no email -> manual Telegram channel card
        is_auto = valid_email and not already

        did = f"pipe_{int(time.time())}_{i}"
        # differentiator: live homepage preview for EVERY lead
        pv_path = make_preview(r)
        preview_url = (PREVIEW_BASE + pv_path) if pv_path else ""
        if is_auto:
            auto_out.append({
                "to": email, "body": d["message"], "auto": True,
                "stage": "queued",   # lead state machine: queued->sent->replied
                "lead": {"name": r.get("name"), "category": r.get("category"),
                         "website": r.get("website", ""), "address": r.get("address"),
                         "_src": r.get("_src", "")},
                "queued_at": time.time()})
            emailed.add(email)
            auto_count += 1
            pend[did] = {
                "meta": f"auto email target={email}",
                "body": d["message"], "chat": CHAT, "to": email,
                "auto": True,   # already queued — not a pending approval
                "preview": preview_url,
                "lead": {"name": r.get("name"), "category": r.get("category"),
                         "website": r.get("website", ""), "address": r.get("address"),
                         "_src": r.get("_src", "")}}
            manual_cards.append((i, d, did, "auto"))
        elif valid_email:
            # has a real website -> boss approval required
            pend[did] = {
                "meta": f"email target={email}",
                "body": d["message"], "chat": CHAT,
                "preview": preview_url,
                "to": email,
                "lead": {"name": r.get("name"), "category": r.get("category"),
                         "website": r.get("website"), "address": r.get("address"),
                         "_src": r.get("_src", "")},
            }
            manual_cards.append((i, d, did, "email"))
        else:
            # no email — channel card with 1-tap deep link
            channel = ("WhatsApp" if r.get("phone") else
                       "Messenger" if r.get("facebook") else
                       "Instagram DM" if r.get("instagram") else None)
            key = f"{r.get('name')}|{r.get('address')}"
            if channel and key not in mc_done:
                mc_done.add(key)
                digits = re.sub(r"\D", "", r.get("phone") or "")
                if digits.startswith("0"):
                    digits = "91" + digits[1:]
                elif len(digits) == 10:
                    digits = "91" + digits
                wa_msg = d["message"]
                if preview_url:
                    # don't auto-send the preview — ask their opinion
                    # instead (consultative close lifts replies);
                    # link stays in Details card if boss wants it
                    wa_msg += ("\n\nWould you be open to seeing a "
                               "quick preview of what your site could "
                               "look like? Happy to put one together.")
                wa_url = ("https://wa.me/" + digits + "?text="
                          + urllib.parse.quote(wa_msg)) \
                    if channel == "WhatsApp" and digits else ""
                pend[did] = {
                    "meta": f"channel={channel} target="
                            f"{r.get('phone') or r.get('facebook') or r.get('instagram')}",
                    "body": d["message"], "chat": CHAT, "to": "",
                    "preview": preview_url,
                    "channel": channel, "wa_url": wa_url,
                    "lead": {"name": r.get("name"), "category": r.get("category"),
                             "website": r.get("website"), "address": r.get("address"),
                             "_src": r.get("_src", "")},
                }
                manual_cards.append((i, d, did, channel.lower().split()[0]))

    pend_path.write_text(json.dumps(pend))
    auto_path.write_text(json.dumps(auto_out))
    emailed_path.write_text(json.dumps(sorted(emailed)))
    mc_path.write_text(json.dumps(sorted(mc_done)))
    drafted_path.write_text(json.dumps(sorted(drafted)))

    for i, d, did, kind in manual_cards:
        r = d["lead"]
        item = pend.get(did) or {}
        email = (r.get("email") or "").strip()
        # compact card: name + location + contact, details via button
        head = "\n".join([
            f"{r.get('name','?')}",
            f"{r.get('category','')} · {r.get('address','')}",
            f"Site: {r.get('website') or 'NONE'} · "
            f"{email or r.get('phone') or r.get('facebook') or ''}"])
        rows = []
        if kind == "whatsapp" and item.get("wa_url"):
            rows.append([{"text": "💬 WhatsApp", "url": item["wa_url"]}])
        if kind == "email":
            rows.append([
                {"text": "✅ Approve", "callback_data": f"ap:{did}"},
                {"text": "❌ Skip", "callback_data": f"sk:{did}"}])
        elif kind in ("whatsapp", "messenger", "instagram"):
            rows.append([{"text": "❌ Skip", "callback_data": f"sk:{did}"}])
        rows.append([
            {"text": "📋 Details", "callback_data": f"dt:{did}"},
            {"text": "🌐 Translate", "callback_data": f"tr:{did}"}])
        data = {"chat_id": CHAT, "text": head[:4000],
                "reply_markup": json.dumps({"inline_keyboard": rows})}
        try:
            urllib.request.urlopen(urllib.request.Request(
                TG + "/sendMessage",
                data=urllib.parse.urlencode(data).encode(), headers=UA), timeout=30)
            kv_put(f"draft:{did}", item)   # back the buttons NOW
            time.sleep(0.4)
        except Exception as e:
            print("tg send fail:", e)

    n_appr = sum(1 for c in manual_cards if c[3] == "email")
    n_chan = sum(1 for c in manual_cards if c[3] not in ("auto", "email"))
    print(f"Done: {auto_count} auto-queued | {n_appr} await approval "
          f"| {n_chan} channel cards | {len(manual_cards)} total cards.")

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
