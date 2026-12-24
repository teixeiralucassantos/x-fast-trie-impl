"""An x-fast trie - built from scratch - over integers in a fixed
universe `[0, 2**bits)`, answering membership, predecessor, and
successor queries in O(log(bits)) via binary search over one hash
table per bit level, plus a sorted doubly linked list of leaves.

Every inserted key corresponds to a root-to-leaf path through an
implicit binary trie on its `bits`-bit binary representation; this
implementation stores only the nodes that actually appear on some
key's path, one dict per level mapping a bit-prefix to its node -
a node's *existence* at level `d` means some inserted key shares
that `d`-bit prefix. `search`/predecessor/successor all locate the
deepest level at which `key`'s prefix still has a node by binary
searching over the `bits + 1` levels (low = "exists", high = "not
built yet"), rather than walking the trie level by level - that
binary search, not any per-level hashing trick alone, is what
gives O(log(bits)) instead of O(bits).

Every node also stores `min_leaf`/`max_leaf`: the smallest and
largest leaf anywhere in its subtree, maintained bottom-up on
insertion. These are what let predecessor/successor skip straight
to an answer once binary search finds the deepest existing
ancestor of `key`: if that ancestor is missing the child `key`
would have followed, every leaf under it diverges from `key` in a
single, uniform direction (all less, or all greater), so the
ancestor's own `max_leaf` or `min_leaf` is exactly the adjacent
leaf needed - one more step along the sorted leaf list, if the
located leaf turns out to equal `key` itself, finishes the answer.
"""

from __future__ import annotations

__all__ = ["XFastTrie"]


class _Leaf:
    __slots__ = ("value", "prev", "next")

    def __init__(self, value: int) -> None:
        self.value = value
        self.prev: "_Leaf | None" = None
        self.next: "_Leaf | None" = None


class _Node:
    __slots__ = ("left", "right", "min_leaf", "max_leaf")

    def __init__(self) -> None:
        self.left: "_Node | None" = None
        self.right: "_Node | None" = None
        self.min_leaf: "_Leaf | None" = None
        self.max_leaf: "_Leaf | None" = None


class XFastTrie:
    """A set of integers in `[0, 2**bits)`."""

    def __init__(self, bits: int) -> None:
        if bits < 1:
            raise ValueError("bits must be at least 1")

        self._bits = bits
        self._levels: list[dict[int, _Node]] = [dict() for _ in range(bits + 1)]
        self._leaves: dict[int, _Leaf] = {}
        self._head: "_Leaf | None" = None
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def __contains__(self, key: int) -> bool:
        return key in self._leaves

    def _validate(self, key: int) -> None:
        if not (0 <= key < (1 << self._bits)):
            raise ValueError(f"key {key} is outside the universe [0, {1 << self._bits})")

    def insert(self, key: int) -> None:
        self._validate(key)
        if key in self._leaves:
            return

        new_leaf = _Leaf(key)
        self._leaves[key] = new_leaf
        self._size += 1

        predecessor_leaf = self._predecessor_leaf_for_insert(key)
        if predecessor_leaf is None:
            new_leaf.next = self._head
            if self._head is not None:
                self._head.prev = new_leaf
            self._head = new_leaf
        else:
            new_leaf.prev = predecessor_leaf
            new_leaf.next = predecessor_leaf.next
            if predecessor_leaf.next is not None:
                predecessor_leaf.next.prev = new_leaf
            predecessor_leaf.next = new_leaf

        self._levels[self._bits][key] = _Node()
        self._levels[self._bits][key].min_leaf = new_leaf
        self._levels[self._bits][key].max_leaf = new_leaf

        for depth in range(self._bits - 1, -1, -1):
            prefix = key >> (self._bits - depth)
            bit_at_next_level = (key >> (self._bits - depth - 1)) & 1

            node = self._levels[depth].get(prefix)
            if node is None:
                node = _Node()
                self._levels[depth][prefix] = node

            child_prefix = key >> (self._bits - depth - 1)
            child = self._levels[depth + 1][child_prefix]
            if bit_at_next_level == 0:
                node.left = child
            else:
                node.right = child

            if node.min_leaf is None or new_leaf.value < node.min_leaf.value:
                node.min_leaf = new_leaf
            if node.max_leaf is None or new_leaf.value > node.max_leaf.value:
                node.max_leaf = new_leaf

    def _predecessor_leaf_for_insert(self, key: int) -> "_Leaf | None":
        deepest_node, depth = self._deepest_existing_ancestor(key)
        if deepest_node is None:
            return None
        if depth == self._bits:
            return deepest_node.min_leaf.prev

        bit = (key >> (self._bits - depth - 1)) & 1
        if bit == 1:
            return deepest_node.max_leaf
        return deepest_node.min_leaf.prev

    def _deepest_existing_ancestor(self, key: int) -> tuple["_Node | None", int]:
        """Binary searches the levels for the deepest node whose
        prefix matches `key`, returning `(node, depth)`."""
        low, high = 0, self._bits
        best_node = self._levels[0].get(0)
        best_depth = 0 if best_node is not None else -1

        while low <= high:
            mid = (low + high) // 2
            prefix = key >> (self._bits - mid)
            node = self._levels[mid].get(prefix)
            if node is not None:
                best_node = node
                best_depth = mid
                low = mid + 1
            else:
                high = mid - 1

        return best_node, best_depth

    def predecessor(self, key: int) -> int | None:
        """Returns the largest inserted value strictly less than
        `key`, or `None` if there is none."""
        self._validate(key)
        if key in self._leaves:
            leaf = self._leaves[key].prev
            return leaf.value if leaf is not None else None

        node, depth = self._deepest_existing_ancestor(key)
        if node is None:
            return None
        if depth == self._bits:
            return node.min_leaf.value

        bit = (key >> (self._bits - depth - 1)) & 1
        if bit == 1:
            return node.max_leaf.value
        predecessor_leaf = node.min_leaf.prev
        return predecessor_leaf.value if predecessor_leaf is not None else None

    def successor(self, key: int) -> int | None:
        """Returns the smallest inserted value strictly greater
        than `key`, or `None` if there is none."""
        self._validate(key)
        if key in self._leaves:
            leaf = self._leaves[key].next
            return leaf.value if leaf is not None else None

        node, depth = self._deepest_existing_ancestor(key)
        if node is None:
            return None
        if depth == self._bits:
            return node.min_leaf.value

        bit = (key >> (self._bits - depth - 1)) & 1
        if bit == 0:
            return node.min_leaf.value
        successor_leaf = node.max_leaf.next
        return successor_leaf.value if successor_leaf is not None else None
