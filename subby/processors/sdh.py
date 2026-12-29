from __future__ import annotations

import copy
import re

from subby import regex as Regex
from subby.processors.base import BaseProcessor
from subby.subripfile import SubRipFile


class SDHStripper(BaseProcessor):
    """Processor removing hard-of-hearing descriptions from subtitles"""

    def __init__(self, extra_regexes: list[str] | None = None):
        self.extra_regexes = [
            re.compile(regex, re.MULTILINE)
            for regex in extra_regexes or []
        ]

    def process(self, srt, language=None):
        stripped = [line for line in copy.deepcopy(srt)]
        stripped = self._clean_full_line_descriptions(stripped)
        stripped = self._clean_new_line_descriptions(stripped)
        stripped = self._clean_inline_descriptions(stripped)
        stripped = self._clean_speaker_names(stripped)
        stripped = self._strip_cc_speaker_tags(stripped)
        stripped = self._strip_notes(stripped)
        stripped = self._remove_extra_hyphens(stripped)
        stripped = self._run_extra_regexes(stripped)

        stripped = SubRipFile([line for line in stripped if line.content])
        stripped.clean_indexes()

        return stripped, stripped != srt

    def _clean_full_line_descriptions(self, srt):
        """Removes full line descriptions"""
        for line in srt:
            text = self._strip_tags(line.content)
            for regex in (Regex.FULL_LINE_DESCRIPTION_BRACKET, Regex.FULL_LINE_DESCRIPTION_PARENTHESES):
                text = re.sub(regex, r'', text, flags=re.S).strip()

            if not text:
                continue

            yield line

    def _clean_new_line_descriptions(self, srt):
        """Removes line descriptions taking up an entire line break"""
        for line in srt:
            position = re.match(Regex.POSITION_TAGS, line.content.strip())

            # Preserve the speaker hyphen when an SDH-only line introduces dialogue
            hyphenated_description = rf'(^|\n)(?:{Regex.TAGS})?-\s*{Regex.DESCRIPTION_BRACKET}\n(?!\s*(?:{Regex.TAGS})?-)'
            line.content = re.sub(hyphenated_description, r'\1- ', line.content)

            for regex in (Regex.NEW_LINE_DESCRIPTION_BRACKET, Regex.NEW_LINE_DESCRIPTION_PARENTHESES):
                line.content = re.sub(regex, r'', line.content, flags=re.M).strip()

            # Restore position, if it has been removed with the description
            if position and position[0] not in line.content:
                line.content = position[0] + line.content

            yield line

    def _clean_inline_descriptions(self, srt):
        """Removes inline"""
        for line in srt:
            line.content = re.sub(Regex.FRONT_DESCRIPTION_BRACKET, r'\10', line.content, flags=re.M)
            line.content = re.sub(Regex.FRONT_DESCRIPTION_PARENTHESES, r'\1', line.content, flags=re.M)
            for regex in (
                Regex.END_DESCRIPTION_BRACKET,
                Regex.END_DESCRIPTION_PARENTHESES,
                Regex.INLINE_DESCRIPTION
            ):
                line.content = re.sub(regex, r'', line.content, flags=re.M)
            line.content = line.content.strip()
            yield line

    def _clean_speaker_names(self, srt):
        """Removes speaker names"""
        for line in srt:
            labels = []

            def strip_label(match):
                labels.append(match)
                # Keep the tags on both sides of an existing hyphen.
                return match.expand(r'\2\3\4')

            for regex in (Regex.SPEAKER_PARENTHESES, Regex.SPEAKER):
                line.content = re.sub(regex, strip_label, line.content, flags=re.M).strip()
            if labels and '\n' in line.content:
                line.content = self._mark_dialogue(line.content, labels)
            yield line

    def _mark_dialogue(self, text, labels):
        """Keep two speaker turns distinct without marking ordinary line wraps."""
        parts = [part.strip() for part in text.splitlines() if part.strip()]
        if len(parts) != 2:
            return text

        first, second = (self._strip_tags(part).strip() for part in parts)
        if len(labels) == 1:
            # A label on the second line or an existing dialogue dash marks a turn.
            # A name on its own line can also introduce a question and a reply (#13).
            label = labels[0]
            standalone = label.string[label.end():].startswith('\n')
            reply = standalone and first.endswith('?') and second[:1].isupper()
            if not (label.start() > 0 or second.startswith('-') or reply):
                return text
        else:
            names = {m[0].removeprefix(m[1]).rstrip(': ').casefold() for m in labels}
            if len(names) == 1:
                return text

        return '\n'.join(self._dialogue_line(part) for part in parts)

    @staticmethod
    def _dialogue_line(part):
        existing = re.match(rf'^((?:{Regex.TAGS})*)-\s*', part)
        if existing:
            return existing[1] + '- ' + part[existing.end():]
        position = re.match(Regex.POSITION_TAGS, part)
        start = position.end() if position else 0
        return part[:start] + '- ' + part[start:]

    def _strip_cc_speaker_tags(self, srt):
        """Removes US closed caption-style speaker tags (>>)"""
        for line in srt:
            # Remove ">> " before text
            line.content = re.sub(r'(^|\n)(</?[a-z]>|\{\\an8\})?>> ', r'\1\2', line.content)
            # Remove lines consisting only of ">>"
            if re.match(r'(^|\n)(</?[a-z]>|\{\\an8\})?>>($|\n)', line.content):
                continue
            yield line

    def _strip_notes(self, srt):
        """Removes lines with just musical notes"""
        for line in srt:
            if re.match(r'^♪+$', re.sub(r'\s*', r'', self._strip_tags(line.content).strip())):
                continue

            yield line

    def _run_extra_regexes(self, srt):
        """Runs extra regexes provided by user"""
        for line in srt:
            for regex in self.extra_regexes:
                line.content = re.sub(regex, r'', line.content)
            yield line

    def _remove_extra_hyphens(self, srt):
        """Remove speaker hyphens if there's only one line"""
        for line in srt:
            splits = len(re.findall(r'^(<i>|\{\\an8\})?-\s*', line.content, flags=re.M))
            if splits == 1:
                line.content = re.sub(r'^(<i>|\{\\an8\})?-\s*', r'\1', line.content.strip())

            yield line


    @staticmethod
    def _strip_tags(text: str) -> str:
        return re.sub(Regex.TAGS, r'', text)
