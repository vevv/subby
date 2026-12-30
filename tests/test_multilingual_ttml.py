from datetime import timedelta
from io import BytesIO

from click.testing import CliRunner

from subby import SMPTEConverter, SubRipFile
from subby.cli import main


TTML = b'''<tt xmlns="http://www.w3.org/ns/ttml" xml:lang="eng">
    <body>
        <div xml:lang="eng">
            <p begin="00:00:01.200" end="00:00:02.300">Hello!</p>
        </div>
        <div xml:lang="nld">
            <p begin="00:00:01.400" end="00:00:02.500">Hallo!</p>
        </div>
    </body>
</tt>'''


def test_multilingual_tracks_and_single_file_api():
    converter = SMPTEConverter()
    tracks = converter.parse_tracks(BytesIO(TTML))
    assert list(tracks) == ['eng', 'nld']
    assert tracks['eng'][0].content == 'Hello!'
    assert tracks['nld'][0].start == timedelta(milliseconds=1400)
    assert tracks['nld'][0].content == 'Hallo!'
    assert converter.from_bytes(TTML) == tracks['eng']


def test_groups_sibling_and_nested_divs_without_duplicate_lines():
    data = b'''<tt xml:lang="en"><body>
        <div>
            <p begin="00:00:03.000" end="00:00:04.000">Later</p>
            <div xml:lang="es">
                <p begin="00:00:01.000" end="00:00:02.000">Primero</p>
            </div>
        </div>
        <div xml:lang="EN">
            <p begin="00:00:01.000" end="00:00:02.000">First</p>
        </div>
    </body></tt>'''
    tracks = SMPTEConverter().parse_tracks(BytesIO(data))
    assert [(s.index, s.content) for s in tracks['en']] == [(1, 'First'), (2, 'Later')]
    assert [s.content for s in tracks['es']] == ['Primero']


def test_paragraph_language_and_timed_spans_across_documents():
    source = b"""<tt xml:lang="en"><body><div xml:lang="fr">
        <p xml:lang="it">
            <span begin="4s" end="5s">Salve</span>
            <span begin="2s" end="3s">Ciao</span>
        </p>
        <p begin="3s" end="4s">Salut</p>
    </div></body></tt>
    <tt><body><div>
        <p xml:lang="fr" begin="1s" end="2s">Bonjour</p>
        <p xml:lang="it" begin="1s" end="2s">Buongiorno</p>
    </div></body></tt>"""
    tracks = SMPTEConverter().parse_tracks(BytesIO(source))
    assert list(tracks) == ['it', 'fr']
    assert [(s.index, s.content) for s in tracks['it']] == [
        (1, 'Buongiorno'), (2, 'Ciao'), (3, 'Salve')
    ]
    assert [(s.index, s.content) for s in tracks['fr']] == [(1, 'Bonjour'), (2, 'Salut')]


def test_concatenated_ttml_preserves_languages_and_orders_each_track():
    later = TTML.replace(b'00:00:01', b'00:00:05').replace(b'00:00:02', b'00:00:06')
    tracks = SMPTEConverter().parse_tracks(BytesIO(later + TTML))
    assert list(tracks) == ['eng', 'nld']
    for track in tracks.values():
        assert [s.index for s in track] == [1, 2]
        assert track[0].start < track[1].start


def test_prefixed_elements_and_unlabelled_track():
    data = b'''<tt:tt xmlns:tt="http://www.w3.org/ns/ttml"><tt:body>
        <tt:div><tt:p begin="00:00:01.000" end="00:00:02.000">First</tt:p></tt:div>
        <tt:div xml:lang="pt-BR">
            <tt:p begin="00:00:03.000" end="00:00:04.000">Outro</tt:p>
        </tt:div>
    </tt:body></tt:tt>'''
    tracks = SMPTEConverter().parse_tracks(BytesIO(data))
    assert [s.content for s in tracks['und']] == ['First']
    assert [s.content for s in tracks['pt-br']] == ['Outro']


def test_cli_writes_each_language_with_its_own_timing(tmp_path):
    source = tmp_path / 'movie.ttml'
    source.write_bytes(TTML)
    result = CliRunner().invoke(main, ['convert', str(source)])
    assert result.exit_code == 0, result.output
    assert not source.with_suffix('.srt').exists()
    for lang, text, start in [('eng', 'Hello!', 1200), ('nld', 'Hallo!', 1400)]:
        path = tmp_path / f'movie.{lang}.srt'
        sub, = SubRipFile.from_string(path.read_text(encoding='utf-8'))
        assert sub.content == text
        assert sub.start == timedelta(milliseconds=start)


def test_custom_output_and_one_language(tmp_path):
    source = tmp_path / 'movie.ttml'
    dest = tmp_path / 'other.name.srt'
    source.write_bytes(TTML)
    args = ['convert', str(source), '-o', str(dest), '-e', 'utf-16', '--no-post-processing']
    result = CliRunner().invoke(main, args)
    assert result.exit_code == 0, result.output
    assert 'Hallo!' in (tmp_path / 'other.name.nld.srt').read_text(encoding='utf-16')
    assert not dest.exists()

    source.write_bytes(TTML.replace(b'nld', b'eng'))
    result = CliRunner().invoke(main, args)
    assert result.exit_code == 0, result.output
    single = SubRipFile.from_string(dest.read_text(encoding='utf-16'))
    assert [s.content for s in single] == ['Hello!', 'Hallo!']


def test_invalid_language_cannot_become_a_path(tmp_path):
    source = tmp_path / 'movie.ttml'
    source.write_bytes(TTML.replace(b'nld', b'not/a/language'))
    result = CliRunner().invoke(main, ['convert', str(source)])
    assert result.exit_code != 0
    assert 'language' in result.output.lower()
    assert not list(tmp_path.glob('*.srt'))
