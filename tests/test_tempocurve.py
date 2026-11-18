"""Tests for amads.time.tempocurve.py"""

__author__ = "Anirudh Subramanian"

from amads.core.basics import Note # remove later

from amads.io.pm_midi_import import pretty_midi_import
from amads.music import example

from amads.io.readscore import read_score
from tests.matlab_crosstesting_utils import load_json_results

from amads.time.tempocurve import tempo_curve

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
    """Tests tempocurve on the sarabande track"""

    score = read_score(example.fullpath("midi/tempo.mid"), "midi")

    # there is an issue in the the thousanths place for the onsets of tempo.mid,
    # so we round them to get the intended value
    for x in score.find_all(Note):
        x.onset = round(x.onset)

    tc = tempo_curve(score)
    assert tc == EXPECTED_TEMPO # number precision is bad

def test_tempocurve_tempochange():
    """Tests tempocurve on the sarabande track"""

    score = read_score(example.fullpath("midi/tempochange.mid"), "midi")

    tc = tempo_curve(score)
    assert tc == EXPECTED_TEMPOCHANGE