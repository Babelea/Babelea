#!/usr/bin/env python3
"""Unit tests for tools/py_atomize.py (cycle 22, SPEC §12.22).
Run: python3 tools/test_py_atomize.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from py_atomize import Atomizer

PKG_INIT = '"""Package."""\n'
BASE = '''"""Base module."""

class Animal:
    """An animal."""

    def speak(self):
        """Make a sound."""
        return "..."

    def describe(self):
        return self.speak()
'''
DOG = '''"""Dog module."""
from .base import Animal
from enum import Enum

MAX_AGE = 30

class Mood(Enum):
    HAPPY = 1
    SAD = 2

class Dog(Animal):
    """A dog."""

    breed: str

    def __init__(self, name):
        self.name = name
        self.toy = Toy()

    def speak(self):
        return super().speak() + " woof"

    def play(self):
        return self.toy.squeak()

class Toy:
    def squeak(self):
        return "squeak"

def make_dog(name):
    """Create a dog."""
    dog = Dog(name)
    dog.speak()
    items = []
    items.append(name)
    return dog
'''
TESTS = '''from pkg.dog import make_dog

def test_make_dog():
    assert make_dog("rex") is not None
'''


def atomize(**kw):
    files = [("pkg/__init__.py", PKG_INIT), ("pkg/base.py", BASE),
             ("pkg/dog.py", DOG), ("tests/test_dog.py", TESTS)]
    return Atomizer(files, **kw).run()


class TestPyAtomize(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.atom = atomize()
        cls.stmts = {s for _k, _t, s, _a in cls.atom.facts}
        cls.edges = {(c, d) for c, d, _t, _f in cls.atom.edges}

    def test_defined_in_and_purpose(self):
        self.assertIn(
            "pkg::dog::Dog::speak is defined in pkg/dog.py at line 20 "
            "as a method.", self.stmts)
        self.assertIn("pkg::dog::make_dog purpose: Create a dog.",
                      self.stmts)
        self.assertIn("pkg/dog.py purpose: Dog module.", self.stmts)

    def test_inherits_resolved_through_relative_import(self):
        self.assertIn("pkg::dog::Dog inherits pkg::base::Animal.",
                      self.stmts)
        self.assertIn("pkg::dog::Mood inherits Enum.", self.stmts)

    def test_has_field_and_variant(self):
        self.assertIn("pkg::dog::Dog has field breed of type str.",
                      self.stmts)
        self.assertIn("pkg::dog::Dog has field name.", self.stmts)
        self.assertIn("pkg::dog::Mood has variant HAPPY.", self.stmts)

    def test_self_and_super_resolution(self):
        self.assertIn(("pkg::base::Animal::describe",
                       "pkg::base::Animal::speak"), self.edges)
        self.assertIn(("pkg::dog::Dog::speak",
                       "pkg::base::Animal::speak"), self.edges)

    def test_receiver_and_attr_inference(self):
        # dog = Dog(name); dog.speak()
        self.assertIn(("pkg::dog::make_dog", "pkg::dog::Dog"), self.edges)
        self.assertIn(("pkg::dog::make_dog", "pkg::dog::Dog::speak"),
                      self.edges)
        # self.toy = Toy() in __init__; self.toy.squeak() in play
        self.assertIn(("pkg::dog::Dog::play", "pkg::dog::Toy::squeak"),
                      self.edges)

    def test_builtin_method_guard(self):
        # items.append must not resolve to a corpus `append` method;
        # here there is none, so assert no edge to any append and
        # the site is counted unresolved.
        self.assertFalse(any(d.endswith("::append")
                             for _c, d in self.edges))

    def test_test_covers(self):
        self.assertIn(
            "tests::test_dog::test_make_dog covers pkg::dog::make_dog.",
            self.stmts)

    def test_constant_and_imports(self):
        self.assertIn("pkg::dog::MAX_AGE signature: MAX_AGE = 30.",
                      self.stmts)
        self.assertIn("pkg/dog.py imports pkg.base.Animal.", self.stmts)

    def test_dotted_alias(self):
        aliases = [a for _k, _t, s, a in self.atom.facts
                   if s.startswith("pkg::dog::Dog::speak purpose")
                   or s.startswith("pkg::dog::Dog::speak is defined")]
        flat = {alias for group in aliases for _surf, alias in group}
        self.assertIn("Dog.speak", flat)
        self.assertIn("pkg.dog.Dog.speak", flat)

    def test_deterministic(self):
        again = atomize()
        self.assertEqual(self.atom.facts, again.facts)
        self.assertEqual(self.atom.edges, again.edges)

    def test_mentions_facts(self):
        mentions = [s for k, _t, s, _a in self.atom.facts
                    if k == "mentions"]
        # One per symbol with any distinctive identifier part.
        self.assertTrue(mentions)
        self.assertTrue(all(" mentions " in s and s.endswith(".")
                            for s in mentions))
        # Body vocabulary, split and lowercased: make_dog's body
        # mentions dog/speak/items/append (append is distinctive
        # here, not stoplisted).
        make_dog = [s for s in mentions
                    if s.startswith("pkg::dog::make_dog mentions ")]
        self.assertEqual(len(make_dog), 1)
        words = make_dog[0].split(" mentions ")[1].rstrip(".").split()
        self.assertIn("append", words)
        self.assertLessEqual(len(words), 16)
        # Stoplist and short parts never appear.
        all_words = {w for s in mentions
                     for w in s.split(" mentions ")[1].rstrip(".").split()}
        self.assertFalse(all_words & {"self", "return", "def", "class"})
        self.assertTrue(all(len(w) >= 3 for w in all_words))

    def test_no_mentions_is_pure_subtraction(self):
        without = atomize(mentions=False)
        self.assertFalse(any(k == "mentions"
                             for k, _t, _s, _a in without.facts))
        # Mentions are appended last: the no-mentions fact list is
        # an exact prefix of the default fact list.
        self.assertEqual(without.facts,
                         self.atom.facts[:len(without.facts)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
