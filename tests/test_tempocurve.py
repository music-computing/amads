"""Tests for amads.time.tempocurve.py"""

__author__ = "Anirudh Subramanian"

from amads.core.basics import Note
from amads.music import example
from amads.io.readscore import read_score
from amads.time.tempocurve import tempo_curve


# result obtained from MIDI toolbox
EXPECTED_TEMPO = [
    None,
    100,
    100,
    100,
    110,
    110,
    110,
    90,
    90,
    90,
    120,
    120,
    120,
    100,
    100,
    110
]


# result obtained from MIDI toolbox
EXPECTED_TEMPOCHANGE = [
    None,
    120,
    120,
    120,
    120,
    60,
    60,
    60,
    60
]


def test_tempocurve_tempo():
    """Tests tempocurve on tempo.mid"""

    score = read_score(example.fullpath("midi/tempo.mid"), "midi")

    # there is an issue in reading the thousanths place for the onsets of
    # tempo.mid, so we round here to get the intended value as in the MIDI
    for x in score.find_all(Note):
        x.onset = round(x.onset)

    tc = tempo_curve(score)
    assert tc == EXPECTED_TEMPO


def test_tempocurve_tempochange():
    """Tests tempocurve on the tempochange.mid"""

    score = read_score(example.fullpath("midi/tempochange.mid"), "midi")

    tc = tempo_curve(score)
    assert tc == EXPECTED_TEMPOCHANGE
