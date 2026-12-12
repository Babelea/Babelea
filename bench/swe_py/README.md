# Python SWE localization bench (cycle 22, SPEC §12.22; mentions facts cycle 25, §12.25)

Python AST relation facts (`tools/py_atomize.py`, stdlib `ast`)
vs raw BM25 at equal o200k evidence budgets, pack-level only, no
reader calls. No SWE-bench material (gold patches, test patches,
or issue text) is read anywhere in this bench.

## Corpora

- Main: the Python 3.12 stdlib `email` package (PSF license,
  structure only), 29 files, 10,333 lines, 723 symbols, 4,049 (3,334 + 715 mentions, §12.25)
  facts. Not a SWE-bench repository. The stdlib test suite is not
  installed on this machine, so the corpus has no test files and
  mints no test-covers facts; that family is covered by the
  atomizer unit tests (`tools/test_py_atomize.py`).
- Validation (`http/`): the stdlib `http` package, 5 files,
  5,851 lines, 313 symbols, 1,924 facts (1,611 + 313 mentions), 32 graph-generated tasks
  (`gen_validation.py`, Random(22)) — configuration validation,
  not issue realism; a caller task's gold edge exists in the fact
  set by construction, so absolute recall is inflated for the
  fact representation.

## Tasks

`tasks.tsv` (authored in `make_tasks.py`, which also validates
them): 48 issue descriptions against the main corpus, gold file
+ qualified symbol. Categories: symptom 24 (names neither gold
symbol nor file), named 12 (names the symbol, dotted or bare as
Python issues do), caller 12 (names a caller, gold is the
callee; every caller edge exists in the conservative
`--no-unique-method` edge set, so caller recall is not inflated
by the unique-method fallback). Author and fact-writer are the
same agent, so vocabulary overlap with purpose facts is a real
bias — the nodoc ablation bounds it.

## Conditions

- `bm25-units`: BM25 (k1=1.5, b=0.75) over file-prefixed code
  units (function/method source; class header + docstring),
  greedy to budget.
- `bm25-facts`: BM25 over the AST fact statements themselves
  (title-prefixed) — isolates representation from packing.
- `babelea`: production pipeline, default `PackConfig`;
  `-code`: `code::code_pack_config` (adopted §12.21); `-nosat`:
  saturation off, floors on.
- Ablations: `-nobridge`, `-code-nobridge`, `-notitle`,
  `-nodoc` / `-nodoc-code`, `-nocalls` / `-nocalls-code`.

Metric: gold file / gold qualified symbol present in the packed
evidence text, budgets 250/500/1000 o200k tokens.

## Recipe

```sh
REL=$(cd /usr/lib/python3.12 && find email -name '*.py' | sort)
python3 tools/py_atomize.py /usr/lib/python3.12 bench/swe_py $REL
python3 bench/swe_py/make_tasks.py   # needs /tmp/pyatom_base edges
export PATH=$HOME/.cargo/bin:$PATH
cargo run --release --example swe_py_export -- \
  bench/swe_py/facts.tsv bench/swe_py/tasks.tsv bench/swe_py/packs.jsonl
bench/external/.venv/bin/python bench/swe_py/score.py

# validation corpus
REL=$(cd /usr/lib/python3.12 && find http -name '*.py' | sort)
python3 tools/py_atomize.py /usr/lib/python3.12 bench/swe_py/http $REL
python3 bench/swe_py/gen_validation.py bench/swe_py/http
cargo run --release --example swe_py_export -- \
  bench/swe_py/http/facts.tsv bench/swe_py/http/tasks.tsv \
  bench/swe_py/http/packs.jsonl
bench/external/.venv/bin/python bench/swe_py/score.py bench/swe_py/http
```

Atomizer unit tests: `python3 tools/test_py_atomize.py` (12 tests).
`--no-mentions` reproduces the cycle-22 fact set exactly
(mentions are appended last; the old facts are a prefix).
