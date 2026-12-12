"""quorvex — a fictional library invented for the Babelea coding bench.

It does not exist outside this bench. The reader model cannot know
its API from pretraining; the only way to call it correctly is to
read the spec facts a pack supplies. This module is the harness-side
implementation the generated code runs against; it is never shown to
the reader. The spec facts in spec_facts.txt describe exactly this
behaviour (signatures, argument order, constraints, error codes).
"""

_MASK = 0xFFFFFFFF
_MARKER = 0x51 << 40          # primed-state marker, high bits
_ROUNDS_SHIFT = 36            # rounds stored in bits 36..39
_VALUE_MASK = (1 << 36) - 1


class QuorvexError(Exception):
    """Raised for every quorvex contract violation; message starts
    with a stable ZV-xxx code the spec facts document."""


def _mix(x):
    x &= _MASK
    x ^= x >> 16
    x = (x * 2246822519) & _MASK
    x ^= x >> 13
    x = (x * 3266489917) & _MASK
    x ^= x >> 16
    return x


def _check_state(state):
    if not isinstance(state, int) or (state & (_MARKER | (0xF << _ROUNDS_SHIFT))) >> 40 != 0x51:
        raise QuorvexError("ZV-209 unprimed state: call qv_prime first")
    return (state >> _ROUNDS_SHIFT) & 0xF, state & _VALUE_MASK


def qv_prime(seed, rounds):
    if not isinstance(rounds, int) or not 1 <= rounds <= 9:
        raise QuorvexError("ZV-101 rounds must be between 1 and 9")
    s = _mix((seed & _MASK) ^ 0x9E3779B9)
    for i in range(rounds):
        s = _mix(s + i * 97)
    return _MARKER | (rounds << _ROUNDS_SHIFT) | (s & _VALUE_MASK)


_LANES = {"north": 11, "east": 23, "south": 37, "west": 53}


def qv_fold(state, value, lane):
    rounds, val = _check_state(state)
    if lane not in _LANES:
        raise QuorvexError("ZV-114 lane must be north, east, south or west")
    new = _mix(val ^ ((value & _MASK) * 2654435761 & _MASK) ^ _LANES[lane])
    return _MARKER | (rounds << _ROUNDS_SHIFT) | (new & _VALUE_MASK)


def qv_read(state, width):
    _, val = _check_state(state)
    if not isinstance(width, int) or not 4 <= width <= 24:
        raise QuorvexError("ZV-120 width must be between 4 and 24")
    return _mix(val) % (1 << width)


_ALPHABETS = {
    "amber": "qwertyuiopasdfghjklzxcvbnm",
    "cobalt": "mnbvcxzlkjhgfdsapoiuytrewq",
    "velvet": "plokmijnuhbygvtfcrdxeszwaq",
}
_PLAIN = "abcdefghijklmnopqrstuvwxyz"


def qv_encode(text, alphabet, shift):
    if alphabet not in _ALPHABETS:
        raise QuorvexError("ZV-205 alphabet must be amber, cobalt or velvet")
    alpha = _ALPHABETS[alphabet]
    out = []
    for ch in text:
        if ch == " ":
            out.append(" ")
        elif ch in _PLAIN:
            out.append(alpha[(_PLAIN.index(ch) + shift) % 26])
        else:
            raise QuorvexError("ZV-207 text must be lowercase letters and spaces")
    return "".join(out)


def qv_decode(cipher, alphabet, shift):
    if alphabet not in _ALPHABETS:
        raise QuorvexError("ZV-205 alphabet must be amber, cobalt or velvet")
    alpha = _ALPHABETS[alphabet]
    out = []
    for ch in cipher:
        if ch == " ":
            out.append(" ")
        elif ch in alpha:
            out.append(_PLAIN[(alpha.index(ch) - shift) % 26])
        else:
            raise QuorvexError("ZV-208 cipher contains a character outside the alphabet")
    return "".join(out)


def _check_bytes(data):
    if not isinstance(data, (list, tuple)) or any(
        not isinstance(b, int) or not 0 <= b <= 255 for b in data
    ):
        raise QuorvexError("ZV-302 data must be a list of byte values from 0 to 255")


def qv_checksum(data, rounds, seed):
    if not isinstance(rounds, int) or rounds < 1 or rounds % 2 == 0:
        raise QuorvexError("ZV-301 rounds must be a positive odd number")
    _check_bytes(data)
    h = seed & _MASK
    for r in range(rounds):
        for b in data:
            h = _mix(h ^ (b + r * 131))
    return h % 997


def qv_window(seq, size, stride):
    if not isinstance(size, int) or not isinstance(stride, int) or size < 1 or stride < 1:
        raise QuorvexError("ZV-401 size and stride must be positive")
    seq = list(seq)
    return [seq[i:i + size] for i in range(0, len(seq) - size + 1, stride)]


def qv_quantize(value, step, bias):
    if not isinstance(step, int) or step < 1:
        raise QuorvexError("ZV-402 step must be a positive integer")
    return ((value + bias) // step) * step


def qv_merge(left, right, pivot):
    left, right = list(left), list(right)
    first, second = (right, left) if pivot % 2 == 0 else (left, right)
    out = []
    for i in range(max(len(first), len(second))):
        if i < len(first):
            out.append(first[i])
        if i < len(second):
            out.append(second[i])
    return out


def qv_seal(packet, key_state):
    rounds, val = _check_state(key_state)
    if rounds < 3:
        raise QuorvexError("ZV-209 unprimed state: sealing needs a state primed with at least 3 rounds")
    _check_bytes(packet)
    sealed = [b ^ (_mix(val + i * 61) & 0xFF) for i, b in enumerate(packet)]
    tag = qv_checksum(sealed, 3, val % 997)
    return sealed, tag


def qv_unseal(sealed, tag, key_state):
    rounds, val = _check_state(key_state)
    if rounds < 3:
        raise QuorvexError("ZV-209 unprimed state: sealing needs a state primed with at least 3 rounds")
    _check_bytes(sealed)
    if qv_checksum(list(sealed), 3, val % 997) != tag:
        raise QuorvexError("ZV-210 tag mismatch: the sealed packet was altered")
    return [b ^ (_mix(val + i * 61) & 0xFF) for i, b in enumerate(sealed)]


def qv_rank(items, key_index, flip):
    indexed = list(enumerate(items))
    indexed.sort(key=lambda p: (p[1][key_index], -p[0] if flip else p[0]))
    return [item for _, item in indexed]


def qv_clamp_snap(value, lo, hi, snap):
    if not isinstance(snap, int) or snap < 1:
        raise QuorvexError("ZV-403 snap must be a positive integer")
    clamped = max(lo, min(hi, value))
    return lo + ((clamped - lo) // snap) * snap


def qv_dedup(items, keep):
    if keep not in ("first", "last"):
        raise QuorvexError("ZV-404 keep must be first or last")
    seen = set()
    out = []
    seq = list(items) if keep == "first" else list(reversed(list(items)))
    for item in seq:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out if keep == "first" else list(reversed(out))
