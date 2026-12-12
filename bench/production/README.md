# Production library — batch 1 (Wikidata)

Measured 2026-12-10. Specification and full results: SPEC.md §11.

- `../../tools/wikidata_fetch.py` — selection (QLever SPARQL, sitelink
  count desc), fetch (official wbgetentities API), conversion to
  atomic statements. Rerun: `python3 tools/wikidata_fetch.py
  --selection-limit 1200 --outdir bench/production`
- `manifest.json` — batch parameters and per-stage counts.
- `statements.txt` — 6,043 atomic statements (one per line), the
  ingest input.
- `entities.jsonl.gz` — raw fetched entities (provenance, 1,200 items).
- `queries.txt` — 8 sample queries used for the pack checks.
- `ingest_output.txt` — output of `cargo run --release --example
  production_ingest -- bench/production/statements.txt
  bench/production/queries.txt`: ingest metrics and sample packs.
