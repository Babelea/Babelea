"""Cycle-11 fresh task set (SPEC §12.11): 14 new quorvex tasks,
none overlapping the main 15 or fix-extension 10, designed so the
gold spec is in the pack but composition / literal-role errors can
still fail — the shapes the cycle-9/10 harness ladder claims to
catch, on tasks it was not fitted to.

- 7 multi aggregation/shape-transform tasks: stage 2 needs a
  collection built from every element (window heads -> seal
  packet, ranked third elements -> checksum, dedup -> fold ->
  read, merge -> quantize -> windows, clamp -> seal returning
  only the sealed list, seal -> unseal -> checksum,
  merge -> dedup -> checksum). Failure modes: per-element calls
  returning a list, scalar passed to a collection parameter,
  pair-unpacking / return-shape errors, literal swaps.
- 7 fix tasks: string-enum role swaps (dedup keep/items,
  decode shift/alphabet), a bool/int role swap (rank flip /
  key_index), and shape mismatches (seal of a scalar element,
  per-element checksum list, collection passed to a scalar
  parameter, unseal argument order). Intended solutions are
  determined by the broken code's constants/literals plus the
  pack spec; for the shape tasks the canonical repair is the
  single collection-level call the pack describes.

Scoring: deterministic execution judge vs the references below.
"""
import quorvex as qv
from coding_tasks import FIX_STAGE1, FIX_STAGE2, Task


def _fold(values, seed, rounds, lane):
    state = qv.qv_prime(seed, rounds)
    for v in values:
        state = qv.qv_fold(state, v, lane)
    return state


CYCLE11_TASKS = [
    # ---------------- multi aggregation ----------------
    Task(
        "multi2-window-seal", "multi", "solve(seq)",
        "Cut the sequence seq into quorvex windows of size 3 with a stride of 1, and return the list of windows.",
        "Extend solve: take the first element of every window as a packet of byte values, seal the packet with a key state primed with seed 19 and 4 rounds, and return only the tag.",
        lambda seq: qv.qv_window(seq, 3, 1),
        lambda seq: qv.qv_seal(
            [w[0] for w in qv.qv_window(seq, 3, 1)],
            qv.qv_prime(19, 4))[1],
        [([10, 20, 30, 40, 50],)],
        [([10, 20, 30, 40, 50],), ([7, 7, 9, 1, 2, 3],),
         ([200, 3, 4],)],
        ["qv_window"], ["qv_seal", "qv_prime"],
    ),
    Task(
        "multi2-rank-checksum", "multi", "solve(records)",
        "Rank the list of records with the quorvex rank function by element index 2 with flip set to True, and return the ranked records.",
        "Extend solve: instead of returning the ranked records, return the quorvex checksum of the third element of every ranked record using 5 rounds and seed 11.",
        lambda records: qv.qv_rank(records, 2, True),
        lambda records: qv.qv_checksum(
            [r[2] for r in qv.qv_rank(records, 2, True)], 5, 11),
        [([["a", 1, 30], ["b", 2, 10], ["c", 3, 20]],)],
        [([["a", 1, 30], ["b", 2, 10], ["c", 3, 20]],),
         ([["x", 9, 7], ["y", 8, 7], ["z", 7, 1]],)],
        ["qv_rank"], ["qv_checksum"],
    ),
    Task(
        "multi2-dedup-fold-read", "multi", "solve(values)",
        "Remove duplicate items from the list values with quorvex deduplication keeping the last occurrence of each item, and return the result.",
        "Extend solve: prime a quorvex state with seed 7 and 5 rounds, fold every deduplicated value into the state on the east lane, and return the 16 bit reading of the final state.",
        lambda values: qv.qv_dedup(values, "last"),
        lambda values: qv.qv_read(
            _fold(qv.qv_dedup(values, "last"), 7, 5, "east"), 16),
        [([3, 1, 3, 2, 1],)],
        [([3, 1, 3, 2, 1],), ([9, 9, 4],), ([5, 2, 8, 2, 5],)],
        ["qv_dedup"], ["qv_prime", "qv_fold", "qv_read"],
    ),
    Task(
        "multi2-merge-quantize-window", "multi", "solve(left, right)",
        "Merge the two lists left and right with the quorvex merge function using pivot 5, and return the merged list.",
        "Extend solve: quantize every merged value with the quorvex quantize function using step 10 and bias 3, then cut the quantized list into windows of size 2 with a stride of 2, and return the windows.",
        lambda left, right: qv.qv_merge(left, right, 5),
        lambda left, right: qv.qv_window(
            [qv.qv_quantize(v, 10, 3)
             for v in qv.qv_merge(left, right, 5)], 2, 2),
        [([1, 25, 40], [12, 33])],
        [([1, 25, 40], [12, 33]), ([7, 8, 9, 10], [60, 70]),
         ([0, 99], [50])],
        ["qv_merge"], ["qv_quantize", "qv_window"],
    ),
    Task(
        "multi2-clamp-seal-list", "multi", "solve(values)",
        "Clamp and snap every value in the list values into the range from 0 to 200 with a snap of 10 using the quorvex clamp and snap function, and return the list of clamped values.",
        "Extend solve: seal the clamped list as a packet of byte values with a key state primed with seed 23 and 3 rounds, and return only the sealed byte list.",
        lambda values: [qv.qv_clamp_snap(v, 0, 200, 10)
                        for v in values],
        lambda values: qv.qv_seal(
            [qv.qv_clamp_snap(v, 0, 200, 10) for v in values],
            qv.qv_prime(23, 3))[0],
        [([3, 48, 97],)],
        [([3, 48, 97],), ([-20, 55, 260],), ([0, 200, 199],)],
        ["qv_clamp_snap"], ["qv_seal", "qv_prime"],
    ),
    Task(
        "multi2-seal-unseal-checksum", "multi", "solve(packet)",
        "Seal the packet of byte values with a key state primed with seed 17 and 3 rounds, and return only the sealed byte list.",
        "Extend solve: instead of returning the sealed byte list, unseal the sealed packet with its tag and the same key state, and return the quorvex checksum of the unsealed byte list using 3 rounds and seed 9.",
        lambda packet: qv.qv_seal(packet, qv.qv_prime(17, 3))[0],
        lambda packet: qv.qv_checksum(
            qv.qv_unseal(*qv.qv_seal(packet, qv.qv_prime(17, 3)),
                         qv.qv_prime(17, 3)), 3, 9),
        [([1, 2, 3],)],
        [([1, 2, 3],), ([9, 8, 7, 6],), ([255, 0, 128],)],
        ["qv_seal", "qv_prime"], ["qv_unseal", "qv_checksum"],
    ),
    Task(
        "multi2-merge-dedup-checksum", "multi", "solve(left, right)",
        "Merge the two lists left and right with the quorvex merge function using pivot 6, and return the merged list.",
        "Extend solve: remove duplicate items from the merged list keeping the last occurrence, then return the quorvex checksum of the deduplicated list using 7 rounds and seed 31.",
        lambda left, right: qv.qv_merge(left, right, 6),
        lambda left, right: qv.qv_checksum(
            qv.qv_dedup(qv.qv_merge(left, right, 6), "last"), 7, 31),
        [([1, 2, 3], [3, 4])],
        [([1, 2, 3], [3, 4]), ([5, 5], [6, 7, 8]),
         ([10, 20], [20, 10, 30])],
        ["qv_merge"], ["qv_dedup", "qv_checksum"],
    ),
    # ---------------- fix: literal role swaps / shape ----------------
    Task(
        "fix3-dedup-swap", "fix", "solve(items)",
        FIX_STAGE1, FIX_STAGE2,
        lambda items: qv.qv_dedup(items, "last"),
        lambda items: qv.qv_dedup(items, "last"),
        [([1, 2, 1, 3, 2],)],
        [([1, 2, 1, 3, 2],), (["a", "b", "a"],), ([5, 5, 5],)],
        [], ["qv_dedup"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(items):\n"
            "    return quorvex.qv_dedup(\"last\", items)\n"
        ),
    ),
    Task(
        "fix3-rank-bool-swap", "fix", "solve(records)",
        FIX_STAGE1, FIX_STAGE2,
        lambda records: qv.qv_rank(records, 2, False),
        lambda records: qv.qv_rank(records, 2, False),
        [([["a", 9, 30], ["b", 1, 10], ["c", 5, 20]],)],
        [([["a", 9, 30], ["b", 1, 10], ["c", 5, 20]],),
         ([["x", 3, 7], ["y", 2, 7], ["z", 1, 1]],)],
        [], ["qv_rank"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(records):\n"
            "    return quorvex.qv_rank(records, False, 2)\n"
        ),
    ),
    Task(
        "fix3-decode-swap", "fix", "solve(cipher)",
        FIX_STAGE1, FIX_STAGE2,
        lambda cipher: qv.qv_decode(cipher, "cobalt", 4),
        lambda cipher: qv.qv_decode(cipher, "cobalt", 4),
        [(qv.qv_encode("hello world", "cobalt", 4),)],
        [(qv.qv_encode("hello world", "cobalt", 4),),
         (qv.qv_encode("abc xyz", "cobalt", 4),),
         (qv.qv_encode("pack my box", "cobalt", 4),)],
        [], ["qv_decode"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(cipher):\n"
            "    return quorvex.qv_decode(cipher, 4, \"cobalt\")\n"
        ),
    ),
    Task(
        "fix3-seal-scalar", "fix", "solve(packet)",
        FIX_STAGE1, FIX_STAGE2,
        lambda packet: qv.qv_seal(packet, qv.qv_prime(29, 3))[1],
        lambda packet: qv.qv_seal(packet, qv.qv_prime(29, 3))[1],
        [([4, 5, 6],)],
        [([4, 5, 6],), ([9, 8, 7, 6],), ([1],)],
        [], ["qv_seal", "qv_prime"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(packet):\n"
            "    key = quorvex.qv_prime(29, 3)\n"
            "    sealed, tag = quorvex.qv_seal(packet[0], key)\n"
            "    return tag\n"
        ),
    ),
    Task(
        "fix3-checksum-per-element", "fix", "solve(data)",
        FIX_STAGE1, FIX_STAGE2,
        lambda data: qv.qv_checksum(data, 5, 17),
        lambda data: qv.qv_checksum(data, 5, 17),
        [([1, 2, 3],)],
        [([1, 2, 3],), ([255, 0, 128],), ([7, 7, 7, 7],)],
        [], ["qv_checksum"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(data):\n"
            "    return [quorvex.qv_checksum([b], 5, 17) "
            "for b in data]\n"
        ),
    ),
    Task(
        "fix3-quantize-collection", "fix", "solve(values)",
        FIX_STAGE1, FIX_STAGE2,
        lambda values: [qv.qv_quantize(v, 10, 3) for v in values],
        lambda values: [qv.qv_quantize(v, 10, 3) for v in values],
        [([0, 7, 15, 99],)],
        [([0, 7, 15, 99],), ([-4, -15, 26],)],
        [], ["qv_quantize"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(values):\n"
            "    return quorvex.qv_quantize(values, 10, 3)\n"
        ),
    ),
    Task(
        "fix3-unseal-order", "fix", "solve(packet)",
        FIX_STAGE1, FIX_STAGE2,
        lambda packet: qv.qv_unseal(
            *qv.qv_seal(packet, qv.qv_prime(13, 4)),
            qv.qv_prime(13, 4)),
        lambda packet: qv.qv_unseal(
            *qv.qv_seal(packet, qv.qv_prime(13, 4)),
            qv.qv_prime(13, 4)),
        [([4, 5, 6],)],
        [([4, 5, 6],), ([9, 8, 7, 6],)],
        [], ["qv_seal", "qv_unseal", "qv_prime"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(packet):\n"
            "    key = quorvex.qv_prime(13, 4)\n"
            "    sealed, tag = quorvex.qv_seal(packet, key)\n"
            "    return quorvex.qv_unseal(tag, sealed, key)\n"
        ),
    ),
]
