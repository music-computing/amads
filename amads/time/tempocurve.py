from amads.core.basics import Score

import numpy as np

__author__ = "Anirudh Subramanian"

def tempo_curve(score: Score) -> list[float | None]:    
    """
    Calculates the tempo curve for a score based on the onsets of its
    notes.

    The tempo curve represents the tempo throughout a Score, with a
    tempo value calculated for each interonset interval (IOI). These
    values are combined to form a continuous representation of
    how the tempo changes throughout the Score.

    Pairs of notes with simultaneous onsets (IOI = 0) are assigned the
    tempo of the preceding nonzero interonset interval, as no
    tempo can be calculated from concurrent onsets.

    The first element of the tempo curve will always be None,
    consistent with the MIDI Toolbox implementation, as a singular
    onset has no inherent tempo. It follows that notes that have
    simultaneous onsets with the first note will also be assigned
    a tempo of None.
        
    Parameters
    ----------
    score : Score
        The score to compute the tempo curve of
    
    Returns
    -------
    list[float | None]
        Tempo curve of the score, containing the tempo of each note
    """

    # 1. Calculate the differences in onsets between adjacent notes, in beats and in seconds
    score_seconds = score.copy()
    score_seconds.convert_to_seconds()
    notes_secs = score_seconds.get_sorted_notes()
    notes_beats = score.get_sorted_notes()

    delta_secs = [notes_secs[i + 1].onset - notes_secs[i].onset for i in range(len(notes_secs) - 1)]
    delta_beats = [notes_beats[i + 1].onset - notes_beats[i].onset for i in range(len(notes_beats) - 1)]

    # 2. Identify the BPM of all segments (adjacent notes with non-overlapping onsets)
    SECONDS_IN_MINUTE = 60
    idx = [i for i in range(len(delta_secs)) if delta_secs[i] > 0]
    bpm = [SECONDS_IN_MINUTE / (delta_secs[i] / delta_beats[i]) for i in idx]

    # 3. Extrapolate the tempo of each pair of notes
    tempo = np.zeros(len(delta_secs))
    tempo[0] = bpm[0]
    for i in range(len(bpm) - 1):
        tempo[idx[i]:idx[i + 1]] = bpm[i]
    tempo[idx[len(idx) - 1]:] = bpm[-1]
    tempo = tempo.tolist()
    tempo = [round(x, 3) for x in tempo]
    tempo.insert(0, None)

    return tempo
