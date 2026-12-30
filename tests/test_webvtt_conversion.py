from datetime import timedelta
from io import BytesIO

from subby import WebVTTConverter

SPEAKER_TAG_TEST = b'''1
00:00:01.000 --> 00:00:03.000
- <v ID>TESTY TESTERSON:</v>
<v Testerson>This is a test, if my name isn't Testy Testerson!</v>
'''


NESTED_ITALICS_TEST = b'''1
00:00:01.000 --> 00:00:03.000
<c.font-family_monospace><c.background-color_000000.font-style_italic>He'll open up your heart</c></c>'''


POSITION_SORT_TEST = b'''1
00:00:42.417 --> 00:00:44.503 position:25.24%,start align:start size:61.43% line:84.62%
that can happen in sports?"

2
00:00:42.417 --> 00:00:44.503 position:29.05%,start align:start size:53.81% line:79.29%
"What is the worst thing

3
00:00:52.417 --> 00:00:54.503 position:25.24%,start align:start size:61.43% line:84.62%
that can happen in sports?"

4
00:00:52.430 --> 00:00:54.603 position:29.05%,start align:start size:53.81% line:79.29%
"What is the worst thing

5
00:00:58.417 --> 00:00:58.503 position:25.24%,start align:start size:61.43% line:84.62%
First line.

6
00:00:58.417 --> 00:00:58.503 position:25.24%,start align:start size:61.43% line:84.62%
Second line.

6
00:00:58.417 --> 00:00:58.503 position:25.24%,start align:start size:61.43% line:84.62%
Third line.
'''


NO_EMPTY_LINES_TEST = b''''
00:02:48.373 --> 00:02:49.831
Stanotte dove dormi?
00:02:52.789 --> 00:02:53.914
Da mia mamma.
00:02:58.289 --> 00:02:59.414
Ti accompagno io.
00:04:03.789 --> 00:04:06.831
Ho delle deliziose sogliole
al limone, se vuole.
'''


MISCONVERTED_SRT_LINE = b''''
01:11:35.789 --> 01:11:39.789
E cosi e basta, non e successo niente.
2 01:11:38,875 --> 01:11:41,500. Capita.

01:11:44.539 --> 01:11:46.164
E per via del francese?
'''


CSS_ITALICS_ANNOTATED_CLOSE_TEST = b'''
STYLE
::cue(.magenta) {
  font-style: italic;
}

00:00:07.208 --> 00:00:09.480
<c.magenta>Musique douce</c.magenta>

00:00:17.208 --> 00:00:19.480
<c.magenta>Musique douce</c>
'''


UNCLOSED_TAGS_TEST = b'''
00:00:07.208 --> 00:00:09.480
<i>Test

00:00:17.208 --> 00:00:19.480
Test</i>
'''


RUBY_TEST = b'''
00:00:07.208 --> 00:00:09.480
<ruby>Test<rt>ruby</rt></ruby>

00:00:17.208 --> 00:00:19.480
<ruby>Test<rt>ruby</ruby> text

00:00:27.208 --> 00:00:29.480
Test<rt>ruby</rt>
'''


STYLE_TEST = b'''
00:00:07.208 --> 00:00:09.480
I love reading STYLE magazine.

STYLE
::cue(.italique) { font-style: italic; }

00:00:17.208 --> 00:00:19.480
<c.italique>Italicized text</c>

00:00:27.208 --> 00:00:29.480
<c.italique>Italicized text</c.italique>
'''


COMPOUND_CLASS_STYLE_TEST = b'''
STYLE
::cue(.bold.italics) { font-style: italic; }

00:00:17.208 --> 00:00:19.480
<c.bold>Regular text</c>

00:00:27.208 --> 00:00:29.480
<c.bold.italics>Italicized text</c>
'''


INLINE_ARROW_TEST = b'''
00:00:01.000 --> 00:00:05.000
- Value change: yes --> no.
- Confirmed.
'''


def test_speaker_tag_stripping():
    converter = WebVTTConverter()
    stream = BytesIO(SPEAKER_TAG_TEST)
    srt = converter.parse(stream)

    # Verify that speaker tag is stripped
    assert len(srt) == 1
    assert srt[0].content == "- TESTY TESTERSON:\nThis is a test, if my name isn't Testy Testerson!"


def test_voice_labels_are_optional():
    webvtt = """WEBVTT

00:00:01.000 --> 00:00:03.000
- <v.primary 林  静><i>你好</i></v>
- <v Sam &amp; Jo>Hi!
"""
    assert WebVTTConverter().from_string(webvtt)[0].content == '- <i>你好</i>\n- Hi!'
    cue = WebVTTConverter(keep_voice_names=True).from_string(webvtt)[0]
    assert cue.content == '- 林 静: <i>你好</i>\n- Sam & Jo: Hi!'


def test_voice_labels_skip_empty_and_already_named_text():
    converter = WebVTTConverter(keep_voice_names=True)
    cue = converter.from_string("""WEBVTT

00:00:01.000 --> 00:00:03.000
<v Alice>ALICE: Hello</v>
<v>Anyone there?</v><v Bob></v>
""")[0]
    assert cue.content == 'ALICE: Hello\nAnyone there?'


def test_voice_labels_compare_visible_text_without_changing_markup():
    source = """WEBVTT

00:00:01.000 --> 00:00:03.000
<v Sam &amp; Jo>Sam & Jo: Hi!</v>
<v Alice>- <i>ALICE:</i> Hello.</v>
<v Pat:>Ready?</v>
"""
    named = WebVTTConverter(keep_voice_names=True).from_string(source)[0]
    assert named.content == 'Sam & Jo: Hi!\n- <i>ALICE:</i> Hello.\nPat: Ready?'
    assert WebVTTConverter().from_string(source)[0].content.endswith('Hello.\nReady?')


def test_voice_labels_cli(tmp_path):
    from click.testing import CliRunner
    from subby.cli import main

    path = tmp_path / 'input.vtt'
    path.write_text('WEBVTT\n\n00:01.000 --> 00:03.000\n<v Alex>Ready?\n', encoding='utf-8')
    result = CliRunner().invoke(main, ['convert', '--keep-voice-names', str(path)])
    assert result.exit_code == 0, result.output
    assert 'Alex: Ready?' in path.with_suffix('.srt').read_text(encoding='utf-8')


def test_nested_italics_tag():
    converter = WebVTTConverter()
    stream = BytesIO(NESTED_ITALICS_TEST)
    srt = converter.parse(stream)
    assert srt[0].content == "<i>He'll open up your heart</i>"


def test_sorting_same_times_by_position():
    converter = WebVTTConverter()
    stream = BytesIO(POSITION_SORT_TEST)
    srt = converter.parse(stream)

    assert srt[0].content == '"What is the worst thing'
    assert srt[1].content == 'that can happen in sports?"'
    assert srt[2].content == 'that can happen in sports?"'
    assert srt[3].content == '"What is the worst thing'
    assert srt[4].content == 'First line.'
    assert srt[5].content == 'Second line.'
    assert srt[6].content == 'Third line.'


def test_parsing_unseparated_lines():
    converter = WebVTTConverter()
    stream = BytesIO(NO_EMPTY_LINES_TEST)
    srt = converter.parse(stream)

    assert srt[0].content == 'Stanotte dove dormi?'
    assert srt[1].content == 'Da mia mamma.'
    assert srt[2].content == 'Ti accompagno io.'
    assert srt[3].content == 'Ho delle deliziose sogliole\nal limone, se vuole.'


def test_parsing_misconverted_srt_lines():
    converter = WebVTTConverter()
    stream = BytesIO(MISCONVERTED_SRT_LINE)
    srt = converter.parse(stream)

    assert srt[0].start == timedelta(seconds=4295, microseconds=789000)
    assert srt[0].end == timedelta(seconds=4299, microseconds=789000)
    assert srt[0].content == 'E cosi e basta, non e successo niente.'

    assert srt[1].start == timedelta(seconds=4298, microseconds=875000)
    assert srt[1].end == timedelta(seconds=4301, microseconds=500000)
    assert srt[1].content == 'Capita.'

    assert srt[2].start == timedelta(seconds=4304, microseconds=539000)
    assert srt[2].end == timedelta(seconds=4306, microseconds=164000)
    assert srt[2].content == 'E per via del francese?'


def test_css_italics_with_annotated_close_tag():
    converter = WebVTTConverter()
    stream = BytesIO(CSS_ITALICS_ANNOTATED_CLOSE_TEST)
    srt = converter.parse(stream)

    assert srt[0].content == '<i>Musique douce</i>'
    assert srt[1].content == '<i>Musique douce</i>'


def test_unclosed_tags():
    converter = WebVTTConverter()
    stream = BytesIO(UNCLOSED_TAGS_TEST)
    srt = converter.parse(stream)

    assert srt[0].content == '<i>Test</i>'
    assert srt[1].content == 'Test'


def test_ruby():
    converter = WebVTTConverter()
    stream = BytesIO(RUBY_TEST)
    srt = converter.parse(stream)

    assert srt[0].content == 'Test(ruby)'
    assert srt[1].content == 'Test(ruby) text'
    assert srt[2].content == 'Test(ruby)'


def test_style():
    converter = WebVTTConverter()
    stream = BytesIO(STYLE_TEST)
    srt = converter.parse(stream)

    assert srt[0].content == 'I love reading STYLE magazine.'
    assert srt[1].content == '<i>Italicized text</i>'
    assert srt[2].content == '<i>Italicized text</i>'


def test_compound_class_style():
    converter = WebVTTConverter()
    stream = BytesIO(COMPOUND_CLASS_STYLE_TEST)
    srt = converter.parse(stream)

    assert srt[0].content == 'Regular text'
    assert srt[1].content == '<i>Italicized text</i>'


def test_inline_arrow():
    converter = WebVTTConverter()
    stream = BytesIO(INLINE_ARROW_TEST)
    srt = converter.parse(stream)

    assert srt[0].content == '- Value change: yes --> no.\n- Confirmed.'


if __name__ == "__main__":
    test_speaker_tag_stripping()
    test_nested_italics_tag()
    test_sorting_same_times_by_position()
    test_parsing_unseparated_lines()
    test_parsing_misconverted_srt_lines()
    test_css_italics_with_annotated_close_tag()
    test_unclosed_tags()
    test_ruby()
    test_style()
    test_compound_class_style()
    test_inline_arrow()
