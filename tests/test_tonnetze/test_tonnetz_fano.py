"""
Tests for the Fano plane and Rietsch's Fano tonnetz.
"""

import itertools

import pytest

from amads.harmony.tonnetze.fano import (
    DiatonicSeventhChords,
    FanoPlane,
    diatonic_seventh_chord_degrees,
    diatonic_seventh_chords,
    scale_degree_pitch_class,
)
from amads.harmony.tonnetze.fano_tonnetz import TRANSITIONAL_LINES, FanoTonnetz

POINTS = FanoPlane.points
LINES = FanoPlane.lines
ALL_FACES = [tuple(sorted(t)) for t in LINES + TRANSITIONAL_LINES]


def _pair_counts(triples):
    counts = {}
    for triple in triples:
        for pair in itertools.combinations(sorted(triple), 2):
            counts[pair] = counts.get(pair, 0) + 1
    return counts


# ---------------------------------------------------------------------------
# Fano plane


def test_fano_plane_axioms():
    assert len(POINTS) == len(LINES) == 7
    assert all(len(line) == 3 for line in LINES)
    # any two points lie on exactly one line
    assert set(_pair_counts(LINES).values()) == {1}
    assert len(_pair_counts(LINES)) == 21
    # any two lines meet in exactly one point
    for a, b in itertools.combinations(LINES, 2):
        assert len(a & b) == 1
    # each point is on 3 lines
    assert all(sum(p in line for line in LINES) == 3 for p in POINTS)


def test_fano_plane_methods():
    fano = FanoPlane()
    assert fano.line_through("C", "E") == frozenset("CEB")
    assert fano.point_of_intersection(frozenset("ACG"), frozenset("AEF")) == "A"
    with pytest.raises(ValueError):
        fano.line_through("A", "A")
    with pytest.raises(ValueError):
        fano.point_of_intersection(LINES[0], LINES[0])


def test_scale_degrees_and_seventh_chords():
    assert [scale_degree_pitch_class(d, 0) for d in range(1, 8)] == [
        0, 2, 4, 5, 7, 9, 11,
    ]  # fmt: skip
    assert scale_degree_pitch_class(3, 7) == 11
    for bad in (0, 8):
        with pytest.raises(ValueError):
            scale_degree_pitch_class(bad, 0)
    assert diatonic_seventh_chord_degrees(1) == {1, 3, 7}
    assert diatonic_seventh_chord_degrees(7) == {7, 2, 6}  # wraps
    # the 7 chords, in degrees, are exactly the 7 lines of the plane
    as_lines = {
        frozenset(
            next(p for p, d in FanoPlane.degree_of_point.items() if d == deg)
            for deg in chord
        )
        for chord in diatonic_seventh_chords()
    }
    assert as_lines == set(LINES)


@pytest.mark.parametrize("tonic", range(12))
def test_completion_all_pairs_every_key(tonic):
    chords = DiatonicSeventhChords(tonic)
    scale = {scale_degree_pitch_class(d, tonic) for d in range(1, 8)}
    all_chords = [chords.chord(r) for r in range(1, 8)]
    for a, b in itertools.combinations(sorted(scale), 2):
        found = chords.completion(a, b)
        assert {a, b} <= found
        assert all_chords.count(found) == 1
    for a, b in itertools.combinations(all_chords, 2):
        assert len(a & b) == 1
    outside = next(pc for pc in range(12) if pc not in scale)
    with pytest.raises(ValueError):
        chords.completion(outside, tonic)


# ---------------------------------------------------------------------------
# The transitional triples and the closed surface


def test_transitional_lines_form_a_second_fano_plane():
    assert len(TRANSITIONAL_LINES) == 7
    assert set(_pair_counts(TRANSITIONAL_LINES).values()) == {1}
    for a, b in itertools.combinations(TRANSITIONAL_LINES, 2):
        assert len(a & b) == 1
    assert not set(TRANSITIONAL_LINES) & set(LINES)  # disjoint
    # together every pair of points is used exactly twice
    counts = _pair_counts(LINES + TRANSITIONAL_LINES)
    assert len(counts) == 21 and set(counts.values()) == {2}


def _vertex_link_is_one_cycle(faces, vertex):
    edges = [tuple(v for v in f if v != vertex) for f in faces if vertex in f]
    adjacent = {}
    for a, b in edges:
        adjacent.setdefault(a, []).append(b)
        adjacent.setdefault(b, []).append(a)
    if any(len(n) != 2 for n in adjacent.values()):
        return False
    seen, stack = {edges[0][0]}, [edges[0][0]]
    while stack:
        for nxt in adjacent[stack.pop()]:
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return len(seen) == len(adjacent)


def _is_orientable(faces):
    def directed(f):
        return {(f[0], f[1]), (f[1], f[2]), (f[2], f[0])}

    oriented = {0: faces[0]}
    todo = [0]
    while todo:
        i = todo.pop()
        for j, f in enumerate(faces):
            if j == i or len(set(faces[i]) & set(f)) != 2:
                continue
            candidate = next(
                c
                for c in (f, (f[1], f[0], f[2]))
                if not directed(oriented[i]) & directed(c)
            )
            if j in oriented and oriented[j] != candidate:
                return False
            if j not in oriented:
                oriented[j] = candidate
                todo.append(j)
    return len(oriented) == len(faces)


def test_triangulation_is_an_orientable_torus():
    assert len(ALL_FACES) == 14
    edges = {
        frozenset(e) for f in ALL_FACES for e in itertools.combinations(f, 2)
    }
    assert (
        len(POINTS) - len(edges) + len(ALL_FACES) == 0
    )  # Euler characteristic
    for vertex in POINTS:
        assert _vertex_link_is_one_cycle(ALL_FACES, vertex)  # a closed surface
    assert _is_orientable(ALL_FACES)  # torus, not a Klein bottle


# ---------------------------------------------------------------------------
# FanoTonnetz

# Regression, not an independent check: the 7 transitional pitch-class sets in C major
# as currently encoded. To be confirmed against Rietsch (2024), Figure 4.
TRANSITIONAL_C_MAJOR = {
    frozenset(s)
    for s in (
        (7, 9, 11),  # G A B
        (0, 5, 9),  # C F A
        (2, 4, 9),  # D E A
        (0, 2, 11),  # C D B
        (4, 5, 11),  # E F B
        (0, 4, 7),  # C E G
        (2, 5, 7),  # D F G
    )
}


def test_fano_tonnetz_structure():
    tonnetz = FanoTonnetz(0)
    assert len(tonnetz.faces) == 14
    assert len(tonnetz.diatonic_seventh_chord_faces) == 7
    assert len(tonnetz.transitional_faces) == 7
    chords = DiatonicSeventhChords(0)
    assert {
        tonnetz.face_pitch_classes(f)
        for f in tonnetz.diatonic_seventh_chord_faces
    } == {chords.chord(r) for r in range(1, 8)}
    assert {
        tonnetz.face_pitch_classes(f) for f in tonnetz.transitional_faces
    } == TRANSITIONAL_C_MAJOR


def test_fano_tonnetz_faces_alternate_kinds():
    tonnetz = FanoTonnetz(0)
    for face in tonnetz.diatonic_seventh_chord_faces:
        neighbors = tonnetz.neighbors(face)
        assert len(neighbors) == 3
        assert all(n in tonnetz.transitional_faces for n in neighbors.values())
    for face in tonnetz.transitional_faces:
        neighbors = tonnetz.neighbors(face)
        assert len(neighbors) == 3
        assert all(
            n in tonnetz.diatonic_seventh_chord_faces
            for n in neighbors.values()
        )
        # neighbouring faces share 2 pitch classes
        for n in neighbors.values():
            assert (
                len(
                    tonnetz.face_pitch_classes(face)
                    & tonnetz.face_pitch_classes(n)
                )
                == 2
            )


@pytest.mark.parametrize("tonic", range(12))
def test_fano_tonnetz_transposes(tonic):
    base, shifted = FanoTonnetz(0), FanoTonnetz(tonic)
    assert shifted.faces == base.faces
    for face in base.faces:
        assert shifted.face_pitch_classes(face) == frozenset(
            (pc + tonic) % 12 for pc in base.face_pitch_classes(face)
        )
    assert FanoTonnetz(tonic + 12).tonic == tonic


def test_each_pitch_class_is_in_six_faces():
    tonnetz = FanoTonnetz(0)
    for pc in (0, 2, 4, 5, 7, 9, 11):
        assert (
            sum(pc in tonnetz.face_pitch_classes(f) for f in tonnetz.faces) == 6
        )
