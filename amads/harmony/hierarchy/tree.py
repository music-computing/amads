"""
This module
(amads.harmony.hierarchy.tree)
is part of
amads.harmony.hierarchy.
See top level notes at
(amads.harmony.hierarchy.core)

A single tree type shared by every level of the grammar
(phrase, functional, scale-degree, surface).

This is a data structure representation of the paper's dash-diagrams
(Figure 1) and hand-drawn trees (Figures 2-6).

Design notes
------------
- `kind` records which grammar level produced the node
    ('phrase', 'region', 'function', 'scaledegree', 'surface'),
    purely for rendering/inspection.
- `rule` records the paper's rule number (e.g. "4", "15") that licensed
    this expansion, so any tree can be checked back against the paper.
- `key` is carried on every node
    (the "key" feature threaded through the derivation, section 3).
- `pivot_id`:
    when the modulation rule generates a pivot chord twice
    (once from each adjacent branch, as in Figure 3),
    both nodes share a `pivot_id` so renderers can mark them as identical ('=' in the paper's Figure 3).
    Set by `parser.parse_with_modulation` when items are marked as pivots.
"""

import re
from dataclasses import dataclass, field
from typing import Optional

from amads.core.chord import Chord
from amads.harmony.hierarchy.core import Key


@dataclass
class Node:
    label: str  # e.g. "TR", "d", "V", "G7"
    kind: str  # 'phrase' | 'region' | 'function' | 'scaledegree' | 'surface'
    key: Key
    rule: str = ""  # paper rule number, e.g. "4"

    children: list["Node"] = field(default_factory=list)

    chord: Optional[Chord] = None  # populated at the surface level
    pivot_id: Optional[int] = (
        None  # shared id for pivot chords (see module docstring)
    )

    # ------------------------------------------------------------------

    # basic tree utilities

    def _raw_leaves(self) -> list["Node"]:
        if not self.children:
            return [self]
        return [leaf for child in self.children for leaf in child._raw_leaves()]

    def leaves(self, dedup_pivots: bool = False) -> list["Node"]:
        """Surface leaves in order. A pivot chord is derived twice (once from each
        adjacent branch, Figure 3) so appears as two leaves sharing a `pivot_id`;
        with `dedup_pivots=True` only the first of each pair is kept,
        giving one leaf per sounding chord."""
        raw = self._raw_leaves()
        if not dedup_pivots:
            return raw
        seen: set = set()
        out = []
        for leaf in raw:
            if leaf.pivot_id is not None:
                if leaf.pivot_id in seen:
                    continue
                seen.add(leaf.pivot_id)
            out.append(leaf)
        return out

    def chord_sequence(self) -> list[Chord]:
        """Sounding chords (pivot chords counted once)."""
        return [
            leaf.chord
            for leaf in self.leaves(dedup_pivots=True)
            if leaf.chord is not None
        ]

    def labels_sequence(self) -> list[str]:
        out = []
        for leaf in self.leaves(dedup_pivots=True):
            out.append(
                leaf.chord.label if leaf.chord is not None else leaf.label
            )
        return out

    def roman_sequence(self, dedup_pivots: bool = False) -> list[str]:
        """Roman-numeral tokens for each surface leaf, in the format
        parser.parse() expects (generator.py sets `label` to the roman
        numeral already, for every surface leaf).
        (Pivot chords are kept twice by default: their numeral differs per key.)
        """
        return [leaf.label for leaf in self.leaves(dedup_pivots=dedup_pivots)]

    def __iter__(self):
        yield self
        for c in self.children:
            yield from c

    # ------------------------------------------------------------------

    # text rendering

    def _node_str(self) -> str:
        if self.kind == "surface" and self.chord is not None:
            tag = self.chord.label
        else:
            tag = self.label
        return f"{tag}[{self.key}]" if self.key is not None else tag

    def to_bracket(self) -> str:
        """Bracketed string, e.g. '(TR (DR d) t)': also valid input for
        nltk.Tree.fromstring() if you want to use nltk's tree utilities."""
        s = self._node_str()
        if not self.children:
            if self.pivot_id is not None:  # '=n' marks the shared pivot chord
                s += f"={self.pivot_id}"
            return s
        inner = " ".join(c.to_bracket() for c in self.children)
        return f"({s} {inner})"

    @classmethod
    def from_bracket(cls, text: str) -> "Node":
        """Read the notation written by `to_bracket` (and a little more).

        - node: ``(label[key] child child ...)``; leaf: ``label[key]``,
          where ``key`` is e.g. ``C``, ``Bb``, ``Gm``;
        - a leaf may be a chord name (``C7``) or a Roman numeral (``IV``),
          which is read relative to the leaf's own key;
        - ``=n`` after a leaf marks a pivot chord: the two leaves sharing ``n``
          are the same sounding chord (Figure 3);
        - ``...`` (or the single character ``…``) stands for a subtree that is
          not shown, e.g. when only the top layers of a figure are of interest;
        - ``;`` starts a comment to the end of the line.

        The result is also valid input for `nltk.Tree.fromstring`
        (leaves are just whitespace-free strings).
        """
        return _BracketReader(text).read()

    def matches(self, pattern: "Node") -> bool:
        """True if this tree has the layers shown in `pattern`
        (typically read with `from_bracket`): same labels, keys and shape,
        except that an ellipsis in `pattern` matches any subtree, and a node
        whose only child is an ellipsis matches whatever its children are.
        Surface leaves match on either the chord name or the label.
        Pivot ids need only be present on both or neither."""
        if pattern.kind == "ellipsis":
            return True
        if pattern.key != self.key:
            return False
        if (
            len(pattern.children) == 1
            and pattern.children[0].kind == "ellipsis"
        ):
            # (label[key] ...): this node's children are not shown
            return pattern.label == self.label
        if len(pattern.children) != len(self.children):
            return False
        if (pattern.pivot_id is None) != (self.pivot_id is None):
            return False
        if not pattern.children:
            names = {self.label}
            if self.chord is not None:
                names.add(self.chord.label)
            return pattern._node_tag() in names
        return pattern.label == self.label and all(
            c.matches(p) for c, p in zip(self.children, pattern.children)
        )

    def _node_tag(self) -> str:
        if self.kind == "surface" and self.chord is not None:
            return self.chord.label
        return self.label

    def pretty(self, indent: int = 0) -> str:
        """Readable indented tree for terminal/notebook output."""
        pad = "  " * indent
        line = f"{pad}{self._node_str()}"
        if self.rule:
            line += f"   (rule {self.rule})"
        if self.pivot_id is not None:
            line += f"   [pivot #{self.pivot_id}]"
        lines = [line]
        for c in self.children:
            lines.append(c.pretty(indent + 1))
        return "\n".join(lines)

    def __repr__(self) -> str:
        return self.to_bracket()

    # ------------------------------------------------------------------

    # LaTeX rendering (forest package)

    def to_forest(self, show_key: bool = True, show_rule: bool = False) -> str:
        """
        LaTeX `forest` code
        (body only: wrap with `to_forest_document` for a standalone compilable file).
        Requires \\usepackage{forest} and the tree fits naturally with the `linguistics` forest library, e.g.:
            \\usepackage[linguistics]{forest}
        """

        def esc(s: str) -> str:
            return s.replace("#", "\\#")

        def node_tex(n: "Node") -> str:
            tag = (
                n.chord.label
                if (n.kind == "surface" and n.chord is not None)
                else n.label
            )
            tag = esc(tag)
            sub = (
                f"$_{{{esc(str(n.key))}}}$"
                if (show_key and n.key is not None)
                else ""
            )
            content = f"{tag}{sub}"
            if (
                n.pivot_id is not None
            ):  # '=' marks the shared pivot chord (Figure 3)
                content += f" $=^{{{n.pivot_id}}}$"
            if show_rule and n.rule:
                content += f", name={{r{n.rule}}}"
            if n.children:
                kids = " ".join(node_tex(c) for c in n.children)
                return f"[{{{content}}} {kids}]"
            return f"[{{{content}}}]"

        return f"\\begin{{forest}}\nfor tree={{align=center}}\n{node_tex(self)}\n\\end{{forest}}"

    def to_forest_document(self, **kwargs) -> str:
        body = self.to_forest(**kwargs)
        return (
            "\\documentclass[border=5pt]{standalone}\n"
            "\\usepackage[linguistics]{forest}\n"
            "\\begin{document}\n"
            f"{body}\n"
            "\\end{document}\n"
        )


_REGIONS = {"TR": "region", "DR": "region", "SR": "region"}
_ITEM = re.compile(
    r"^(?P<label>[^\[\]=]+)(?:\[(?P<key>[^\]]+)\])?(?:=(?P<pid>\d+))?$"
)


def _key_from_bracket(text: str) -> Key:
    """Inverse of str(Key): 'C', 'Bb', 'F#' are major, 'Gm', 'Bbm' minor."""
    if text.endswith("m") and len(text) > 1:
        return Key.from_str(f"{text[:-1]} minor")
    return Key.from_str(f"{text} major")


class _BracketReader:
    def __init__(self, text: str):
        text = re.sub(r";[^\n]*", "", text)
        self.tokens = re.findall(r"\(|\)|[^\s()]+", text)
        self.pos = 0
        self.key: Optional[Key] = None  # key of the node being read

    def read(self) -> "Node":
        node = self._item()
        if self.pos != len(self.tokens):
            raise ValueError(
                f"Unexpected text after the tree: {self.tokens[self.pos:][:3]}"
            )
        return node

    def _item(self) -> "Node":
        if self.pos >= len(self.tokens):
            raise ValueError("Unexpected end of input.")
        tok = self.tokens[self.pos]
        self.pos += 1
        if tok == ")":
            raise ValueError("Unbalanced ')'.")
        if tok != "(":
            return self._make(tok, [])
        if self.pos >= len(self.tokens) or self.tokens[self.pos] in "()":
            raise ValueError("A node must start with a label.")
        head = self.tokens[self.pos]
        self.pos += 1
        children = []
        while self.pos < len(self.tokens) and self.tokens[self.pos] != ")":
            children.append(self._item())
        if self.pos >= len(self.tokens):
            raise ValueError("Unbalanced '(': missing ')'.")
        self.pos += 1
        return self._make(head, children)

    def _make(self, tok: str, children: list["Node"]) -> "Node":
        if tok in ("...", "\u2026"):
            if children:
                raise ValueError("An ellipsis cannot have children.")
            return Node("\u2026", "ellipsis", None)
        m = _ITEM.match(tok)
        if m is None:
            raise ValueError(f"Cannot read node {tok!r}.")
        label = m["label"]
        if m["key"] is None:
            raise ValueError(f"Node {tok!r} needs a key, e.g. {label}[C].")
        key = _key_from_bracket(m["key"])
        pid = int(m["pid"]) if m["pid"] else None
        if children:
            if pid is not None:
                raise ValueError("Only a leaf can be a pivot chord (=n).")
            kind = _REGIONS.get(label) or (
                "phrase" if label in ("piece", "P") else "function"
            )
            return Node(label, kind, key, children=children)
        # leaf: a Roman numeral is turned into its chord, else it is a name
        from amads.harmony.hierarchy.parser import parse_token

        chord = None
        try:
            chord = parse_token(label, key).chord
        except Exception:
            pass
        return Node(label, "surface", key, chord=chord, pivot_id=pid)
