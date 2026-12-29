import pytest

from subby import CommonIssuesFixer, SDHStripper

EXAMPLE_1 = '''1
00:00:11,803 --> 00:00:13,346
RADIO ANNOUNCER:
<i>"W" who?</i>

2
00:00:40,749 --> 00:00:42,375
- ♪ Hey, boo ♪
- ♪ Hey, boo ♪

3
00:00:55,931 --> 00:00:58,134
[ Maker's "Hold'em" playing ]

4
00:00:58,934 --> 00:01:06,567
♪

5
00:00:59,292 --> 00:01:01,561
- [shouting]
- [continuous gunfire]

6
00:01:09,653 --> 00:01:11,822
It's zoo time!
[ Kids cheering ]

7
00:01:29,881 --> 00:01:31,132
{\\an8}(MYSTERIOUS MUSIC PLAYING) Spooky!

8
00:01:33,968 --> 00:01:35,387
[John] Hmm?
<i>(Alice) Hello!</i>

9
00:01:40,016 --> 00:01:41,685
- I did on magnets this summer.
- (ELECTRICITY ZAPS)

10
00:01:41,685 --> 00:01:42,769
- Boo!
- STUDENT: No, thanks.

11
00:01:43,685 --> 00:01:44,769
>> SO THIS IS MY HOME OFFICE
HERE. IN THIS OFFICE ARE A LOT

12
00:01:45,685 --> 00:01:46,769
>>

13
00:02:00,000 --> 00:02:15,000
- [Archie] Rae?
- [chanting]
Jabba. Jabba. Jabba.

14
00:03:00,000 --> 00:03:15,000
911 DISPATCHER [ON
PHONE]: <i>The Belmar Bridge</i>'''


def test_sdh_stripping():
    stripper = SDHStripper()
    fixer = CommonIssuesFixer()  # Fixer is currently necessary to fix some of the issues from stripping
    srt, _ = fixer.from_srt(stripper.from_string(EXAMPLE_1)[0])
    assert len(srt) == 10
    assert srt[0].content == '<i>"W" who?</i>'
    assert srt[1].content == '- ♪ Hey, boo ♪\n- ♪ Hey, boo ♪'
    assert srt[2].content == "It's zoo time!"
    assert srt[3].content == '{\\an8}Spooky!'
    assert srt[4].content == 'Hmm?\n<i>Hello!</i>'
    assert srt[5].content == 'I did on magnets this summer.'
    assert srt[6].content == '- Boo!\n- No, thanks.'
    assert srt[7].content == 'SO THIS IS MY HOME OFFICE\nHERE. IN THIS OFFICE ARE A LOT'
    assert srt[8].content == '- Rae?\n- Jabba. Jabba. Jabba.'
    assert srt[9].content == '<i>The Belmar Bridge</i>'


@pytest.mark.parametrize('text', [
    'One: Read the instructions.',
    'One: Start.\nTwo: Stop.',
    '<i>Three: Check the result.</i>',
    r'{\an8}Ten: Done.',
])
def test_list_items_are_not_speaker_names(text):
    source = f'1\n00:00:01,000 --> 00:00:03,000\n{text}\n'
    stripped, changed = SDHStripper().from_string(source)
    assert stripped[0].content == text
    assert not changed


def test_list_items_survive_alongside_actual_sdh():
    source = '''1
00:00:01,000 --> 00:00:03,000
One: [whispers] Read the instructions.

2
00:00:04,000 --> 00:00:05,000
Alice: Ready?

3
00:00:06,000 --> 00:00:07,000
ONE: Go!
'''
    stripped, changed = SDHStripper().from_string(source)
    assert changed
    assert stripped[0].content.startswith('One:') and '[whispers]' not in stripped[0].content
    fixed, _ = CommonIssuesFixer().from_srt(stripped)
    assert [cue.content for cue in fixed] == ['One: Read the instructions.', 'Ready?', 'Go!']


if __name__ == "__main__":
    test_sdh_stripping()
