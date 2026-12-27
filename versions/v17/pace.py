"""Position in the long take (left) and theatrical cut (right), in frames."""
from bisect import bisect_right

MARKS = (
    (0, 0), (90, 90), (238, 195), (550, 402), (607, 455),
    (718, 566), (965, 715), (1143, 876), (1260, 968), (1444, 1088),
    (1653, 1230), (1837, 1385), (1949, 1476), (2179, 1610),
    (2348, 1757), (2575, 1941), (2691, 2040), (2787, 2127),
    (3060, 2400)
)
OLD, NEW = zip(*MARKS)

def _convert(seconds, source, dest):
    frame = 60.0 * seconds
    i = min(len(source)-2, max(0, bisect_right(source, frame)-1))
    pos = (frame-source[i])/(source[i+1]-source[i])
    return (dest[i]+(dest[i+1]-dest[i])*pos)/60.

def to40(seconds):
    return _convert(seconds, OLD, NEW)

def to51(seconds):
    return _convert(seconds, NEW, OLD)
