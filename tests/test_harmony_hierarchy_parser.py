"""
Specific tests for amads.harmony.hierarchy.parser.py
(see also wider test_harmony_hierarchy.py)

The section-2 cases directly reproduce Rohrmeier's own
worked example and its (*)-marked unacceptable variants:

    (a) C A7 Dm G C   -- acceptable (the full example)
    (b) C Dm G C      -- acceptable (drop the secondary dominant A7)
    (c) C A7 G C      -- (*) unacceptable (drop Dm: A7 has nothing to resolve to)
    (d) C A7 Dm C     -- (*) unacceptable (drop G: the D region has no exit)
    (e) C G C         -- acceptable (drop A7 Dm entirely)

Examples (f)-(j) in the paper
(D7/A7/F#o substituting for Dm; C or Em substituting for Dm)
are NOT reproduced here:
they require either quality-loosened predominant substitution (D7 as a chromaticized ii) or
tritone/applied-dominant reasoning the current rule subset doesn't model (see parser.py's module docstring).
"""

import random

import pytest

from amads.harmony.hierarchy.core import Key
from amads.harmony.hierarchy.generator import Generator
from amads.harmony.hierarchy.parser import (
    ParseError,
    parse,
    parse_piece,
    parse_with_modulation,
)
from amads.harmony.hierarchy.rules import (
    fifth_above_degree,
    fifth_sequence_expansion,
    piece_expansion,
)
from amads.harmony.hierarchy.tree import Node

C_MAJOR = Key.from_str("C")


# ---------------------------------------------------------------------------

# Section 2, paper's own dependency-principle example


def test_a_full_example_C_A7_Dm_G_C():
    tree = parse(["I", "V7/ii", "ii", "V", "I"], C_MAJOR)
    assert [leaf.chord.label for leaf in tree.leaves()] == [
        "C",
        "A7",
        "Dm",
        "G",
        "C",
    ]
    # A7 must be dependent on Dm (rule 17), not directly on the opening C:
    a7_leaf = next(
        n for n in tree if n.kind == "surface" and n.chord.label == "A7"
    )
    dm_leaf = next(
        n for n in tree if n.kind == "surface" and n.chord.label == "Dm"
    )
    scaledegree_parent = next(
        n for n in tree if dm_leaf in n.children and a7_leaf in n.children
    )
    assert scaledegree_parent.rule == "17"


def test_b_drop_A7_still_acceptable():
    tree = parse(["I", "ii", "V", "I"], C_MAJOR)
    assert [leaf.chord.label for leaf in tree.leaves()] == ["C", "Dm", "G", "C"]


def test_c_drop_Dm_unacceptable():
    with pytest.raises(ParseError):
        parse(["I", "V7/ii", "V", "I"], C_MAJOR)


def test_d_drop_G_unacceptable():
    with pytest.raises(ParseError):
        parse(["I", "V7/ii", "ii", "I"], C_MAJOR)


def test_e_drop_A7_Dm_acceptable():
    tree = parse(["I", "V", "I"], C_MAJOR)
    assert [leaf.chord.label for leaf in tree.leaves()] == ["C", "G", "C"]


# ---------------------------------------------------------------------------

# Structural sanity


def test_plagal_I_IV_I():
    tree = parse(["I", "IV", "I"], C_MAJOR)
    assert tree.leaves()[0].rule == "21" or any(n.rule == "21" for n in tree)


def test_half_cadence_ends_on_dominant():
    tree = parse(["I", "IV", "V"], C_MAJOR)
    last_leaf = tree.leaves()[-1]
    assert last_leaf.chord.label == "G"

    # walk up to the nearest 'function' ancestor of the final leaf: it must
    # be dominant-based (d or dp), wherever it sits in the tree shape.
    def find_nearest_function_ancestor(root, target):
        best = None

        def walk(node):
            nonlocal best
            if node.kind == "function" and any(n is target for n in node):
                best = node
            for c in node.children:
                walk(c)

        walk(root)
        return best

    ancestor = find_nearest_function_ancestor(tree, last_leaf)
    assert ancestor is not None and ancestor.label in ("d", "dp")


def test_unresolvable_chromatic_token_rejected():
    # F# major triad has no diatonic degree in C major and isn't marked
    # as a secondary dominant -- must be rejected, not silently guessed.
    with pytest.raises(ParseError):
        parse(["I", "#IV", "I"], C_MAJOR)


def test_empty_input_rejected():
    with pytest.raises(ParseError):
        parse([], C_MAJOR)


# ---------------------------------------------------------------------------

# Round-trip against the generator (rule subset without modulation)


@pytest.mark.parametrize("seed", range(60))
def test_generator_roundtrip(seed):
    rng = random.Random(seed)
    g = Generator(rng=rng, growth_bias=0.3, allow_modulation=False)
    key = Key(rng.randrange(12), rng.choice(["major", "minor"]))
    cadence = rng.choice(["perfect", "half", "plagal"])
    tree = g.generate_piece(key, cadence=cadence, max_depth=3)
    tokens = tree.roman_sequence()

    parsed = parse(tokens, key)
    assert [
        leaf.chord.label for leaf in parsed.leaves()
    ] == tree.labels_sequence()


# ---------------------------------------------------------------------------
# Rule 18 (diatonic fifth sequences), pivot chords (Figure 3), rule 1,
# and Figure 4 / 5 of Rohrmeier (2011)

G_MINOR = Key.from_str("g minor")
B_FLAT = Key.from_str("Bb")
AUTUMN_LEAVES = ["iv7", "VII7", "III7", "VI7", "iiø7", "V7", "i"]


def _rules(node):
    return [n.rule for n in node]


def test_fifth_above_degree():
    assert [fifth_above_degree(d) for d in range(1, 8)] == [5, 6, 7, 1, 2, 3, 4]
    # Descending-fifth chain around the diatonic circle returns to its start
    d = 1
    for _ in range(7):
        d = fifth_above_degree(d)
    assert d == 1


def test_fifth_sequence_rule_object():
    rhs = fifth_sequence_expansion(1, G_MINOR)
    assert rhs.rule_id == "18"
    assert [c.degree_choice for c in rhs.children] == [5, 1]
    with pytest.raises(ValueError):
        piece_expansion(C_MAJOR, 0)
    assert len(piece_expansion(C_MAJOR, 3).children) == 3


def test_rule18_off_by_default_is_unchanged():
    plain = parse(AUTUMN_LEAVES, G_MINOR)
    assert "18" not in _rules(plain)
    with pytest.raises(ValueError):
        parse(AUTUMN_LEAVES, G_MINOR, fifth_sequences="bogus")


FIGURE_4_CHORDS = ["Cm7", "F7", "BbM7", "EbM7", "Aø7", "D7", "Gm"]


def test_autumn_leaves_analysis_1_is_one_fifth_chain():
    """Figure 4, analysis 1: the whole phrase is one fifth chain under t."""
    tree = parse(AUTUMN_LEAVES, G_MINOR, fifth_sequences="prefer")
    assert tree.labels_sequence() == FIGURE_4_CHORDS
    assert tree.roman_sequence() == AUTUMN_LEAVES
    assert _rules(tree).count("18") == len(AUTUMN_LEAVES) - 1
    chain = next(n for n in tree if n.rule == "18")
    assert len(chain.leaves()) == len(AUTUMN_LEAVES)  # all seven in one chain
    # head recursion: the left child is the (deeper) rest of the chain
    assert (
        chain.children[0].rule == "18" and chain.children[1].kind == "surface"
    )
    assert chain.children[1].chord.label == "Gm"  # chain ends on the tonic
    # the chain is the sole child of a single tonic-function node
    parent = next(n for n in tree if chain in n.children)
    assert parent.kind == "function" and parent.children == [chain]


def test_fallback_only_used_when_plain_parse_fails():
    plain_ok = parse(AUTUMN_LEAVES, G_MINOR, fifth_sequences="fallback")
    assert "18" not in _rules(plain_ok)  # plain parse already succeeds
    # ii° in major has no tonal function on its own, but is Phi(V) in a descending-fifth chain
    toks = ["ii°", "V", "I"]
    with pytest.raises(ParseError):
        parse(toks, C_MAJOR)
    assert "18" in _rules(parse(toks, C_MAJOR, fifth_sequences="fallback"))


def test_min_fifth_chain():
    toks = ["ii", "V", "I"]  # a 3-chain is also an ordinary ii-V-I
    assert "18" not in _rules(
        parse(toks, C_MAJOR, fifth_sequences="prefer", min_fifth_chain=4)
    )


def test_autumn_leaves_analysis_2_restarts_at_eb():
    """Figure 4, analysis 2: a Bb region (Cm7 F7 BbM7) and then a Gm region
    that restarts at EbM7 (EbM7 Aø7 D7 Gm)."""
    items = [
        ("ii7", B_FLAT), ("V7", B_FLAT), ("I7", B_FLAT),
        ("VI7", G_MINOR), ("iiø7", G_MINOR), ("V7", G_MINOR), ("i", G_MINOR),
    ]  # fmt: skip
    (tree,) = parse_with_modulation(items)
    assert tree.labels_sequence() == FIGURE_4_CHORDS
    keys = [leaf.key for leaf in tree.leaves()]
    assert keys == [B_FLAT] * 3 + [G_MINOR] * 4
    assert "18" not in _rules(tree)
    # Gm region is a rule-15 child (Gm = psi(tp, Bb)), restarting at EbM7
    gm = next(n for n in tree if n.label == "TR" and n.key == G_MINOR)
    assert gm.leaves()[0].chord.label == "EbM7"


def test_figure_5_bortnianski():
    """Figure 5 – Bortnianski, 'Tebe Poem':

        C C7 F D7 G E7 a F#o G(6/4-5/3) C

    The seventh chords and the F#o are secondary dominants to the following
    (per rule 17).
    The paper notes the sequence reduces to the functional
    progression F G Am at a deeper level.
    """
    toks = [
        "I", "V7/IV", "IV", "V7/V", "V", "V7/vi", "vi",
        "vii°/V", "V", "V", "I",
    ]  # fmt: skip
    tree = parse(toks, C_MAJOR)
    assert tree.roman_sequence() == [
        "I", "V7/IV", "IV", "V7/V", "V", "V7/vi", "vi",
        "vii°/V", "V", "V", "I",
    ]  # fmt: skip
    applied = [n for n in tree if n.rule == "17"]
    assert len(applied) == 4
    # the targets, in order: F, G, Am, G -- with F G Am forming the reduction
    assert [n.children[1].chord.label for n in applied] == [
        "F",
        "G",
        "Am",
        "G",
    ]
    assert [n.children[0].chord.label for n in applied][:3] == [
        "C7",
        "D7",
        "E7",
    ]


def test_pivot_chord_figure_3():
    G, D = Key.from_str("G"), Key.from_str("D")
    items = [("I", G), ("V", G), ("I", G, 1), ("IV", D, 1), ("V", D), ("I", D)]
    (tree,) = parse_with_modulation(items)
    pivots = [leaf for leaf in tree.leaves() if leaf.pivot_id == 1]
    assert len(pivots) == 2 and pivots[0].chord == pivots[1].chord
    assert pivots[0].key != pivots[1].key
    assert len(tree.leaves()) == 6
    assert len(tree.leaves(dedup_pivots=True)) == 5
    assert len(tree.chord_sequence()) == 5
    assert len(tree.roman_sequence()) == 6
    assert "=" in tree.to_forest()


def test_pivot_validation():
    G, D = Key.from_str("G"), Key.from_str("D")
    with pytest.raises(ParseError):  # only one occurrence
        parse_with_modulation([("I", G, 1), ("V", G), ("I", G)])
    with pytest.raises(ParseError):  # same key on both sides
        parse_with_modulation([("I", G), ("V", G, 1), ("I", G, 1)])
    with pytest.raises(ParseError):  # not adjacent
        parse_with_modulation([("I", G, 1), ("V", G), ("I", D, 1)])


def test_parse_piece_rule_1():
    tree = parse_piece([["I", "V", "I"], ["I", "IV", "V", "I"]], C_MAJOR)
    assert tree.rule == "1"
    assert [c.label for c in tree.children] == ["P", "P"]
    assert all(c.rule == "2" for c in tree.children)
    assert tree.roman_sequence() == ["I", "V", "I", "I", "IV", "V", "I"]
    with pytest.raises(ParseError):
        parse_piece([], C_MAJOR)


@pytest.mark.parametrize("seed", range(40))
def test_generate_parse_roundtrip_rules_1_and_18(seed):
    gen = Generator(
        random.Random(seed), p_fifth_seq=0.7, allow_modulation=False
    )
    generated = gen.generate_phrases(C_MAJOR, 2)
    assert generated.rule == "1"
    phrases = [[leaf.label for leaf in p.leaves()] for p in generated.children]
    parsed = parse_piece(
        phrases, C_MAJOR, fifth_sequences="prefer", min_fifth_chain=2
    )
    assert parsed.roman_sequence() == generated.roman_sequence()


# ---------------------------------------------------------------------------
# Bracket reader (Node.from_bracket) and layer matching (Node.matches)


def test_bracket_roundtrip_and_nltk():
    tree = parse(["I", "V7/IV", "IV", "V7/V", "V", "V", "I"], C_MAJOR)
    text = tree.to_bracket()
    assert Node.from_bracket(text).to_bracket() == text
    nltk = pytest.importorskip("nltk")
    assert nltk.Tree.fromstring(text) is not None


def test_bracket_pivot_roundtrip():
    G, D = Key.from_str("G"), Key.from_str("D")
    items = [("I", G), ("V", G), ("I", G, 1), ("IV", D, 1), ("V", D), ("I", D)]
    (tree,) = parse_with_modulation(items)
    text = tree.to_bracket()
    assert text.count("=1") == 2
    read = Node.from_bracket(text)
    assert [x.pivot_id for x in read.leaves()] == [
        x.pivot_id for x in tree.leaves()
    ]
    assert read.to_bracket() == text


def test_bracket_ellipsis_and_matches():
    tree = parse(["I", "IV", "V", "I"], C_MAJOR)
    full = Node.from_bracket(tree.to_bracket())
    assert tree.matches(full)
    top = Node.from_bracket("(piece[C] (TR[C] …))")
    assert tree.matches(top)
    assert not tree.matches(Node.from_bracket("(piece[C] (TR[G] …))"))
    assert not tree.matches(Node.from_bracket("(piece[C] (DR[C] …))"))
    assert Node.from_bracket("(TR[C] … …)").children[0].kind == "ellipsis"
    # a three-dot ASCII ellipsis and comments are accepted
    assert Node.from_bracket("(piece[C] (TR[C] ...)) ; a comment").children


def test_bracket_leaves_by_name_or_roman_numeral():
    tree = parse(["I", "V", "I"], C_MAJOR)
    by_name = Node.from_bracket("(piece[C] (TR[C] (DR[C] (d[C] G[C])) …))")
    assert not tree.matches(by_name)  # shape differs: just a sanity check
    leaf_name = Node.from_bracket("G[C]")
    leaf_roman = Node.from_bracket("V[C]")
    g_leaf = tree.leaves()[1]
    assert g_leaf.matches(leaf_name) and g_leaf.matches(leaf_roman)


def test_bracket_minor_key_and_errors():
    node = Node.from_bracket("(TR[Gm] i[Gm])")
    assert node.key == G_MINOR and node.children[0].chord.label == "Gm"
    for bad in ["(TR[C] I[C]", "TR", "(TR[C] I[C]) x", "(t I[C])", ")"]:
        with pytest.raises(ValueError):
            Node.from_bracket(bad)


# ---------------------------------------------------------------------------
# Rule 16 (change of mode) and Figure 6 (Waldstein), Analysis 1

WALDSTEIN_ANALYSIS_1 = """
; Figure 6, Analysis 1. Sounding chords: C D7 G Bb C F Fm G
; (C=C: one chord, derived twice (pivot =1); the figure's chord line shows it as C=C.)
(piece[C]
  (TR[C]
    (TR[C] (t[C] I[C]=1))                                   ; chord 1, alone
    (DR[C]
      (DR[C]
        (d[C]
          (TR[G]                                            ; psi(d, Cmaj) = G
            (DR[G]
              (SR[G] (s[G] IV[G]=1))                        ; C, 2nd occurrence
              (d[G] V7[G]))                                 ; D7
            (t[G] I[G]))))                                  ; G
      (DR[C]                                                ; rule 16 (at DR)
        (DR[Cm]
          (SR[Cm]
            (SR[Cm]
              (s[Cm]
                (s[C]                                       ; rule 16, back to C
                  (TR[F]                                    ; psi(s, Cmaj) = F
                    (DR[F]
                      (SR[F] (s[F] IV[F]))                  ; Bb
                      (d[F] V[F]))                          ; C
                    (t[F] I[F])))))                         ; F
            (SR[Cm] (s[Cm] iv[Cm])))                        ; Fm
          (d[Cm] V[Cm]))))))                                ; G
"""


def _waldstein_items():
    c, g, f, cm = (Key.from_str(x) for x in ("C", "G", "F", "c minor"))
    return [
        ("I", c, 1), ("IV", g, 1), ("V7", g), ("I", g),
        ("IV", f), ("V", f), ("I", f), ("iv", cm), ("V", cm),
    ]  # fmt: skip


def test_waldstein_figure_6_analysis_1():
    """Figure 6, Analysis 1: C=C pivot, G and F regions (rule 15), and a unary DR_C -> DR_Cm
    (rule 16 at region level) holding everything from Bb, with s_Cm -> s_C -> TR_F.
    """
    (tree,) = parse_with_modulation(_waldstein_items(), mode_change="DR")
    assert tree.matches(Node.from_bracket(WALDSTEIN_ANALYSIS_1))
    assert tree.chord_sequence()[3].label == "Bb"
    assert [c.label for c in tree.chord_sequence()] == [
        "C", "D7", "G", "Bb", "C", "F", "Fm", "G",
    ]  # fmt: skip
    assert len(tree.leaves()) == 9  # the pivot C is derived twice
    assert _rules(tree).count("16") == 2  # DR_C -> DR_Cm; s_Cm -> s_C


def test_mode_change_is_opt_in():
    with pytest.raises(ParseError):
        parse_with_modulation(_waldstein_items())


def test_mode_change_region_levels_and_simple_case():
    c, cm = Key.from_str("C"), Key.from_str("c minor")
    items = [("I", c), ("iv", cm), ("V", cm)]
    (tree,) = parse_with_modulation(items, mode_change="DR")
    assert tree.matches(
        Node.from_bracket(
            "(piece[C] (TR[C] (TR[C] (t[C] I[C])) (DR[C] (DR[Cm] …))))"
        )
    )
    # a region that cannot span the phase gives a ParseError, not a bad tree
    with pytest.raises(ParseError):
        parse_with_modulation(items + [("i", cm)], mode_change="DR")


def test_region_mode_change_rule_object():
    from amads.harmony.hierarchy.rules import region_mode_change_expansions

    (rhs,) = region_mode_change_expansions("DR", C_MAJOR)
    assert rhs.rule_id == "16"
    assert rhs.children[0].key == Key.from_str("c minor")
    assert rhs.children[0].label == "DR"
    with pytest.raises(ValueError):
        region_mode_change_expansions("t", C_MAJOR)
