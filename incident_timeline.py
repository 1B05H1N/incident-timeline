#!/usr/bin/env python3
"""Build an incident timeline and response metrics from mixed event data.

Normalizes timestamps from many formats, orders events chronologically, finds
the largest gaps, and computes response metrics (time-to-contain, -eradicate,
-recover) from optional phase tags. Emits a Markdown timeline and a metrics
JSON. Standard library only.
"""
import argparse
import csv
import json
import sys
from datetime import datetime, timezone

PHASES = ("detect", "contain", "eradicate", "recover")
STRPTIME_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%d/%b/%Y:%H:%M:%S %z",
    "%b %d %H:%M:%S %Y",
    "%m/%d/%Y %H:%M:%S",
)


def parse_timestamp(value):
    """Parse a timestamp from ISO8601, epoch seconds/ms, or common formats.

    Returns a naive UTC datetime for consistent arithmetic.
    """
    if isinstance(value, (int, float)):
        return _epoch_to_utc(float(value))
    text = str(value).strip()
    if text.replace(".", "", 1).isdigit():
        return _epoch_to_utc(float(text))
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return _to_naive_utc(dt)
    except ValueError:
        pass
    for fmt in STRPTIME_FORMATS:
        try:
            return _to_naive_utc(datetime.strptime(text, fmt))
        except ValueError:
            continue
    raise ValueError("unrecognized timestamp: %r" % value)


def _epoch_to_utc(epoch):
    if epoch > 1e12:  # milliseconds
        epoch /= 1000.0
    return datetime.fromtimestamp(epoch, tz=timezone.utc).replace(tzinfo=None)


def _to_naive_utc(dt):
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def human_duration(seconds):
    seconds = int(seconds)
    if seconds < 0:
        return "-" + human_duration(-seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    parts = []
    if h:
        parts.append("%dh" % h)
    if m:
        parts.append("%dm" % m)
    parts.append("%ds" % s)
    return " ".join(parts)


def build_timeline(rows):
    events = []
    for row in rows:
        dt = parse_timestamp(row.get("timestamp") or row.get("time") or row.get("ts"))
        events.append({
            "dt": dt,
            "timestamp": dt.isoformat(),
            "event": (row.get("event") or row.get("message") or "").strip(),
            "source": (row.get("source") or "").strip(),
            "phase": (row.get("phase") or "").strip().lower(),
        })
    events.sort(key=lambda e: e["dt"])
    return events


def metrics(events):
    if not events:
        return {"count": 0}
    first, last = events[0]["dt"], events[-1]["dt"]
    gaps = []
    for a, b in zip(events, events[1:]):
        gaps.append((b["dt"] - a["dt"]).total_seconds())
    max_gap = max(gaps) if gaps else 0.0

    phase_time = {}
    for phase in PHASES:
        hit = next((e for e in events if e["phase"] == phase), None)
        if hit:
            phase_time[phase] = hit["dt"]

    def delta(a, b):
        if a in phase_time and b in phase_time:
            return (phase_time[b] - phase_time[a]).total_seconds()
        return None

    response = {
        "time_to_contain_s": delta("detect", "contain"),
        "time_to_eradicate_s": delta("detect", "eradicate"),
        "time_to_recover_s": delta("detect", "recover"),
    }
    return {
        "count": len(events),
        "start": first.isoformat(),
        "end": last.isoformat(),
        "total_duration_s": (last - first).total_seconds(),
        "total_duration_human": human_duration((last - first).total_seconds()),
        "max_gap_s": max_gap,
        "max_gap_human": human_duration(max_gap),
        "response": response,
    }


def to_markdown(events, m):
    lines = ["# Incident Timeline", ""]
    if m["count"]:
        lines.append("- **Window:** %s -> %s (%s)" % (m["start"], m["end"], m["total_duration_human"]))
        lines.append("- **Events:** %d, largest gap %s" % (m["count"], m["max_gap_human"]))
        r = m["response"]
        for label, key in (("time to contain", "time_to_contain_s"),
                           ("time to eradicate", "time_to_eradicate_s"),
                           ("time to recover", "time_to_recover_s")):
            if r[key] is not None:
                lines.append("- **%s:** %s" % (label.capitalize(), human_duration(r[key])))
        lines.append("")
    lines.append("| Time (UTC) | Phase | Source | Event |")
    lines.append("|---|---|---|---|")
    for e in events:
        lines.append("| %s | %s | %s | %s |" % (
            e["timestamp"], e["phase"] or "-", e["source"] or "-", e["event"].replace("|", "\\|")))
    return "\n".join(lines) + "\n"


def load_rows(path):
    if path.lower().endswith(".json"):
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data["events"] if isinstance(data, dict) else data
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build an incident timeline and response metrics.")
    parser.add_argument("input", help="events file (.csv or .json)")
    parser.add_argument("--markdown", help="write the Markdown timeline to this file (default: stdout)")
    parser.add_argument("--metrics", help="write metrics JSON to this file")
    args = parser.parse_args(argv)

    events = build_timeline(load_rows(args.input))
    m = metrics(events)
    md = to_markdown(events, m)

    if args.markdown:
        with open(args.markdown, "w", encoding="utf-8") as fh:
            fh.write(md)
    else:
        sys.stdout.write(md)
    if args.metrics:
        with open(args.metrics, "w", encoding="utf-8") as fh:
            json.dump(m, fh, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
