from datetime import timedelta

import pytest
from click.testing import CliRunner

from subby import SDHStripper, SubRipFile
from subby.cli import main


SOURCE = '''1
00:00:01,000 --> 00:00:02,000
[footsteps]

2
00:00:03,050 --> 00:00:04,400
{\\an8}[door opens]
Where are you?

3
00:00:05,000 --> 00:00:06,000
<i>♪ ♪</i>

4
00:00:07,000 --> 00:00:08,010
<i>>> Right here.</i>
'''


def test_strip_keeps_timing_and_tags_without_modifying_source():
    original = SubRipFile.from_string(SOURCE)
    before = original.export()
    stripper = SDHStripper()
    result, changed = stripper.from_srt(original)

    assert changed
    assert original.export() == before
    assert [cue.index for cue in result] == [1, 2]
    assert [cue.content for cue in result] == [r'{\an8}Where are you?', '<i>Right here.</i>']
    assert [(cue.start, cue.end) for cue in result] == [
        (original[1].start, original[1].end),
        (original[3].start, original[3].end),
    ]

    again, changed = stripper.from_srt(result)
    assert not changed
    assert again == result


@pytest.mark.parametrize('content', [
    'What the [bleep] is that?',
    'What the (bleep) is that?',
    '♪ Hold on ♪',
    'See you at 12:30.',
    'The result is 4 >> 1.',
])
def test_leave_dialogue_and_literal_markers_alone(content):
    result, changed = SDHStripper().from_string(f'1\n00:00:01,000 --> 00:00:02,000\n{content}\n')
    assert not changed
    assert result[0].content == content


def test_extra_regexes_work_on_individual_lines_and_can_remove_a_cue():
    source = '''1
00:00:01,000 --> 00:00:02,000
END CARD

2
00:00:03,000 --> 00:00:04,000
>> Where?
CAMERA 2 - Here.'''
    stripper = SDHStripper(extra_regexes=[r'^END CARD$', r'^CAMERA \d+ - '])
    result, changed = stripper.from_string(source)
    assert changed
    cue, = result
    assert cue.index == 1
    assert cue.start == timedelta(seconds=3)
    assert cue.content == 'Where?\nHere.'


def test_strip_sdh_cli_only_writes_when_changed(tmp_path):
    source = tmp_path / 'movie.srt'
    source.write_bytes(SOURCE.encode('utf-8'))
    runner = CliRunner()
    run = runner.invoke(main, ['process', str(source), 'strip-sdh'])
    assert run.exit_code == 0, run.output
    assert source.read_bytes() == SOURCE.encode('utf-8')
    output = tmp_path / 'movie_sdh_stripped.srt'
    cues = SubRipFile.from_string(output.read_text(encoding='utf-8'))
    assert [cue.content for cue in cues] == [r'{\an8}Where are you?', '<i>Right here.</i>']

    second = tmp_path / 'another.srt'
    run = runner.invoke(main, ['process', '-o', str(second), str(output), 'strip-sdh'])
    assert run.exit_code == 0, run.output
    assert not second.exists()


@pytest.mark.parametrize(('options', 'expected'), [
    ([], 'Did you see that?'),
    (['--no-post-processing'], 'Did you  see that?'),
])
def test_cli_post_processing_can_be_disabled(tmp_path, options, expected):
    source = tmp_path / 'movie.srt'
    source.write_text('1\n00:00:01,000 --> 00:00:02,000\nDid you [sighs] see that?\n',
                      encoding='utf-8')
    output = tmp_path / 'result.srt'
    run = CliRunner().invoke(
        main, ['process', *options, '-o', str(output), str(source), 'strip-sdh']
    )
    assert run.exit_code == 0, run.output
    cue, = SubRipFile.from_string(output.read_text(encoding='utf-8'))
    assert cue.content == expected
