TAGS = r'[<{][/\\]?[a-z0-9.]+[}>]'
POSITION_TAGS = r'^{\\an[0-9]}'
FRONT_OPTIONAL_TAGS_WITH_HYPHEN = rf'^\s*({TAGS})?\s*(-)?\s*({TAGS})?\s*'
TIME_LOOKAHEAD = r'(?![0-9]{2})'
DESCRIPTION_BRACKET = r'\[(?!bleep\])(?:[^\]]|\s)*\]'

# A title-cased count followed by a colon can introduce a list item (#39).
# Keep explicit all-caps speaker labels and the capture groups used by SDHStripper.
LIST_ITEM_LOOKAHEAD = r'(?!(?:One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten):)'
SPEAKER = (
    rf'({FRONT_OPTIONAL_TAGS_WITH_HYPHEN})\s*'
    rf'(Mc[A-Z][a-zA-Z]+|[A-Z0-9\&\[\]\.#\' ]+(?:{DESCRIPTION_BRACKET})?\s*|'
    rf'{LIST_ITEM_LOOKAHEAD}[A-Z][a-z]+):{TIME_LOOKAHEAD} ?'
)
SPEAKER_PARENTHESES = rf'({FRONT_OPTIONAL_TAGS_WITH_HYPHEN})\s*(?:[A-Z0-9\&\[\]\.#\' ]+\s*|[A-Z][a-z]+)(?: \([a-zA-Z ]+\)): ?'

FRONT_NOTES = r'(?:♪+\s+)'
BACK_NOTES = r'(?:\s+♪+)'

DESCRIPTION_PARENTHESES = r'\((?!bleep\))(?:[^\)]|\s)*\)'
FULL_LINE_DESCRIPTION_BRACKET = rf'^-?\s*{FRONT_NOTES}?\[[^\]]+\]{BACK_NOTES}?$'
NEW_LINE_DESCRIPTION_BRACKET = rf'^(?:{TAGS})?-?\s*{FRONT_NOTES}?{DESCRIPTION_BRACKET}(?:{TAGS})?{BACK_NOTES}?$'
FRONT_DESCRIPTION_BRACKET = rf'^(?:{SPEAKER}|{SPEAKER_PARENTHESES})?({FRONT_OPTIONAL_TAGS_WITH_HYPHEN}){DESCRIPTION_BRACKET}:?'
END_DESCRIPTION_BRACKET = rf'\s*{DESCRIPTION_BRACKET}\s*$'
FULL_LINE_DESCRIPTION_PARENTHESES = rf'^-?\s*{FRONT_NOTES}?\([^\)]+\){BACK_NOTES}?$'
NEW_LINE_DESCRIPTION_PARENTHESES = rf'^(?:{TAGS})?-?\s*{FRONT_NOTES}?{DESCRIPTION_PARENTHESES}{BACK_NOTES}?(?:{TAGS})?$'
FRONT_DESCRIPTION_PARENTHESES = rf'^({FRONT_OPTIONAL_TAGS_WITH_HYPHEN})(?:{SPEAKER}|{SPEAKER_PARENTHESES})?{DESCRIPTION_PARENTHESES}:?'
END_DESCRIPTION_PARENTHESES = rf'\s*{DESCRIPTION_PARENTHESES}:?\s*$'
INLINE_DESCRIPTION = r'(?:<[a-z]+>)?[\[(](?!bleep[\]\)]?)[A-Za-z ]+[)\]](?:</[a-z]+>)?'
