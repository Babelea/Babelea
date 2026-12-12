"""Cycle-14 fresh task set (SPEC §12.14): 10 new quorvex tasks,
none overlapping the main 15, fix-extension 10, cycle-11 14, or
cycle-12 10 (compositions and broken-code shapes all new), to
measure the cycle-13 flags (return-element shape, rival name)
and cycle-14 shape-fact retention out-of-set — the flags were
fitted on the cycle-12 residuals they catch, and shape retention
was swept on recorded jobs.

- 5 multi: dedup -> window last elements (list of scalars from
  a list of windows), clamp -> dedup -> checksum, merge -> seal
  returning only the tag, seal -> windows over the sealed list,
  quantize -> fold -> bit reading. Failure modes: element-shape
  swaps, pair-component selection, rival dedup/window names,
  discarded intermediate results, prose-named reading function.
- 5 fix: window stride passed as a list, seal pair's wrong
  component returned as the tag, dedup keep given the rival
  library's "tail" string, discarded fold state in a loop,
  unseal tag/key argument swap. Intended solutions are
  determined by the broken code's constants/names plus the
  pack spec.

Scoring: deterministic execution judge vs the references below.
"""
import quorvex as qv
from coding_tasks import FIX_STAGE1, FIX_STAGE2, Task


def _fold(values, seed, rounds, lane):
    state = qv.qv_prime(seed, rounds)
    for v in values:
        state = qv.qv_fold(state, v, lane)
    return state


CYCLE14_TASKS = [
    # ---------------- multi ----------------
    Task(
        "multi4-dedup-window-last", "multi", "solve(values)",
        "Remove duplicate items from the list values with quorvex deduplication keeping the last occurrence of each item, and return the deduplicated list.",
        "Extend solve: cut the deduplicated list into quorvex windows of size 2 with a stride of 2, and return the list of the last element of every window.",
        lambda values: qv.qv_dedup(values, "last"),
        lambda values: [w[-1] for w in qv.qv_window(
            qv.qv_dedup(values, "last"), 2, 2)],
        [([5, 1, 5, 2, 1, 9],)],
        [([5, 1, 5, 2, 1, 9],), ([7, 7, 7, 3],),
         ([10, 20, 30, 40, 50, 60],)],
        ["qv_dedup"], ["qv_window"],
    ),
    Task(
        "multi4-clamp-dedup-checksum", "multi", "solve(values)",
        "Clamp and snap every value in the list values into the range from 0 to 50 with a snap of 5 using the quorvex clamp and snap function, and return the list of clamped values.",
        "Extend solve: remove duplicate items from the clamped list keeping the first occurrence, then return the quorvex checksum of the deduplicated list using 3 rounds and seed 11.",
        lambda values: [qv.qv_clamp_snap(v, 0, 50, 5)
                        for v in values],
        lambda values: qv.qv_checksum(
            qv.qv_dedup([qv.qv_clamp_snap(v, 0, 50, 5)
                         for v in values], "first"), 3, 11),
        [([3, 48, 97, 20, 48],)],
        [([3, 48, 97, 20, 48],), ([-5, 15, 85, 200, 44],),
         ([10, 10, 10],)],
        ["qv_clamp_snap"], ["qv_dedup", "qv_checksum"],
    ),
    Task(
        "multi4-merge-seal-tag", "multi", "solve(left, right)",
        "Merge the two lists left and right with the quorvex merge function using pivot 3, and return the merged list.",
        "Extend solve: seal the merged list as a packet of byte values with a key state primed with seed 41 and 5 rounds, and return only the integer tag.",
        lambda left, right: qv.qv_merge(left, right, 3),
        lambda left, right: qv.qv_seal(
            qv.qv_merge(left, right, 3), qv.qv_prime(41, 5))[1],
        [([1, 2, 3], [4, 5])],
        [([1, 2, 3], [4, 5]), ([9, 8], [7, 6, 5]),
         ([0], [1, 2, 3, 4])],
        ["qv_merge"], ["qv_seal", "qv_prime"],
    ),
    Task(
        "multi4-seal-window", "multi", "solve(packet)",
        "Seal the packet of byte values with a key state primed with seed 53 and 3 rounds, and return only the sealed byte list.",
        "Extend solve: instead of returning the sealed byte list, cut it into quorvex windows of size 3 with a stride of 2, and return the list of windows.",
        lambda packet: qv.qv_seal(packet, qv.qv_prime(53, 3))[0],
        lambda packet: qv.qv_window(
            qv.qv_seal(packet, qv.qv_prime(53, 3))[0], 3, 2),
        [([4, 5, 6, 7, 8, 9],)],
        [([4, 5, 6, 7, 8, 9],), ([1, 2, 3],),
         ([10, 20, 30, 40, 50, 60, 70],)],
        ["qv_seal", "qv_prime"], ["qv_window"],
    ),
    Task(
        "multi4-quantize-fold-read", "multi", "solve(values)",
        "Quantize every value in the list values with the quorvex quantize function using step 4 and bias 2, and return the list of quantized values.",
        "Extend solve: prime a quorvex state with seed 61 and 2 rounds, fold every quantized value into the state on the west lane, and return the 8 bit reading of the final state.",
        lambda values: [qv.qv_quantize(v, 4, 2) for v in values],
        lambda values: qv.qv_read(
            _fold([qv.qv_quantize(v, 4, 2) for v in values],
                  61, 2, "west"), 8),
        [([3, 9, 14, 22],)],
        [([3, 9, 14, 22],), ([0, 1, 2, 3],),
         ([100, 55, 7],)],
        ["qv_quantize"], ["qv_prime", "qv_fold", "qv_read"],
    ),
    # ---------------- fix ----------------
    Task(
        "fix5-window-stride-list", "fix", "solve(seq)",
        FIX_STAGE1, FIX_STAGE2,
        lambda seq: qv.qv_window(seq, 2, 1),
        lambda seq: qv.qv_window(seq, 2, 1),
        [([1, 2, 3, 4, 5],)],
        [([1, 2, 3, 4, 5],), ([7, 8],), (list(range(8)),)],
        [], ["qv_window"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(seq):\n"
            "    return quorvex.qv_window(seq, 2, [1])\n"
        ),
    ),
    Task(
        "fix5-seal-wrong-component", "fix", "solve(packet)",
        FIX_STAGE1, FIX_STAGE2,
        lambda packet: qv.qv_seal(packet, qv.qv_prime(43, 4))[1],
        lambda packet: qv.qv_seal(packet, qv.qv_prime(43, 4))[1],
        [([4, 5, 6],)],
        [([4, 5, 6],), ([9, 8, 7, 6],), ([1],)],
        [], ["qv_seal", "qv_prime"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(packet):\n"
            "    key = quorvex.qv_prime(43, 4)\n"
            "    tag = quorvex.qv_seal(packet, key)[0]\n"
            "    return tag\n"
        ),
    ),
    Task(
        "fix5-dedup-tail-keep", "fix", "solve(items)",
        FIX_STAGE1, FIX_STAGE2,
        lambda items: qv.qv_dedup(items, "last"),
        lambda items: qv.qv_dedup(items, "last"),
        [([5, 1, 5, 2, 1],)],
        [([5, 1, 5, 2, 1],), ([7, 7, 7],),
         ([3, 1, 4, 1, 5, 9, 2, 6],)],
        [], ["qv_dedup"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(items):\n"
            "    return quorvex.qv_dedup(items, \"tail\")\n"
        ),
    ),
    Task(
        "fix5-fold-discarded", "fix", "solve(values)",
        FIX_STAGE1, FIX_STAGE2,
        lambda values: _fold(values, 71, 4, "east"),
        lambda values: _fold(values, 71, 4, "east"),
        [([1, 2, 3],)],
        [([1, 2, 3],), ([9, 8, 7, 6],), ([0],)],
        [], ["qv_prime", "qv_fold"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(values):\n"
            "    state = quorvex.qv_prime(71, 4)\n"
            "    for value in values:\n"
            "        quorvex.qv_fold(state, value, \"east\")\n"
            "    return state\n"
        ),
    ),
    Task(
        "fix5-unseal-tag-key-swap", "fix", "solve(packet)",
        FIX_STAGE1, FIX_STAGE2,
        lambda packet: qv.qv_unseal(
            *qv.qv_seal(packet, qv.qv_prime(83, 3)),
            qv.qv_prime(83, 3)),
        lambda packet: qv.qv_unseal(
            *qv.qv_seal(packet, qv.qv_prime(83, 3)),
            qv.qv_prime(83, 3)),
        [([4, 5, 6],)],
        [([4, 5, 6],), ([9, 8, 7, 6],), ([1, 2],)],
        [], ["qv_seal", "qv_unseal", "qv_prime"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(packet):\n"
            "    key = quorvex.qv_prime(83, 3)\n"
            "    sealed, tag = quorvex.qv_seal(packet, key)\n"
            "    return quorvex.qv_unseal(sealed, key, tag)\n"
        ),
    ),
]
