"""Coding-bench tasks against the fictional quorvex library.

Three categories, five tasks each:

- ``single``: one API function; the stage-1 request names the
  operation in domain words, so an initial pack built from the
  request alone should contain the spec.
- ``multi``: stage 1 builds part of the solution with one API;
  stage 2 extends it with API functions the stage-1 request never
  mentions. The initial pack cannot contain their spec; only a
  checkpoint repack (stage boundary, query from code identifiers +
  the next task item) can supply it.
- ``fix``: broken code plus its real error. The stage-1 request is
  generic ("fix solve"), so an initial pack built from the request
  alone has nothing to anchor on; only an error-checkpoint repack
  (query from the code identifiers + error code) can supply the spec
  that explains the failure.

Reference solutions are the scoring oracle: generated code is run on
the same inputs and compared to the reference output. Inputs are
fixed lists, so scoring is fully deterministic.
"""
import quorvex as qv


class Task:
    def __init__(self, id, category, signature, stage1_request, stage2_request,
                 stage1_ref, final_ref, stage1_inputs, final_inputs,
                 gold_stage1, gold_stage2, broken_code=None):
        self.id = id
        self.category = category
        self.signature = signature
        self.stage1_request = stage1_request
        self.stage2_request = stage2_request
        self.stage1_ref = stage1_ref
        self.final_ref = final_ref
        self.stage1_inputs = stage1_inputs
        self.final_inputs = final_inputs
        self.gold_stage1 = gold_stage1      # API names stage 1 needs
        self.gold_stage2 = gold_stage2      # API names stage 2 adds
        self.broken_code = broken_code


FIX_STAGE2 = "Fix solve so that it passes the tests, using the test result above."
FIX_STAGE1 = "The function solve below is broken. Fix solve so that it passes the tests."

TASKS = [
    # ---------------- single ----------------
    Task(
        "single-encode", "single", "solve(text)",
        "Encode the text with the quorvex cobalt alphabet and a shift of 5, and return the cipher.",
        FIX_STAGE2,
        lambda text: qv.qv_encode(text, "cobalt", 5),
        lambda text: qv.qv_encode(text, "cobalt", 5),
        [("hello world",), ("the quick fox",), ("abc xyz",)],
        [("hello world",), ("the quick fox",), ("abc xyz",), ("pack my box",)],
        ["qv_encode"], [],
    ),
    Task(
        "single-checksum", "single", "solve(data)",
        "Compute the quorvex checksum of the byte list data using 5 rounds and seed 17, and return it.",
        FIX_STAGE2,
        lambda data: qv.qv_checksum(data, 5, 17),
        lambda data: qv.qv_checksum(data, 5, 17),
        [([1, 2, 3],), ([255, 0, 128],)],
        [([1, 2, 3],), ([255, 0, 128],), ([7, 7, 7, 7],), ([],)],
        ["qv_checksum"], [],
    ),
    Task(
        "single-window", "single", "solve(seq)",
        "Cut the sequence seq into quorvex windows of size 3 with a stride of 2, and return the list of windows.",
        FIX_STAGE2,
        lambda seq: qv.qv_window(seq, 3, 2),
        lambda seq: qv.qv_window(seq, 3, 2),
        [([1, 2, 3, 4, 5, 6, 7],)],
        [([1, 2, 3, 4, 5, 6, 7],), ([1, 2],), (list(range(10)),)],
        ["qv_window"], [],
    ),
    Task(
        "single-quantize", "single", "solve(values)",
        "Quantize every value in the list values with the quorvex quantize function using step 10 and bias 3, and return the list of quantized values.",
        FIX_STAGE2,
        lambda values: [qv.qv_quantize(v, 10, 3) for v in values],
        lambda values: [qv.qv_quantize(v, 10, 3) for v in values],
        [([0, 7, 15, 99],)],
        [([0, 7, 15, 99],), ([-4, -15, 26],)],
        ["qv_quantize"], [],
    ),
    Task(
        "single-dedup", "single", "solve(items)",
        "Remove duplicate items from the list items with quorvex deduplication keeping the last occurrence of each item, and return the result.",
        FIX_STAGE2,
        lambda items: qv.qv_dedup(items, "last"),
        lambda items: qv.qv_dedup(items, "last"),
        [([1, 2, 1, 3, 2],)],
        [([1, 2, 1, 3, 2],), (["a", "b", "a"],), ([5, 5, 5],)],
        ["qv_dedup"], [],
    ),
    # ---------------- multi ----------------
    Task(
        "multi-read", "multi", "solve(values)",
        "Prime a quorvex state with seed 99 and 4 rounds, fold every value in the list values into the state on the north lane, and return the final state.",
        "Extend solve: instead of returning the final state, return the 12 bit reading of the final state.",
        lambda values: _fold_all(values),
        lambda values: qv.qv_read(_fold_all(values), 12),
        [([3, 1, 4],), ([9, 9],)],
        [([3, 1, 4],), ([9, 9],), ([5, 2, 8, 1],)],
        ["qv_prime", "qv_fold"], ["qv_read"],
    ),
    Task(
        "multi-checksum", "multi", "solve(text)",
        "Encode the text with the quorvex amber alphabet and a shift of 3, and return the cipher.",
        "Extend solve: instead of returning the cipher, return the quorvex checksum of the cipher byte values using 3 rounds and seed 7.",
        lambda text: qv.qv_encode(text, "amber", 3),
        lambda text: qv.qv_checksum(
            [ord(c) for c in qv.qv_encode(text, "amber", 3)], 3, 7),
        [("hello world",), ("abc",)],
        [("hello world",), ("abc",), ("the fox",)],
        ["qv_encode"], ["qv_checksum"],
    ),
    Task(
        "multi-window", "multi", "solve(left, right)",
        "Merge the two lists left and right with the quorvex merge function using pivot 4, and return the merged list.",
        "Extend solve: remove duplicate items from the merged list keeping the first occurrence, then cut the result into windows of size 2 with a stride of 1, and return the windows.",
        lambda left, right: qv.qv_merge(left, right, 4),
        lambda left, right: qv.qv_window(
            qv.qv_dedup(qv.qv_merge(left, right, 4), "first"), 2, 1),
        [([1, 2, 3], [3, 4]), ([5], [6, 7, 8])],
        [([1, 2, 3], [3, 4]), ([5], [6, 7, 8]), ([1, 1, 2], [2, 3])],
        ["qv_merge"], ["qv_dedup", "qv_window"],
    ),
    Task(
        "multi-clamp", "multi", "solve(values)",
        "Quantize every value in the list values with the quorvex quantize function using step 5 and bias 1, and return the list of quantized values.",
        "Extend solve: after quantizing, clamp and snap every value into the range from 0 to 100 with a snap of 5, and return the final list.",
        lambda values: [qv.qv_quantize(v, 5, 1) for v in values],
        lambda values: [qv.qv_clamp_snap(qv.qv_quantize(v, 5, 1), 0, 100, 5)
                        for v in values],
        [([3, 48, 97],)],
        [([3, 48, 97],), ([-20, 55, 130],), ([0, 100],)],
        ["qv_quantize"], ["qv_clamp_snap"],
    ),
    Task(
        "multi-seal", "multi", "solve(records)",
        "Rank the list of records with the quorvex rank function by element index 1 with flip set to False, and return the ranked records.",
        "Extend solve: take the second element of every ranked record as a packet of byte values, seal the packet with a key state primed with seed 42 and 3 rounds, and return only the tag.",
        lambda records: qv.qv_rank(records, 1, False),
        lambda records: qv.qv_seal(
            [r[1] for r in qv.qv_rank(records, 1, False)],
            qv.qv_prime(42, 3))[1],
        [([["a", 30], ["b", 10], ["c", 20]],)],
        [([["a", 30], ["b", 10], ["c", 20]],),
         ([["x", 7], ["y", 7], ["z", 1]],)],
        ["qv_rank"], ["qv_seal", "qv_prime"],
    ),
    # ---------------- fix ----------------
    Task(
        "fix-fold-order", "fix", "solve(values)",
        FIX_STAGE1, FIX_STAGE2,
        lambda values: _fold_all(values, seed=99, rounds=4),
        lambda values: _fold_all(values, seed=99, rounds=4),
        [([3, 1, 4],)],
        [([3, 1, 4],), ([9, 9],), ([5, 2, 8, 1],)],
        [], ["qv_fold", "qv_prime"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(values):\n"
            "    state = quorvex.qv_prime(99, 4)\n"
            "    for value in values:\n"
            "        state = quorvex.qv_fold(value, state, \"north\")\n"
            "    return state\n"
        ),
    ),
    Task(
        "fix-checksum-order", "fix", "solve(data)",
        FIX_STAGE1, FIX_STAGE2,
        lambda data: qv.qv_checksum(data, 5, 17),
        lambda data: qv.qv_checksum(data, 5, 17),
        [([1, 2, 3],)],
        [([1, 2, 3],), ([255, 0, 128],), ([7, 7, 7, 7],)],
        [], ["qv_checksum"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(data):\n"
            "    return quorvex.qv_checksum(17, data, 5)\n"
        ),
    ),
    Task(
        "fix-encode-case", "fix", "solve(text)",
        FIX_STAGE1, FIX_STAGE2,
        lambda text: qv.qv_encode(text.lower(), "cobalt", 5),
        lambda text: qv.qv_encode(text.lower(), "cobalt", 5),
        [("Hello World",)],
        [("Hello World",), ("ABC xyz",), ("Pack My Box",)],
        [], ["qv_encode"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(text):\n"
            "    return quorvex.qv_encode(text.upper(), \"cobalt\", 5)\n"
        ),
    ),
    Task(
        "fix-seal-order", "fix", "solve(packet)",
        FIX_STAGE1, FIX_STAGE2,
        lambda packet: qv.qv_seal(packet, qv.qv_prime(42, 3))[1],
        lambda packet: qv.qv_seal(packet, qv.qv_prime(42, 3))[1],
        [([1, 2, 3],)],
        [([1, 2, 3],), ([9, 8, 7, 6],)],
        [], ["qv_seal", "qv_prime"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(packet):\n"
            "    key = quorvex.qv_prime(42, 3)\n"
            "    sealed, tag = quorvex.qv_seal(key, packet)\n"
            "    return tag\n"
        ),
    ),
    Task(
        "fix-window-swap", "fix", "solve(seq)",
        FIX_STAGE1, FIX_STAGE2,
        lambda seq: qv.qv_window(seq, 3, 2),
        lambda seq: qv.qv_window(seq, 3, 2),
        [([1, 2, 3, 4, 5, 6, 7],)],
        [([1, 2, 3, 4, 5, 6, 7],), (list(range(10)),)],
        [], ["qv_window"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(seq):\n"
            "    return quorvex.qv_window(seq, 2, 3)\n"
        ),
    ),
]


def _fold_all(values, seed=99, rounds=4):
    state = qv.qv_prime(seed, rounds)
    for value in values:
        state = qv.qv_fold(state, value, "north")
    return state
