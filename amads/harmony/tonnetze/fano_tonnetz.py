"""
The 7 "transitional" triads of Rietsch's Fano tonnetz.

Together with `FanoPlane.lines`,
these are the 14 triangular faces of a
triangulation of the torus by the complete graph on the Fano plane's 7
points, following Rietsch (2024), Section 5.

`FanoPlane.lines` alone does not triangulate a closed surface:
each of its 21 point-pairs is used exactly once, so a second,
disjoint Steiner triple system on the same 7 points is needed to cover each pair a second time.
The Fano plane is the unique Steiner triple system on 7 points up to relabelling,
so this second system is necessarily some other labelling of the same plane.

There are 8 such labellings whose lines are disjoint from `FanoPlane.lines`
and which give a valid, connected, orientable triangulation of a genus-1 surface,
i.e. a torus rather than a Klein bottle,
all other Euler-characteristic-0 alternatives having been ruled out computationally.
See Rietsch (2024)'s Figure 4: a hexagonal tiling pattern.
We cross-check against 4 independently identified transitional triangles, uniquely
matching only this one of the 8 valid candidates.


There are 8 such labellings whose lines are disjoint from `FanoPlane.lines`.
All 8 give a connected, orientable triangulation of a torus (none gives a Klein bottle),
and all 8 are equivalent under the 168 symmetries of the Fano plane.
That said, they differ musically in that pitch-class labels break the symmetry.
The choice made here is the one matching Rietsch (2024), Figure 4,
determined from a description of that figure's hexagonal tiling pattern,
and cross-checked against 4 independently identified transitional triangles,
which only this one of the 8 candidates matches.
See `tests/test_tonnetze/test_tonnetz_fano.py`
for a demo and test of these structural facts.

"""

from typing import Tuple

from amads.harmony.tonnetze.base import Face, Tonnetz
from amads.harmony.tonnetze.fano import FanoPlane, scale_degree_pitch_class

__author__ = "Mark Gotham"

TRANSITIONAL_LINES: Tuple[frozenset, ...] = (
    frozenset("ABG"),
    frozenset("ACF"),
    frozenset("ADE"),
    frozenset("BCD"),
    frozenset("BEF"),
    frozenset("CEG"),
    frozenset("DFG"),
)


class FanoTonnetz(Tonnetz):
    """
    Rietsch's Fano tonnetz: a vertex tonnetz on a torus.

    14 triangular faces, one per point-triple,
    on the 7 points of the Fano plane.
    7 of the faces are the plane's 7 lines, the diatonic seventh chords in
    shell voicing (see `FanoPlane`).
    The other 7 are new "transitional" triads, each sharing 2 pitch classes
    with each of its 3 neighbouring diatonic-seventh-chord faces, following
    Rietsch (2024), Section 5.

    The underlying construction is due to Heawood:
    his trivalent graph tiles the torus into 7 hexagons;
    its dual (whose vertices are the hexagons' centers)
    is an embedding of the complete graph on 7 vertices.

    Since the Heawood graph is trivalent, this dual embedding triangulates
    the torus, giving 14 triangular faces.
    Labeling the Fano plane's 7 points by the pitch classes of a major
    scale then gives a tonnetz (as in `FanoPlane`).

    Parameters
    ----------
    tonic : int
        The pitch class, 0-11, of the major key's tonic.

    Attributes
    ----------
    tonic : int
        The tonic, reduced to 0-11.
    diatonic_seventh_chord_faces : Tuple[Tuple[str, ...], ...]
        The 7 faces representing diatonic seventh chords.
    transitional_faces : Tuple[Tuple[str, ...], ...]
        The 7 transitional faces.

    Examples
    --------
    >>> tonnetz = FanoTonnetz(tonic=0)
    >>> len(tonnetz.faces)
    14
    >>> len(tonnetz.diatonic_seventh_chord_faces)
    7

    The 7 diatonic-seventh-chord faces match `DiatonicSeventhChords` exactly.

    >>> from amads.harmony.tonnetze.fano import DiatonicSeventhChords
    >>> chords = DiatonicSeventhChords(tonic=0)
    >>> all(
    ...     tonnetz.face_pitch_classes(face) in [chords.chord(r) for r in range(1, 8)]
    ...     for face in tonnetz.diatonic_seventh_chord_faces
    ... )
    True

    Crossing an edge from a diatonic seventh chord always reaches a
    transitional triad, and vice versa, since the 2 kinds alternate.

    >>> ceb = tonnetz.faces_containing(chords.chord(1))[0]  # C E B, tonic major 7
    >>> all(n in tonnetz.transitional_faces for n in tonnetz.neighbors(ceb).values())
    True

    References
    ----------
    [1] Konstanze Rietsch (2024).
    Triads based on diatonic seventh chords and the Fano plane.
    """

    def __init__(self, tonic: int):
        self.tonic = tonic % 12
        fano = FanoPlane()
        vertex_labels = {
            point: scale_degree_pitch_class(degree, self.tonic)
            for point, degree in fano.degree_of_point.items()
        }
        faces: Tuple[Face, ...] = tuple(
            tuple(sorted(line)) for line in fano.lines + TRANSITIONAL_LINES
        )
        super().__init__(faces, vertex_labels=vertex_labels)

        self.diatonic_seventh_chord_faces = tuple(
            face for face in self.faces if frozenset(face) in fano.lines
        )
        self.transitional_faces = tuple(
            face for face in self.faces if frozenset(face) in TRANSITIONAL_LINES
        )


if __name__ == "__main__":
    import doctest

    doctest.testmod()
