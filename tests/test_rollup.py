from datetime import timedelta

import pytest
from click.testing import CliRunner
from srt import Subtitle

from subby import CommonIssuesFixer, RollUpFixer, SDHStripper, SubRipFile
from subby.cli import main


SCREENS = [
    '(laughing)\n>> We have',
    '(laughing)\n>> We have our',
    '(laughing)\n>> We have our',
    '>> We have our\nbags.',
    'bags.\n>> You',
    'bags.\n>> You do?',
    '>> You do?',
    '>> You do?\n>> Yes.',
]
EXPECTED = ['(laughing)\n>> We have our bags.', '>> You do?', '>> Yes.']


def screens(texts=SCREENS):
    step = timedelta(milliseconds=250)
    return SubRipFile([
        Subtitle(i + 1, i * step, (i + 1) * step, text)
        for i, text in enumerate(texts)
    ])


@pytest.mark.parametrize('mend_first', [False, True])
def test_roll_up_keeps_the_first_appearance_of_each_turn(mend_first):
    source = screens()
    if mend_first:
        source, _ = CommonIssuesFixer().from_srt(source)
    before = source.export()
    result, changed = RollUpFixer().from_srt(source)
    assert source.export() == before
    assert changed
    assert [cue.content for cue in result] == EXPECTED
    assert [cue.index for cue in result] == [1, 2, 3]
    assert [cue.start.total_seconds() for cue in result] == [0, 1, 1.75]
    gap = timedelta(milliseconds=int(mend_first))
    assert result[0].end + gap == result[1].start
    assert result[1].end + gap == result[2].start
    assert result[-1].end == source[-1].end
    assert RollUpFixer().from_srt(result) == (result, False)
    stripped, _ = SDHStripper().from_srt(result)
    assert [cue.content for cue in stripped] == ['We have our bags.', 'You do?', 'Yes.']


@pytest.mark.parametrize('lines', [
    [],
    ['>> Yes.', '>> Yes.', '>> Yes.'],
    ['>> You', '>> You called?', '>> I did.'],
    ['>> Tell me.\n>> Yes?', '>> Yes?\n>> What is it?'],
    ['We have', 'We have our', 'We have our\nbags.', 'bags.\nYes.'],
    ['>> A', '>> All', '>> All\nright.'],
    ['>> We', '>> We have', '>> We have\nour\nbags.', 'bags.\n>> Yes.'],
    ['>> We', '>> We have', '>> We have\n<i>bags.</i>', '<i>bags.</i>\n>> Yes.'],
])
def test_ordinary_or_ambiguous_subtitles_are_unchanged(lines):
    source = screens(lines)
    assert RollUpFixer().from_srt(source) == (source, False)


@pytest.mark.parametrize('adjustment', [-1, 50])
def test_does_not_join_across_overlaps_or_gaps(adjustment):
    source = screens(SCREENS[:5])
    source[3].start += timedelta(milliseconds=adjustment)
    assert RollUpFixer().from_srt(source) == (source, False)


def test_separate_runs_do_not_change_intervening_dialogue():
    source = screens(SCREENS + ['Keep this cue.'] + SCREENS)
    result, changed = RollUpFixer().from_srt(source)
    assert changed
    assert [cue.content for cue in result] == EXPECTED + ['Keep this cue.'] + EXPECTED
    assert result[3].start == source[len(SCREENS)].start
    assert result[3].end == source[len(SCREENS)].end


def test_cli_accepts_srt_and_keeps_original(tmp_path):
    src = tmp_path / 'film.srt'
    screens().save(src)
    before = src.read_bytes()
    result = CliRunner().invoke(main, ['process', str(src), 'collapse-rollup'])
    assert result.exit_code == 0, result.output
    assert src.read_bytes() == before
    out = tmp_path / 'film_collapsed.srt'
    converted = SubRipFile.from_string(out.read_text(encoding='utf-8'))
    assert [cue.content for cue in converted] == EXPECTED
    second = CliRunner().invoke(main, ['process', str(out), 'collapse-rollup'])
    assert second.exit_code == 0, second.output
    assert not (tmp_path / 'film_collapsed_collapsed.srt').exists()
