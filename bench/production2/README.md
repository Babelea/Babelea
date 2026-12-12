# Production library — patch wikidata-batch-002

Top 5,000 Wikidata entities by sitelink count (sitelinks 935–150),
fetched with the property-filtered SPARQL route
(`tools/wikidata_fetch.py --route sparql`) in five rank bands of
1,000 (`band<offset>/` holds each band's own manifest, statements,
and raw statement rows). `statements.txt` is the concatenation of
the band statement files; `manifest.json` aggregates the bands.

This patch **replaces** `wikidata-batch-001` (SPEC §11 patch
model): `patch_output.txt` records the replacement measurement
(old patch ingested, new patch ingested, old patch removed by
batch id; the patched store matches a fresh batch-002 store on
every count). `ingest_output.txt` is the plain ingest measurement
of this patch alone; `gate_output.txt` is the relevance-gate
calibration on this patch's store. `queries.txt` is the same
sample query set as batch 1.

`aliases.jsonl` is the cross-lingual sidecar (SPEC §11.7): one
JSON array per `statements.txt` line, holding the Japanese alias
registrations for that statement — `[entity surface, Japanese
label/alias/article title]` pairs and `[property id, Japanese
property label]` pairs (252,175 pairs in total; each band dir
carries its own sidecar and the top-level file is their
concatenation, aligned with the concatenated statements).
Ingest it with the statements (`production_ingest` takes it as
the fourth argument; `production_bilingual` measures the effect:
Japanese relevant queries pack gold 0/11 without it, 9/11 with
it — `bilingual_output.txt`).
