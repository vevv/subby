import pytest
from click.testing import CliRunner

from subby import CommonIssuesFixer, SubRipFile
from subby.cli import main


def cue(text):
    return f'1\n00:00:01,000 --> 00:00:04,000\n{text}\n'


@pytest.mark.parametrize('language', ['en', 'en-GB', 'eng'])
def test_english_punctuation_handles_compatibility_spaces(language):
    source = cue('Leaving\u00a0? Really ?!\nYes !')
    fixed, changed = CommonIssuesFixer().from_string(source, language=language)
    assert changed
    assert fixed[0].content == 'Leaving? Really?!\nYes!'
    _, changed = CommonIssuesFixer().from_srt(fixed, language=language)
    assert not changed


@pytest.mark.parametrize('language', [None, 'fr', 'fr-CA', 'de'])
def test_punctuation_spacing_is_language_specific(language):
    source = cue('Merci !\nEt vous ?')
    fixer = CommonIssuesFixer()
    english, _ = fixer.from_string(source, language='en')
    assert english[0].content == 'Merci!\nEt vous?'
    other, changed = fixer.from_string(source, language=language)
    assert other[0].content == 'Merci !\nEt vous ?'
    assert not changed


def test_english_spacing_does_not_join_lines_or_remove_speaker_spaces():
    source = cue('- Really ?\n- ?')
    fixed, _ = CommonIssuesFixer().from_string(source, language='en')
    assert fixed[0].content == '- Really?\n- ?'


@pytest.mark.parametrize('text', [
    '- Dr.Kovács?\n<i>- Igen!</i>',
    '- Bocsánat... Dr.Teufel...\nde a... <i>- Mi a baj?</i>',
    r'{\an8}- Sr.García' + '\n- Hola.',
    '- Bonjour.\n- Mme.Dubois?',
])
def test_no_extra_turn_in_existing_dialogue(text):
    fixed, _ = CommonIssuesFixer().from_string(cue(text))
    assert fixed[0].content == text


def test_can_skip_sentence_splitting_without_disabling_other_repairs():
    source = cue('See  Dr.Bell.')
    fixer = CommonIssuesFixer()
    split, _ = fixer.from_string(source)
    assert split[0].content == '- See Dr.\n- Bell.'
    fixer.split_sentences = False
    intact, changed = fixer.from_string(source)
    assert changed
    assert intact[0].content == 'See Dr.Bell.'
    fixer.split_sentences = True
    assert fixer.from_string(source)[0] == split


def test_mend_honours_the_selected_language(tmp_path):
    src = tmp_path / 'sample.srt'
    src.write_text(cue('Ready ?'), encoding='utf-8')
    result = CliRunner().invoke(main, ['process', '-l', 'en-US', str(src), 'mend'])
    assert result.exit_code == 0, result.output
    output = tmp_path / 'sample_mend.srt'
    fixed = SubRipFile.from_string(output.read_text(encoding='utf-8'))
    assert fixed[0].content == 'Ready?'
