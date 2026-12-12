# Production library — patch wikidata-batch-003

Top 5,000 Wikidata entities by sitelink count (sitelinks 935–150),
fetched with the property-filtered SPARQL route
(`tools/wikidata_fetch.py --route sparql`) in five rank bands of
1,000 (`band<offset>/` holds each band's own manifest, statements,
and raw statement rows). `statements.txt` is the concatenation of
the band statement files; `manifest.json` aggregates the bands.

New in this patch (SPEC §11.6): temporal qualifiers (P580 start /
P582 end / P585 point in time) of entity-valued claims are placed
mechanically as a trailing validity clause on the statement —
e.g. "The capital of France is Paris (from 1789-10-05)." — which
ingest resolves into the fact's validity interval. 2,598 of
20,113 statements carry a clause; 4,114 of 4,488 temporal
qualifier values are placed (91.7%).

This patch **replaces** `wikidata-batch-002` (SPEC §11 patch
model): `patch_output.txt` records the replacement measurement
(old patch ingested, new patch ingested, old patch removed by
batch id; the patched store matches a fresh batch-003 store on
every count). `ingest_output.txt` is the plain ingest measurement
of this patch alone; `gate_output.txt` is the relevance-gate
calibration on this patch's store. `queries.txt` is the same
sample query set as batches 1–2.

The band directories for ranks 1,000–5,000 also carry an
`aliases.jsonl` sidecar from a parallel Japanese-alias workstream
(SPEC §11.7); it does not affect the statements or any count here.

`aliases.jsonl` (cycle 3, SPEC §11.7): the Japanese alias sidecar
for this patch, derived from batch 2's sidecar by deleting the one
statement batch 3 dropped ("Boris Johnson's occupation is
writer.", band4000) — batch-3 statements are otherwise batch-2
statements plus validity clauses, verified line by line, so the
sidecar stays aligned 1:1 (20,113 lines).
