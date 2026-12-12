"""Cycle-12 fresh task set (SPEC §12.12): 10 new quorvex tasks,
none overlapping the main 15, fix-extension 10, or cycle-11 14,
designed under the same rules as cycle 11 — gold spec in the
pack, composition / literal-role errors can still fail — to
measure the cycle-11 extended harness check and the cycle-12
pack gold retention out-of-set (both were fitted/measured
in-set on cycle 11).

- 5 multi aggregation/shape-transform tasks: ranked second
  elements -> seal returning only the sealed list, window last
  elements -> checksum, encode -> dedup characters -> joined
  string, merge -> fold -> bit reading, clamp -> windows.
  Failure modes: per-element calls, pair return instead of one
  element, scalar/collection swaps, prose-named reading
  function, stage-1 function dropped on retry.
- 5 fix tasks: seal pair returned where the tag is named,
  unknown keyword name for rank's key index, discarded
  checksum result, encode alphabet/shift role swap, window
  size passed as a one-element list. Intended solutions are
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


CYCLE12_TASKS = [
    # ---------------- multi aggregation ----------------
    Task(
        "multi3-rank-seal-list", "multi", "solve(records)",
        "Rank the list of records with the quorvex rank function by element index 0 with flip set to False, and return the ranked records.",
        "Extend solve: take the second element of every ranked record as a packet of byte values, seal the packet with a key state primed with seed 31 and 4 rounds, and return only the sealed byte list.",
        lambda records: qv.qv_rank(records, 0, False),
        lambda records: qv.qv_seal(
            [r[1] for r in qv.qv_rank(records, 0, False)],
            qv.qv_prime(31, 4))[0],
        [([[3, 10], [1, 20], [2, 30]],)],
        [([[3, 10], [1, 20], [2, 30]],),
         ([[5, 7], [5, 8], [4, 9]],)],
        ["qv_rank"], ["qv_seal", "qv_prime"],
    ),
    Task(
        "multi3-window-checksum", "multi", "solve(seq)",
        "Cut the sequence seq into quorvex windows of size 2 with a stride of 2, and return the list of windows.",
        "Extend solve: instead of returning the windows, return the quorvex checksum of the last element of every window using 3 rounds and seed 13.",
        lambda seq: qv.qv_window(seq, 2, 2),
        lambda seq: qv.qv_checksum(
            [w[-1] for w in qv.qv_window(seq, 2, 2)], 3, 13),
        [([10, 20, 30, 40, 50],)],
        [([10, 20, 30, 40, 50],), ([7, 7, 9, 1],),
         ([200, 3, 4, 5, 6, 7],)],
        ["qv_window"], ["qv_checksum"],
    ),
    Task(
        "multi3-encode-dedup", "multi", "solve(text)",
        "Encode the text with the quorvex velvet alphabet and a shift of 2, and return the cipher.",
        "Extend solve: instead of returning the cipher, remove duplicate characters from the cipher keeping the first occurrence of each character, and return the resulting characters joined into one string.",
        lambda text: qv.qv_encode(text, "velvet", 2),
        lambda text: "".join(
            qv.qv_dedup(list(qv.qv_encode(text, "velvet", 2)),
                        "first")),
        [("hello world",)],
        [("hello world",), ("abc abc",), ("the fox",)],
        ["qv_encode"], ["qv_dedup"],
    ),
    Task(
        "multi3-merge-fold-read", "multi", "solve(left, right)",
        "Merge the two lists left and right with the quorvex merge function using pivot 7, and return the merged list.",
        "Extend solve: prime a quorvex state with seed 5 and 6 rounds, fold every merged value into the state on the south lane, and return the 10 bit reading of the final state.",
        lambda left, right: qv.qv_merge(left, right, 7),
        lambda left, right: qv.qv_read(
            _fold(qv.qv_merge(left, right, 7), 5, 6, "south"), 10),
        [([1, 2, 3], [4, 5])],
        [([1, 2, 3], [4, 5]), ([9, 8], [7, 6, 5]),
         ([0], [1, 2, 3, 4])],
        ["qv_merge"], ["qv_prime", "qv_fold", "qv_read"],
    ),
    Task(
        "multi3-clamp-window", "multi", "solve(values)",
        "Clamp and snap every value in the list values into the range from 10 to 90 with a snap of 5 using the quorvex clamp and snap function, and return the list of clamped values.",
        "Extend solve: cut the clamped list into quorvex windows of size 3 with a stride of 1, and return the list of windows.",
        lambda values: [qv.qv_clamp_snap(v, 10, 90, 5)
                        for v in values],
        lambda values: qv.qv_window(
            [qv.qv_clamp_snap(v, 10, 90, 5) for v in values], 3, 1),
        [([3, 48, 97, 20],)],
        [([3, 48, 97, 20],), ([-5, 15, 85, 200, 44],),
         ([10, 90, 55],)],
        ["qv_clamp_snap"], ["qv_window"],
    ),
    # ---------------- fix: shape / literal role ----------------
    Task(
        "fix4-seal-pair-return", "fix", "solve(packet)",
        FIX_STAGE1, FIX_STAGE2,
        lambda packet: qv.qv_seal(packet, qv.qv_prime(37, 3))[1],
        lambda packet: qv.qv_seal(packet, qv.qv_prime(37, 3))[1],
        [([4, 5, 6],)],
        [([4, 5, 6],), ([9, 8, 7, 6],), ([1],)],
        [], ["qv_seal", "qv_prime"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(packet):\n"
            "    key = quorvex.qv_prime(37, 3)\n"
            "    tag = quorvex.qv_seal(packet, key)\n"
            "    return tag\n"
        ),
    ),
    Task(
        "fix4-rank-keyword", "fix", "solve(records)",
        FIX_STAGE1, FIX_STAGE2,
        lambda records: qv.qv_rank(records, 1, True),
        lambda records: qv.qv_rank(records, 1, True),
        [([["a", 30], ["b", 10], ["c", 20]],)],
        [([["a", 30], ["b", 10], ["c", 20]],),
         ([["x", 7], ["y", 7], ["z", 1]],)],
        [], ["qv_rank"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(records):\n"
            "    return quorvex.qv_rank(records, index=1, "
            "flip=True)\n"
        ),
    ),
    Task(
        "fix4-checksum-discarded", "fix", "solve(data)",
        FIX_STAGE1, FIX_STAGE2,
        lambda data: qv.qv_checksum(data, 5, 29),
        lambda data: qv.qv_checksum(data, 5, 29),
        [([1, 2, 3],)],
        [([1, 2, 3],), ([255, 0, 128],), ([7, 7, 7, 7],)],
        [], ["qv_checksum"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(data):\n"
            "    quorvex.qv_checksum(data, 5, 29)\n"
            "    return data\n"
        ),
    ),
    Task(
        "fix4-encode-swap", "fix", "solve(text)",
        FIX_STAGE1, FIX_STAGE2,
        lambda text: qv.qv_encode(text, "velvet", 6),
        lambda text: qv.qv_encode(text, "velvet", 6),
        [("hello world",)],
        [("hello world",), ("abc xyz",), ("pack my box",)],
        [], ["qv_encode"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(text):\n"
            "    return quorvex.qv_encode(text, 6, \"velvet\")\n"
        ),
    ),
    Task(
        "fix4-window-list-size", "fix", "solve(seq)",
        FIX_STAGE1, FIX_STAGE2,
        lambda seq: qv.qv_window(seq, 3, 1),
        lambda seq: qv.qv_window(seq, 3, 1),
        [([1, 2, 3, 4, 5],)],
        [([1, 2, 3, 4, 5],), ([7, 8],), (list(range(8)),)],
        [], ["qv_window"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(seq):\n"
            "    return quorvex.qv_window(seq, [3], 1)\n"
        ),
    ),
]
