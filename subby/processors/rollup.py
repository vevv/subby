from copy import copy
from datetime import timedelta

from subby.processors.base import BaseProcessor
from subby.subripfile import SubRipFile


def _rows(cue):
    """Only handle plain one- or two-row captions."""
    rows = cue.content.splitlines()
    if not rows or len(rows) > 2 or any(not row.strip() for row in rows):
        return []
    if '<' in cue.content or '{' in cue.content or cue.end <= cue.start:
        return []
    return rows


def _read_run(cues, start):
    """Follow the visible rows, recording each new piece of dialogue only once."""
    previous = _rows(cues[start])
    if not previous or not previous[-1].startswith('>> '):
        return start + 1, None

    turns = [copy(cues[start])]
    grew = rolled = False
    stop = start + 1
    while stop < len(cues):
        cue = cues[stop]
        gap = cue.start - cues[stop - 1].end
        # CommonIssuesFixer leaves 1 ms between consecutive cues.
        if not timedelta(0) <= gap <= timedelta(milliseconds=1):
            break
        current = _rows(cue)
        if not current or cue.proprietary != cues[start].proprietary:
            break

        if current == previous:
            pass  # The same screen was held for another frame.
        elif current[:-1] == previous[:-1] and current[-1].startswith(previous[-1]):
            turns[-1].content += current[-1][len(previous[-1]):]
            grew = True
        elif current[0] == previous[-1]:
            # The last row moved up. Only the new bottom row is fresh text.
            rolled |= len(previous) == 2
            if len(current) == 2:
                if current[1].startswith('>> '):
                    turn = copy(cue)
                    turn.content = current[1]
                    turns.append(turn)
                else:
                    turns[-1].content += ' ' + current[1]
        else:
            break

        turns[-1].end = cue.end
        previous = current
        stop += 1

    # Repetition or one shared row alone is not enough evidence of roll-up.
    return stop, turns if grew and rolled and len(turns) > 1 else None


class RollUpFixer(BaseProcessor):
    """Collapse streaming caption updates before stripping CC speaker markers."""

    def process(self, srt, language=None):
        result = SubRipFile()
        changed = False
        start = 0
        while start < len(srt):
            stop, turns = _read_run(srt, start)
            if turns is None:
                result.extend(copy(srt[i]) for i in range(start, stop))
            else:
                result.extend(turns)
                changed = True
            start = stop

        if changed:
            for index, cue in enumerate(result, 1):
                cue.index = index
        return result, changed
