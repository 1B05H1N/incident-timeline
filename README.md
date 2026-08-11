# incident-timeline

[![CI](https://github.com/1B05H1N/incident-timeline/actions/workflows/ci.yml/badge.svg)](https://github.com/1B05H1N/incident-timeline/actions/workflows/ci.yml)

Build an incident timeline and response metrics from mixed event data.
Normalizes timestamps from many formats, orders events, finds the largest gaps,
and computes time-to-contain / -eradicate / -recover from optional phase tags.
Emits a Markdown timeline and a metrics JSON. Pure Python standard library, no
dependencies.

> **Goal:** turn a pile of timestamped notes and alerts into a clean,
> shareable timeline and the response metrics leadership actually asks for.

## What it does

- Parses timestamps from ISO8601 (incl. `Z`), epoch seconds/ms, and common log formats - normalized to UTC
- Orders events chronologically and computes total duration and largest gap
- Reads optional `phase` tags (`detect`, `contain`, `eradicate`, `recover`) to derive response times
- Outputs a Markdown timeline table and a metrics JSON

## Files

- `incident_timeline.py` - CLI and timeline engine
- `sample-events.csv` - example incident events
- `test_incident_timeline.py` - unit tests

## Input columns / keys

`timestamp` (required), `event`, `source`, `phase`.

## Usage

```bash
python3 incident_timeline.py sample-events.csv
python3 incident_timeline.py events.json --markdown timeline.md --metrics metrics.json
```

## Test

```bash
python3 -m unittest -v
```

## Disclaimer

This repository reflects personal study and practice; the sample events are
synthetic. Response metrics are only as good as your phase tags. Provided as-is.

## License

MIT. See [LICENSE](LICENSE).
