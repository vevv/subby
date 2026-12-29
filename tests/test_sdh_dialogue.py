import pytest

from subby import CommonIssuesFixer, SDHStripper, SubRipFile


def strip(content):
    source = f'1\n00:00:02,000 --> 00:00:05,000\n{content}\n'
    original = SubRipFile.from_string(source)
    result, changed = SDHStripper().from_srt(original)
    assert changed
    assert original[0].content == content
    assert len(result) == 1
    assert (result[0].start, result[0].end) == (original[0].start, original[0].end)
    return result


@pytest.mark.parametrize(('content', 'expected'), [
    ('ALEX: Ready?\nJO: Yes.', '- Ready?\n- Yes.'),
    ('MIA:\nIs it here?\nHere? No.', '- Is it here?\n- Here? No.'),
    ('ALEX:\nHello!\nJO:\nHi!', '- Hello!\n- Hi!'),
    ('Who is it?\nRobin: Me.', '- Who is it?\n- Me.'),
    ('- MAY: Hello.\n- ED: Bye.', '- Hello.\n- Bye.'),
    ('BEN: You first.\n- Fine.', '- You first.\n- Fine.'),
    ('{\\an8}LIZ: Yes.\n<i>ED: No.</i>', '{\\an8}- Yes.\n- <i>No.</i>'),
    ('- <i>MAY: Stop!</i>\nJIM: OK.', '- <i>Stop!</i>\n- OK.'),
])
def test_two_speakers_keep_dialogue_markers(content, expected):
    stripped = strip(content)
    assert stripped[0].content == expected
    fixed, _ = CommonIssuesFixer().from_srt(stripped)
    assert fixed[0].content == expected


@pytest.mark.parametrize(('content', 'expected'), [
    ('BEN: Hello.', 'Hello.'),
    ('BEN:\nGood morning.', 'Good morning.'),
    ('BEN: We need to\nkeep walking.', 'We need to\nkeep walking.'),
    ('BEN: Wait here.\nIt might rain.', 'Wait here.\nIt might rain.'),
    ('BEN: Wait here.\nBEN: Stay.', 'Wait here.\nStay.'),
    ('BEN: First.\nBen: Second.', 'First.\nSecond.'),
    ('BEN:\nReally?\njust asking.', 'Really?\njust asking.'),
])
def test_single_speaker_or_wrapped_line(content, expected):
    assert strip(content)[0].content == expected
