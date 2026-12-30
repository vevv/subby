import struct
from datetime import timedelta

import pytest
from click.testing import CliRunner

from subby import CommonIssuesFixer, ISMTConverter, SMPTEConverter, SubRipFile
from subby.cli import main


def document(content, attributes=''):
    return f'''<tt xmlns="http://www.w3.org/ns/ttml"
        xmlns:tts="http://www.w3.org/ns/ttml#styling">
        <head><styling><style xml:id="italics" tts:fontStyle="italic"/></styling></head>
        <body><div><p begin="00:00:03.000" end="00:00:05.500" {attributes}>
        {content}
        </p></div></body></tt>'''


DIALOGUE = (
    '<span style="a">Are you coming</span><br/>'
    '<span style="a">today?</span> <span style="b">Yes.</span>'
)


def test_style_changes_only_separate_speakers_on_request():
    source = document(DIALOGUE)
    assert SMPTEConverter().from_string(source)[0].content == 'Are you coming\ntoday? Yes.'
    converted = SMPTEConverter(speakers_by_style=True).from_string(source)
    assert len(converted) == 1
    cue = converted[0]
    assert cue.start == timedelta(seconds=3)
    assert cue.end == timedelta(seconds=5.5)
    assert cue.content == '- Are you coming today?\n- Yes.'
    fixed, _ = CommonIssuesFixer().from_srt(converted)
    assert fixed[0].content == cue.content


@pytest.mark.parametrize('content', [
    '<span style="a">Hello.</span><br/><span style="a">Again.</span>',
    'Plain <span style="a">and</span> <span style="b">styled</span>',
    '<span style="a">First</span> then <span style="b">another</span>',
    '<span>First</span><br/><span style="b">another</span>',
    '<span style="a">First</span><br/><span style="b"></span>',
])
def test_ambiguous_or_single_style_preserves_existing_output(content):
    source = document(content)
    assert SMPTEConverter(speakers_by_style=True).from_string(source) == SMPTEConverter().from_string(source)


def test_preserves_position_italics_and_existing_dashes():
    source = document(
        '<span style="italics">Hello.</span><br/><span style="b">- Hi.</span>',
        'tts:displayAlign="before"',
    )
    cue, = SMPTEConverter(speakers_by_style=True).from_string(source)
    assert cue.content == '{\\an8}- <i>Hello.</i>\n- Hi.'


def test_returns_to_a_previous_speaker_without_splitting_words():
    source = document(
        '<span style="a">Hel</span><span style="a">lo!</span>'
        '<span style="b">Hi!</span><span style="a">Good morning.</span>'
    )
    cue, = SMPTEConverter(speakers_by_style=True).from_string(source)
    assert cue.content == '- Hello!\n- Hi!\n- Good morning.'


def test_option_applies_across_prefixed_and_unprefixed_documents():
    first = document(DIALOGUE)
    second = first.replace('<tt ', '<tt:tt xmlns:tt="http://www.w3.org/ns/ttml" ').replace('</tt>', '</tt:tt>')
    cues = SMPTEConverter(speakers_by_style=True).from_string(first + second)
    assert [cue.content for cue in cues] == ['- Are you coming today?\n- Yes.'] * 2


def test_option_applies_to_each_document_and_to_ismt():
    source = document(DIALOGUE)
    cues = SMPTEConverter(speakers_by_style=True).from_string(source + source)
    assert [c.content for c in cues] == ['- Are you coming today?\n- Yes.'] * 2
    payload = source.encode('utf-8')
    mdat = struct.pack('>I4s', len(payload) + 8, b'mdat') + payload
    cue, = ISMTConverter(speakers_by_style=True).from_bytes(mdat)
    assert cue.content == cues[0].content
    assert ISMTConverter().from_bytes(mdat) == SMPTEConverter().from_string(source)


def test_timed_children_remain_independent_cues():
    source = document(
        '<span style="a" begin="00:00:03.000" end="00:00:04.000">Hello.</span>'
        '<span style="b" begin="00:00:04.000" end="00:00:05.000">Hi.</span>'
    )
    cues = SMPTEConverter(speakers_by_style=True).from_string(source)
    assert [c.content for c in cues] == ['Hello.', 'Hi.']


def test_cli_style_speakers(tmp_path):
    source = tmp_path / 'test.ttml'
    source.write_text(document(DIALOGUE), encoding='utf-8')
    result = CliRunner().invoke(main, ['convert', str(source), '--speakers-by-style'])
    assert result.exit_code == 0, result.output
    cue, = SubRipFile.from_string(source.with_suffix('.srt').read_text(encoding='utf-8'))
    assert cue.content == '- Are you coming today?\n- Yes.'
