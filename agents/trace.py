"""
Shared tracer — harness "feedback" pillar (video 1).
Every agent appends JSONL events to state/traces.jsonl, which is
committed to git by workflows -> a permanent, queryable run trace of
who did what, when, and with what result. Dashboard/agents can read it.

Usage:  from trace import trace
        trace("sender", "sent", to="x@y.com", score=87)
"""
import json, time
from pathlib import Path

TRACES = Path(__file__).resolve().parent.parent / "state" / "traces.jsonl"
MAX_BYTES = 2_000_000  # rotate-ish: keep file bounded


def trace(agent, event, **kw):
    try:
        TRACES.parent.mkdir(exist_ok=True)
        if TRACES.exists() and TRACES.stat().st_size > MAX_BYTES:
            lines = TRACES.read_text(encoding="utf-8",
                                     errors="replace").splitlines()
            TRACES.write_text("\n".join(lines[-5000:]) + "\n",
                              encoding="utf-8")
        rec = {"ts": round(time.time(), 1), "agent": agent,
               "event": event}
        rec.update({k: v for k, v in kw.items() if v is not None})
        with TRACES.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False,
                               default=str) + "\n")
    except Exception:
        pass  # tracing must never break the agent
