"""
Fano plane.
See main module notes at `tonnetze/base.py`

"""

__author__ = "Mark Gotham"

from typing import Dict, FrozenSet, Tuple

from amads.core.chord import MAJOR_SCALE as MAJOR_SCALE_STEPS


def scale_degree_pitch_class(degree: int, tonic: int) -> int:
    """
    Returns the pitch class of a major-scale degree in a given key.

    Parameters
    ----------
    degree : int
        A scale degree, 1-7, where 1 is the tonic.
    tonic : int
        The pitch class, 0-11, of the key's tonic.

    Examples
    --------
    The third degree of C major is E.

    >>> scale_degree_pitch_class(3, tonic=0)
    4

    The third degree of G major is B.

    >>> scale_degree_pitch_class(3, tonic=7)
    11
    """
    if degree not in range(1, 8):
        raise ValueError("degree must be between 1 and 7.")
    return (tonic + MAJOR_SCALE_STEPS[degree - 1]) % 12


def diatonic_seventh_chord_degrees(root: int) -> FrozenSet[int]:
    """
    Returns the scale degrees of a diatonic seventh chord in shell voicing.

    Shell voicing means root, third and seventh, with the fifth omitted,
    as in Rietsch (2024), Section 1.
    Degrees wrap within 1-7,
    so the seventh above scale degree 1 is degree 7, not degree 8.

    Parameters
    ----------
    root : int
        The chord's root, as a scale degree, 1-7.

    Examples
    --------
    The chord rooted on scale degree 1 spans degrees 1, 3 and 7.

    >>> sorted(diatonic_seventh_chord_degrees(1))
    [1, 3, 7]
    """

    def wrap(degree: int) -> int:
        return (degree - 1) % 7 + 1

    return frozenset({root, wrap(root + 2), wrap(root - 1)})


def diatonic_seventh_chords() -> Tuple[FrozenSet[int], ...]:
    """
    Returns the scale degrees of all 7 diatonic seventh chords,
    one per root, roots 1 through 7.

    Examples
    --------
    >>> len(diatonic_seventh_chords())
    7
    """
    return tuple(diatonic_seventh_chord_degrees(root) for root in range(1, 8))


class FanoPlane:
    """
    The Fano plane, the finite projective plane of order 2,
    constructed exactly as drawn in Rietsch (2024), Figure 1.

    7 points, 7 lines, each line a set of 3 points.
    Any two points lie on a unique line.
    Any two lines meet in a unique point.

    Figure 1 draws an outer equilateral triangle with vertices A, C, E,
    A at the apex, C and E on the base.
    The base CE is bisected by B, the side AC by G, the side AE by F.
    A seventh point, D, sits at the center, joined to every other point.
    A circle passes through the three edge midpoints, F, G and B.
    This gives the plane's 7 lines directly:
    the 3 sides of the triangle, ACG, AEF and CEB,
    the 3 medians through the center, ABD, CFD and EGD,
    and the circle, FGB.

    Rietsch labels the 7 points with the 7 natural note names,
    since the C-major scale is exactly the natural notes.
    In terms of scale degrees, 1 being the tonic, this is
    C=1, D=2, E=3, F=4, G=5, A=6, B=7,
    so that the 7 lines read, as diatonic seventh chords,
    CEB, DFC, EGD, FAE, GBF, ACG and BDA,
    matching Rietsch (2024), Section 1, exactly.

    Attributes
    ----------
    points : Tuple[str, ...]
        The 7 points, the letters "A" through "G".
    lines : Tuple[FrozenSet[str], ...]
        The 7 lines, each a `frozenset` of 3 points.

    Examples
    --------
    >>> fano = FanoPlane()
    >>> len(fano.lines)
    7
    >>> sorted(fano.line_through("C", "E"))
    ['B', 'C', 'E']

    The 3 sides of the outer triangle are the tonic, lydian and relative
    minor seventh chords, as stated in Rietsch (2024), Section 1.

    >>> frozenset("ACG") in fano.lines  # the relative minor seventh, ACG
    True

    The circle FGB is the dominant seventh chord.

    >>> frozenset("FGB") in fano.lines
    True

    Any two lines meet in a unique point.

    >>> fano.point_of_intersection(frozenset("ACG"), frozenset("AEF"))
    'A'

    References
    ----------
    [1] Konstanze Rietsch (2024).
    Triads based on diatonic seventh chords and the Fano plane. Preprint.
    """

    points: Tuple[str, ...] = ("A", "B", "C", "D", "E", "F", "G")

    lines: Tuple[FrozenSet[str], ...] = (
        frozenset("ACG"),  # side A-C, via midpoint G
        frozenset("AEF"),  # side A-E, via midpoint F
        frozenset("CEB"),  # side C-E, via midpoint B
        frozenset("ABD"),  # median from A, through center D, to midpoint B
        frozenset("CFD"),  # median from C, through center D, to midpoint F
        frozenset("EGD"),  # median from E, through center D, to midpoint G
        frozenset("FGB"),  # circle through the three edge midpoints
    )

    degree_of_point: Dict[str, int] = {
        "C": 1,
        "D": 2,
        "E": 3,
        "F": 4,
        "G": 5,
        "A": 6,
        "B": 7,
    }
    """
    The scale degree, 1-7, played by each point,
    independent of key.
    Follows from Rietsch labeling points by their C-major note names,
    since a natural note's letter name is already its C-major scale degree.
    """

    def line_through(self, a: str, b: str) -> FrozenSet[str]:
        """
        Returns the unique line through two distinct points.

        Examples
        --------
        >>> sorted(FanoPlane().line_through("A", "C"))
        ['A', 'C', 'G']
        """
        if a == b:
            raise ValueError("a and b must be distinct points.")
        (line,) = (line for line in self.lines if a in line and b in line)
        return line

    def point_of_intersection(
        self, line_a: FrozenSet[str], line_b: FrozenSet[str]
    ) -> str:
        """
        Returns the unique point common to two distinct lines.

        Examples
        --------
        >>> fano = FanoPlane()
        >>> fano.point_of_intersection(fano.lines[0], fano.lines[1])
        'A'
        """
        common = line_a & line_b
        if len(common) != 1:
            raise ValueError(
                "Lines must be distinct and share exactly one point."
            )
        return next(iter(common))


class DiatonicSeventhChords:
    """
    The diatonic seventh chords of a major key, viewed through the Fano plane.

    Wraps a `FanoPlane`, together with the diatonic labeling and a chosen tonic,
    giving pitch-class-level access to Rietsch's two main observations,
    from Rietsch (2024), Section 2:
    any two notes of the scale lie in a unique diatonic seventh chord,
    and any two diatonic seventh chords share exactly one pitch class.

    Parameters
    ----------
    tonic : int
        The pitch class, 0-11, of the major key's tonic.

    Examples
    --------
    In C major, the seven diatonic seventh chords match those given in
    Rietsch (2024), Section 1: CEB, DFC, EGD, FAE, GBF, ACG, BDA.

    >>> chords = DiatonicSeventhChords(tonic=0)
    >>> note_names = {0: "C", 2: "D", 4: "E", 5: "F", 7: "G", 9: "A", 11: "B"}
    >>> for root_degree in range(1, 8):
    ...     pcs = sorted(chords.chord(root_degree))
    ...     print("".join(note_names[pc] for pc in pcs))
    CEB
    CDF
    DEG
    EFA
    FGB
    CGA
    DAB

    Each line is printed with "lowest" PC first instead of root-third-seventh,
    but reads the same as the chords above: i.e. CDF is the same pitch content as DFC.

    Given any two notes of the scale, find the unique chord containing both,
    Rietsch's completion map.
    C and A, pitch classes 0 and 9, complete to ACG.

    >>> sorted(chords.completion(0, 9))
    [0, 7, 9]

    Any two of the seven chords share exactly one pitch class.

    >>> len(chords.chord(1) & chords.chord(5))
    1

    References
    ----------
    [1] Konstanze Rietsch (2024).
    Triads based on diatonic seventh chords and the Fano plane. Preprint.
    """

    def __init__(self, tonic: int):
        self.tonic = tonic % 12
        self._fano = FanoPlane()
        self._degree_of_point = self._fano.degree_of_point
        self._point_of_degree = {
            degree: point for point, degree in self._degree_of_point.items()
        }

    def scale_degree_pitch_class(self, degree: int) -> int:
        """
        Returns the pitch class of a scale degree, 1-7, in this key.
        """
        return scale_degree_pitch_class(degree, self.tonic)

    def pitch_class_scale_degree(self, pitch_class: int) -> int:
        """
        Returns the scale degree, 1-7, of a pitch class in this key.

        Raises
        ------
        ValueError
            If the pitch class does not belong to this key's scale.
        """
        for degree in range(1, 8):
            if self.scale_degree_pitch_class(degree) == pitch_class % 12:
                return degree
        raise ValueError(f"Pitch class {pitch_class} is not in this key.")

    def chord(self, root_degree: int) -> FrozenSet[int]:
        """
        Returns the pitch classes of the diatonic seventh chord
        rooted on the given scale degree, 1-7, in shell voicing.
        """
        degrees = diatonic_seventh_chord_degrees(root_degree)
        return frozenset(self.scale_degree_pitch_class(d) for d in degrees)

    def completion(
        self, pitch_class_a: int, pitch_class_b: int
    ) -> FrozenSet[int]:
        """
        Finds the unique diatonic seventh chord containing two given pitch classes.

        Both pitch classes must belong to this key's scale.
        This is Rietsch's completion map,
        found via the unique line through two points of the Fano plane.
        """
        degree_a = self.pitch_class_scale_degree(pitch_class_a)
        degree_b = self.pitch_class_scale_degree(pitch_class_b)
        point_a = self._point_of_degree[degree_a]
        point_b = self._point_of_degree[degree_b]
        line = self._fano.line_through(point_a, point_b)
        return frozenset(
            self.scale_degree_pitch_class(self._degree_of_point[point])
            for point in line
        )


if __name__ == "__main__":
    import doctest

    doctest.testmod()
