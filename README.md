# x-fast-trie-impl

An x-fast trie - built entirely from scratch - over integers in a
fixed universe `[0, 2**bits)`, answering membership, predecessor,
and successor queries in O(log(bits)).

## Decisions worth knowing

- **Only the nodes that actually appear on some key's path are
  stored**, one dict per bit level mapping a bit-prefix to its
  node - a node's existence at level `d` means some inserted key
  shares that `d`-bit prefix, which is cheaper than allocating a
  full `2**bits`-sized implicit tree up front.
- **Finding the deepest existing ancestor of a key uses binary
  search over the `bits + 1` levels**, not a level-by-level walk
  - that binary search is what gives O(log(bits)) rather than
  O(bits), since each level's existence check is an O(1) hash
  lookup.
- **Every node stores `min_leaf`/`max_leaf`: the smallest and
  largest leaf anywhere in its subtree**, maintained bottom-up on
  insertion. These are what let predecessor/successor skip
  straight to an answer: once binary search finds the deepest
  existing ancestor of a missing key, that ancestor is missing the
  exact child the key would have followed, so every leaf under it
  diverges from the key in one single, uniform direction - making
  its own `min_leaf` or `max_leaf` exactly the adjacent leaf
  needed, found in O(1) rather than by walking the trie further.
- **A sorted doubly linked list of leaves handles the one case the
  min/max pointers alone cannot**: when the key itself is already
  present, its predecessor/successor is simply the adjacent leaf
  in that list - found directly via the leaf's own `prev`/`next`,
  without any trie search at all.

## Usage

```python
from x_fast_trie_impl import XFastTrie

used_ports = XFastTrie(bits=16)
for port in [22, 80, 443, 8080]:
    used_ports.insert(port)

used_ports.successor(80)     # 443
used_ports.predecessor(5000)  # 8080... or whichever is largest below 5000
443 in used_ports              # True
```

## Tests

`pytest` (11 tests) plus an end-to-end demo: a used-ports
predecessor/successor scenario, one- and single-key-universe edge
cases, out-of-universe error cases, and 20 random trials (varying
bit widths from 4 to 10, and random key counts) with 50 queries
each, matched against a `bisect`-based brute-force reference.

- `test_many_random_key_sets_match_bisect_based_queries` is the
  strongest available correctness check - confirming membership,
  predecessor, and successor all agree with a brute-force sorted-
  list search, across many random bit widths and key sets, which
  is exactly the check that would catch the binary-search-over-
  levels or min/max-descendant-pointer logic landing on the wrong
  leaf.

## Known limitations

- The universe size `2**bits` must be fixed at construction time;
  there is no support for growing it afterward.
- No deletion is implemented - only insertion and queries; a real
  x-fast trie's deletion needs to clean up the per-level hash
  tables and fix up min/max pointers along the removed key's path,
  which this project does not attempt.
