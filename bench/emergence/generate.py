"""Cycle-18 emergence bench generator (SPEC section 12.18).

Held-out compositional tasks: 2-4 premise facts, fictional entity
names (reader parametric knowledge cannot answer), and no single
premise states the conclusion. Families come from the roadmap
(transitive / inheritance / dependency closure / constraint
propagation) plus set operations, comparison synthesis, arithmetic
composition, and syllogism as reader-derivation controls where
write-time derivation is not expected to materialize the answer.

Entity answers necessarily occur inside a premise (the chain
endpoint); what is held out is the conclusion statement. Numeric
and yes/no answers do not occur in any premise at all (checked
below). Distractors share entities/predicates with the task but
never change the answer: no extra edge on a chain entity that
would create an alternative valid answer.

Usage: generate.py <seed> <out_prefix>
Writes <out_prefix>_tasks.jsonl and <out_prefix>_corpus.txt
(all premises + distractors, deterministically shuffled).
"""
import json
import random
import sys

SYL = ["zor", "kel", "mar", "tol", "ven", "dra", "sol", "quin", "har",
       "bel", "cor", "fen", "gal", "ith", "jor", "lan", "mir", "nor",
       "ost", "pel", "ran", "sel", "tar", "ulm", "var", "wel", "xan",
       "yor", "zan", "bri", "cas", "dor", "elm", "fal", "gor", "hal"]
END = ["vane", "lith", "more", "wick", "ford", "haven", "crest",
       "field", "borne", "gate", "spire", "holm", "ridge", "fall"]


class Names:
    def __init__(self, rng):
        self.rng = rng
        self.used = set()

    def one(self):
        return (self.rng.choice(SYL) + self.rng.choice(END)).capitalize()

    def two(self):
        while True:
            w = f"{self.one()} {self.one()}"
            if w not in self.used:
                self.used.add(w)
                return w


def distractors(rng, names, entities, frames, n=8):
    """Same-predicate fresh-fresh facts plus attribute facts about
    chain entities. `frames` are templates with {a}/{b} slots that
    are safe only between fresh entities."""
    out = []
    for i in range(n):
        if i % 2 == 0 and frames:
            f = rng.choice(frames)
            out.append(f.format(a=names.two(), b=names.two()))
        else:
            e = rng.choice(entities)
            out.append(rng.choice([
                f"{e} is described in the {names.one()} catalogue.",
                f"{e} was reviewed by {names.two()}.",
                f"The {names.one()} manual mentions {e}.",
                f"{e} is associated with the color {rng.choice(['amber','teal','violet','crimson','ivory','olive'])}.",
            ]))
    return out


def task(tid, family, question, premises, answer, answer_type,
         conclusion=None, extra_distractors=()):
    return {
        "id": tid, "family": family, "question": question,
        "premises": premises, "answer": answer,
        "answer_type": answer_type, "conclusion": conclusion,
        "_distractors": list(extra_distractors),
    }


def gen(seed):
    rng = random.Random(seed)
    names = Names(rng)
    tasks = []

    # 1. Transitive closure, four frames x3. Chain A-B-C-D.
    frames = [
        ("is a subclass of", "class"),
        ("is part of", "system"),
        ("depends on", "module"),
        ("requires", "component"),
    ]
    for i in range(12):
        frame, noun = frames[i % 4]
        a, b, c, d = (names.two() for _ in range(4))
        prem = [f"{a} {frame} {b}.", f"{b} {frame} {c}.",
                f"{c} {frame} {d}."]
        q = (f"Name a {noun} that {a} {frame}, "
             f"other than {b} and {c}.")
        tasks.append(task(
            f"transitive-{i}", "transitive", q, prem, d, "entity",
            conclusion=f"{a} {frame} {d}.",
            extra_distractors=distractors(
                rng, names, [a, b, c, d],
                [f"{{a}} {frame} {{b}}."])))

    # 2. Inheritance: A subclass B subclass C, C requires X.
    for i in range(12):
        a, b, c, x = (names.two() for _ in range(4))
        prem = [f"{a} is a subclass of {b}.",
                f"{b} is a subclass of {c}.",
                f"{c} requires {x}."]
        q = f"What component does {a} require through its class hierarchy?"
        tasks.append(task(
            f"inheritance-{i}", "inheritance", q, prem, x, "entity",
            conclusion=f"{a} requires {x}.",
            extra_distractors=distractors(
                rng, names, [a, b, c, x],
                ["{a} is a subclass of {b}.", "{a} requires {b}."])))

    # 3. Dependency closure (branching, shared leaf): answer set.
    for i in range(12):
        a, b, c, d = (names.two() for _ in range(4))
        prem = [f"{a} depends on {b}.", f"{a} depends on {c}.",
                f"{b} depends on {d}.", f"{c} depends on {d}."]
        q = (f"List every module that {a} depends on directly or "
             f"indirectly, in alphabetical order.")
        ans = ", ".join(sorted([b, c, d]))
        tasks.append(task(
            f"dependency-{i}", "dependency", q, prem, ans, "set",
            conclusion=f"{a} depends on {d}.",
            extra_distractors=distractors(
                rng, names, [a, b, c, d], ["{a} depends on {b}."])))

    # 4. Constraint propagation: A requires B requires C, C status.
    for i in range(12):
        a, b, c = (names.two() for _ in range(3))
        unavailable = i % 2 == 0
        status = "unavailable" if unavailable else "available"
        prem = [f"{a} requires {b}.", f"{b} requires {c}.",
                f"{c} is {status}."]
        q = f"Can {a} be satisfied? Answer yes or no."
        tasks.append(task(
            f"constraint-{i}", "constraint", q, prem,
            "No" if unavailable else "Yes", "yesno",
            conclusion=(f"{a} cannot be satisfied because {c} is "
                        f"unavailable.") if unavailable else None,
            extra_distractors=distractors(
                rng, names, [a, b, c],
                ["{a} requires {b}.", "{a} is available."])))

    # 5. Set operations over two member lists.
    for i in range(12):
        ta, tb = names.two(), names.two()
        shared = [names.two(), names.two()]
        only_a = [names.two(), names.two()]
        only_b = [names.two(), names.two()]
        la = only_a + shared
        lb = shared + only_b
        rng.shuffle(la)
        rng.shuffle(lb)
        prem = [f"The members of {ta} are {', '.join(la)}.",
                f"The members of {tb} are {', '.join(lb)}."]
        mode = i % 3
        if mode == 0:
            q = (f"List every person who is a member of both {ta} "
                 f"and {tb}, in alphabetical order.")
            ans, atype = ", ".join(sorted(shared)), "set"
        elif mode == 1:
            q = (f"List every person who is a member of {ta} but "
                 f"not of {tb}, in alphabetical order.")
            ans, atype = ", ".join(sorted(only_a)), "set"
        else:
            q = (f"How many distinct people are members of {ta} "
                 f"or {tb} or both? Answer with a number.")
            ans, atype = str(len(set(la) | set(lb))), "number"
        tasks.append(task(
            f"setops-{i}", "setops", q, prem, ans, atype,
            extra_distractors=distractors(
                rng, names, [ta, tb],
                ["The members of {a} are {b}."])))

    # 6. Comparison synthesis: chain of four, rotating adjective.
    adjs = [("taller", "tallest", "shortest"),
            ("heavier", "heaviest", "lightest"),
            ("faster", "fastest", "slowest"),
            ("older", "oldest", "youngest")]
    for i in range(12):
        adj, sup, inf = adjs[i % 4]
        a, b, c, d = (names.two() for _ in range(4))
        prem = [f"{a} is {adj} than {b}.", f"{b} is {adj} than {c}.",
                f"{c} is {adj} than {d}."]
        mode = i % 3
        if mode == 0:
            q = f"Who is the {sup} among {a}, {b}, {c}, and {d}?"
            ans = a
        elif mode == 1:
            q = f"Who is the {inf} among {a}, {b}, {c}, and {d}?"
            ans = d
        else:
            q = f"Who is {adj}, {a} or {d}?"
            ans = a
        tasks.append(task(
            f"comparison-{i}", "comparison", q, prem, ans, "entity",
            conclusion=f"{a} is {adj} than {d}.",
            extra_distractors=distractors(
                rng, names, [a, b, c, d],
                [f"{{a}} is {adj} than {{b}}."])))

    # 7. Arithmetic composition; answer number absent from premises.
    for i in range(12):
        while True:
            x, y, z = (rng.randint(11, 89) for _ in range(3))
            mode = i % 3
            if mode == 0:
                ans = x + y + z
            elif mode == 1:
                if x <= y:
                    continue
                ans = x - y
            else:
                ans = x + y - z
                if ans <= 0:
                    continue
            if ans not in (x, y, z):
                break
        a, b, c = (names.two() for _ in range(3))
        if mode == 1:
            prem = [f"{a} contains {x} tokens.",
                    f"{b} contains {y} tokens."]
            q = (f"How many more tokens does {a} contain than {b}? "
                 f"Answer with a number.")
            ents = [a, b]
        else:
            prem = [f"{a} contains {x} tokens.",
                    f"{b} contains {y} tokens.",
                    f"{c} contains {z} tokens."]
            if mode == 0:
                q = (f"How many tokens do {a}, {b}, and {c} contain "
                     f"together? Answer with a number.")
            else:
                q = (f"How many tokens do {a} and {b} contain "
                     f"together, minus the tokens in {c}? "
                     f"Answer with a number.")
            ents = [a, b, c]
        tasks.append(task(
            f"arithmetic-{i}", "arithmetic", q, prem, str(ans),
            "number",
            extra_distractors=distractors(
                rng, names, ents,
                ["{a} is stored on the {b} shelf."]) +
            [f"{names.two()} contains {rng.randint(11, 89)} tokens."
             for _ in range(4)]))

    # 8. Syllogism: Every A is a B; X is an A; No/Every B is a C.
    for i in range(12):
        a, b, c, x = (names.two() for _ in range(4))
        negative = i % 2 == 0
        third = (f"No {b} is a {c}." if negative
                 else f"Every {b} is a {c}.")
        prem = [f"Every {a} is a {b}.", f"{x} is a {a}.", third]
        if negative:
            q = f"Can {x} be a {c}? Answer yes or no."
            ans = "No"
            concl = f"No {a} is a {c}."
        else:
            q = f"Is {x} a {c}? Answer yes or no."
            ans = "Yes"
            concl = f"Every {a} is a {c}."
        tasks.append(task(
            f"syllogism-{i}", "syllogism", q, prem, ans, "yesno",
            conclusion=concl,
            extra_distractors=distractors(
                rng, names, [a, b, c, x],
                ["Every {a} is a {b}."])))

    # Checks: conclusion never stated; numeric/yesno answer absent.
    corpus = []
    for t in tasks:
        assert 2 <= len(t["premises"]) <= 4, t
        if t["conclusion"]:
            assert t["conclusion"] not in t["premises"], t
            assert t["conclusion"] not in t["_distractors"], t
        if t["answer_type"] == "number":
            for p in t["premises"]:
                assert t["answer"].lower() not in p.lower().split(), t
                assert f" {t['answer']} " not in f" {p} ", t
        t["answer_in_premise"] = any(
            t["answer"] in p for p in t["premises"])
        corpus.extend(t["premises"])
        corpus.extend(t["_distractors"])
    corpus = list(dict.fromkeys(corpus))  # attribute distractors may repeat
    rng.shuffle(corpus)
    for t in tasks:
        del t["_distractors"]
    return tasks, corpus


def main():
    seed = int(sys.argv[1])
    prefix = sys.argv[2]
    tasks, corpus = gen(seed)
    with open(f"{prefix}_tasks.jsonl", "w") as f:
        for t in tasks:
            f.write(json.dumps(t) + "\n")
    with open(f"{prefix}_tasks.tsv", "w") as f:
        for t in tasks:
            f.write("\t".join([
                t["id"], t["family"], t["answer_type"], t["answer"],
                t["conclusion"] or "", t["question"],
                "\x1f".join(t["premises"])]) + "\n")
    with open(f"{prefix}_corpus.txt", "w") as f:
        f.write("\n".join(corpus) + "\n")
    from collections import Counter
    print(f"seed={seed} tasks={len(tasks)} corpus={len(corpus)} "
          f"families={dict(Counter(t['family'] for t in tasks))} "
          f"premises={dict(Counter(len(t['premises']) for t in tasks))} "
          f"answer_in_premise={sum(t['answer_in_premise'] for t in tasks)}")


if __name__ == "__main__":
    main()
