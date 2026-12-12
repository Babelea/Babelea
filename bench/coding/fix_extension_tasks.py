"""Cycle-8 fix-extension tasks (SPEC §12.8): ten new broken-code
fix tasks in the same quorvex frame, to check whether the
err-repack-fresh advantage measured on the original five fix tasks
(cycles 1-2) generalises or was n=5 noise.

Design rule, same as the original fix category: the intended
solution is fully determined by the broken code's own constants
plus the spec facts a pack supplies (argument order, constraints).
Seven tasks are constant-role swaps (the two numeric constants of
a call exchange roles: seed/rounds, rounds/seed, step/bias,
hi/snap, size/stride, alphabet/shift); three are argument-order
swaps (read, merge, fold lane). Tasks whose intended constant is
not present in the broken code (e.g. keep="first" where "last" is
meant) are deliberately excluded: nothing in the pack or the
broken code determines them, so they would measure guessing, not
evidence use.

Scoring is the bench's deterministic execution judge against the
reference solutions below. These tasks are NOT part of TASKS (the
15-task bench is unchanged); run_fix_extension.py drives them.
"""
import quorvex as qv
from coding_tasks import FIX_STAGE1, FIX_STAGE2, Task, _fold_all


def _seal_tag(packet):
    return qv.qv_seal(packet, qv.qv_prime(42, 3))[1]


FIX_EXTENSION_TASKS = [
    Task(
        "fix2-prime-swap", "fix", "solve(packet)",
        FIX_STAGE1, FIX_STAGE2,
        _seal_tag, _seal_tag,
        [([1, 2, 3],)],
        [([1, 2, 3],), ([9, 8, 7, 6],)],
        [], ["qv_prime", "qv_seal"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(packet):\n"
            "    key = quorvex.qv_prime(3, 42)\n"
            "    sealed, tag = quorvex.qv_seal(packet, key)\n"
            "    return tag\n"
        ),
    ),
    Task(
        "fix2-checksum-swap", "fix", "solve(data)",
        FIX_STAGE1, FIX_STAGE2,
        lambda data: qv.qv_checksum(data, 7, 23),
        lambda data: qv.qv_checksum(data, 7, 23),
        [([1, 2, 3],)],
        [([1, 2, 3],), ([255, 0, 128],), ([7, 7, 7, 7],)],
        [], ["qv_checksum"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(data):\n"
            "    return quorvex.qv_checksum(data, 23, 7)\n"
        ),
    ),
    Task(
        "fix2-checksum-even-seed", "fix", "solve(data)",
        FIX_STAGE1, FIX_STAGE2,
        lambda data: qv.qv_checksum(data, 5, 42),
        lambda data: qv.qv_checksum(data, 5, 42),
        [([1, 2, 3],)],
        [([1, 2, 3],), ([255, 0, 128],), ([7, 7, 7, 7],)],
        [], ["qv_checksum"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(data):\n"
            "    return quorvex.qv_checksum(data, 42, 5)\n"
        ),
    ),
    Task(
        "fix2-quantize-swap", "fix", "solve(values)",
        FIX_STAGE1, FIX_STAGE2,
        lambda values: [qv.qv_quantize(v, 10, 3) for v in values],
        lambda values: [qv.qv_quantize(v, 10, 3) for v in values],
        [([0, 7, 15, 99],)],
        [([0, 7, 15, 99],), ([-4, -15, 26],)],
        [], ["qv_quantize"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(values):\n"
            "    return [quorvex.qv_quantize(v, 3, 10) for v in values]\n"
        ),
    ),
    Task(
        "fix2-clamp-swap", "fix", "solve(values)",
        FIX_STAGE1, FIX_STAGE2,
        lambda values: [qv.qv_clamp_snap(v, 0, 100, 5) for v in values],
        lambda values: [qv.qv_clamp_snap(v, 0, 100, 5) for v in values],
        [([3, 48, 97],)],
        [([3, 48, 97],), ([-20, 55, 130],), ([0, 100],)],
        [], ["qv_clamp_snap"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(values):\n"
            "    return [quorvex.qv_clamp_snap(v, 0, 5, 100) for v in values]\n"
        ),
    ),
    Task(
        "fix2-window-swap", "fix", "solve(seq)",
        FIX_STAGE1, FIX_STAGE2,
        lambda seq: qv.qv_window(seq, 4, 1),
        lambda seq: qv.qv_window(seq, 4, 1),
        [([1, 2, 3, 4, 5, 6, 7],)],
        [([1, 2, 3, 4, 5, 6, 7],), (list(range(10)),)],
        [], ["qv_window"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(seq):\n"
            "    return quorvex.qv_window(seq, 1, 4)\n"
        ),
    ),
    Task(
        "fix2-encode-swap", "fix", "solve(text)",
        FIX_STAGE1, FIX_STAGE2,
        lambda text: qv.qv_encode(text, "velvet", 7),
        lambda text: qv.qv_encode(text, "velvet", 7),
        [("hello world",)],
        [("hello world",), ("abc xyz",), ("pack my box",)],
        [], ["qv_encode"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(text):\n"
            "    return quorvex.qv_encode(text, 7, \"velvet\")\n"
        ),
    ),
    Task(
        "fix2-read-order", "fix", "solve(values)",
        FIX_STAGE1, FIX_STAGE2,
        lambda values: qv.qv_read(_fold_all(values, seed=99, rounds=4), 12),
        lambda values: qv.qv_read(_fold_all(values, seed=99, rounds=4), 12),
        [([3, 1, 4],)],
        [([3, 1, 4],), ([9, 9],), ([5, 2, 8, 1],)],
        [], ["qv_read", "qv_prime", "qv_fold"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(values):\n"
            "    state = quorvex.qv_prime(99, 4)\n"
            "    for value in values:\n"
            "        state = quorvex.qv_fold(state, value, \"north\")\n"
            "    return quorvex.qv_read(12, state)\n"
        ),
    ),
    Task(
        "fix2-merge-swap", "fix", "solve(left, right)",
        FIX_STAGE1, FIX_STAGE2,
        lambda left, right: qv.qv_merge(left, right, 4),
        lambda left, right: qv.qv_merge(left, right, 4),
        [([1, 2, 3], [3, 4])],
        [([1, 2, 3], [3, 4]), ([5], [6, 7, 8]), ([1, 1, 2], [2, 3])],
        [], ["qv_merge"],
        broken_code=(
            "import quorvex\n\n"
            "def solve(left, right):\n"
            "    return quorvex.qv_merge(right, left, 4)\n"
        ),
    ),
    Task(
        "fix2-fold-lane-swap", "fix", "solve(values)",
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
            "        state = quorvex.qv_fold(state, \"north\", value)\n"
            "    return state\n"
        ),
    ),
]
