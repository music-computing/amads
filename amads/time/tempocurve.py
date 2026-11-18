from amads.core.basics import Score

import numpy as np

__author__ = "Anirudh Subramanian"

def tempo_curve(score: Score) -> list[float]:    
    """
    Calculates the tempo curve based on onset times for each Note

    Say something about ntoes with concurrent onsets

    [finish this documentation]
    
    Parameters
    ----------
    score : Score
        The score to compute the tempo curve of
    
    Return 
    ------
    list[float]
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