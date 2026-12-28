"""Film time and story time. The shots, sounds and music are written in story time; the film plays it with two stretches of slow motion
(pink -> ball, blue -> cat) and leaves out 2.4+.8 .. 4.2 of the story.   python timing.py  prints the cuts of the film"""
import numpy as np
CUTS = [0, 144, 252, 348, 492, 648, 762, 912, 1092, 1272, 1488, 1668, 1872, 2040, 2208, 2346, 2400]        # story frames
STORY = [0, 144, 252, 681, 697, 919, 955, 2400]
FILM = [0, 144, 192, 621, 667, 889, 955, 2400]
def content(f):
    """film frame -> (story frame, speed)"""
    if f < 192: return float(f), 1.
    i = int(np.searchsorted(FILM, f, 'right') - 1); i = min(i, len(FILM) - 2); k = (STORY[i + 1] - STORY[i]) / (FILM[i + 1] - FILM[i]); return STORY[i] + (f - FILM[i]) * k, k
def W(t): return np.interp(np.asarray(t, 'f8') * 60, STORY, FILM) / 60 if np.ndim(t) else float(np.interp(t * 60, STORY, FILM) / 60)     # story seconds -> film seconds
def Wi(t): return float(np.interp(t * 60, FILM, STORY) / 60)
FILM_CUTS = [int(round(W(c / 60) * 60)) for c in CUTS]
if __name__ == '__main__': print(FILM_CUTS, [round(c / 60, 2) for c in FILM_CUTS])
