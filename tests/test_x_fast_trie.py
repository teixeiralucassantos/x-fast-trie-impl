import bisect
import random

import pytest

from x_fast_trie_impl import XFastTrie


def _brute_force_predecessor(sorted_values, key):
    index = bisect.bisect_left(sorted_values, key)
    return sorted_values[index - 1] if index > 0 else None


def _brute_force_successor(sorted_values, key):
    index = bisect.bisect_right(sorted_values, key)
    return sorted_values[index] if index < len(sorted_values) else None


class TestXFastTrie:
    def test_contains_finds_inserted_values(self):
        trie = XFastTrie(bits=8)
        trie.insert(42)
        assert 42 in trie
        assert 99 not in trie

    def test_predecessor_and_successor_of_an_inserted_value(self):
        trie = XFastTrie(bits=8)
        for value in [10, 20, 30, 40]:
            trie.insert(value)
        assert trie.predecessor(30) == 20
        assert trie.successor(30) == 40

    def test_predecessor_and_successor_of_a_missing_value(self):
        trie = XFastTrie(bits=8)
        for value in [10, 20, 30, 40]:
            trie.insert(value)
        assert trie.predecessor(25) == 20
        assert trie.successor(25) == 30

    def test_predecessor_of_the_smallest_value_is_none(self):
        trie = XFastTrie(bits=8)
        trie.insert(10)
        assert trie.predecessor(10) is None
        assert trie.predecessor(0) is None

    def test_successor_of_the_largest_value_is_none(self):
        trie = XFastTrie(bits=8)
        trie.insert(10)
        assert trie.successor(10) is None
        assert trie.successor(255) is None

    def test_inserting_a_duplicate_is_a_no_op(self):
        trie = XFastTrie(bits=8)
        trie.insert(10)
        trie.insert(10)
        assert len(trie) == 1

    def test_len_tracks_the_number_of_distinct_keys(self):
        trie = XFastTrie(bits=8)
        trie.insert(1)
        trie.insert(2)
        assert len(trie) == 2

    def test_rejects_a_non_positive_bit_width(self):
        with pytest.raises(ValueError):
            XFastTrie(bits=0)

    def test_rejects_a_key_outside_the_universe(self):
        trie = XFastTrie(bits=8)
        with pytest.raises(ValueError):
            trie.insert(256)
        with pytest.raises(ValueError):
            trie.predecessor(-1)

    def test_a_single_key_universe_works(self):
        trie = XFastTrie(bits=1)
        trie.insert(0)
        trie.insert(1)
        assert trie.predecessor(1) == 0
        assert trie.successor(0) == 1


class TestRandomStressAgainstBisect:
    def test_many_random_key_sets_match_bisect_based_queries(self):
        """The core correctness property: contains, predecessor,
        and successor must all match a brute-force bisect search
        over a sorted reference list, across many random bit
        widths and key sets - the strongest available check that
        the binary search over levels, combined with the min/max
        descendant pointers, always lands on the right leaf."""
        rng = random.Random(1)
        for _ in range(20):
            bits = rng.randint(4, 10)
            universe = 1 << bits
            trie = XFastTrie(bits=bits)
            reference = set()

            count = rng.randint(1, min(100, universe))
            for _ in range(count):
                value = rng.randint(0, universe - 1)
                trie.insert(value)
                reference.add(value)

            sorted_reference = sorted(reference)
            for _ in range(50):
                query = rng.randint(0, universe - 1)
                assert trie.predecessor(query) == _brute_force_predecessor(sorted_reference, query)
                assert trie.successor(query) == _brute_force_successor(sorted_reference, query)
                assert (query in trie) == (query in reference)

            assert len(trie) == len(reference)
