import unittest

from flashcardcreator.util import format_translation_suggestions


class TestTranslationSuggestions(unittest.TestCase):
    def test_keeps_the_explanation_without_dictionary_markup(self):
        self.assertEqual(
            format_translation_suggestions(
                ['≈ mummer <span class="explanation">(masked male dancers)</span>'],
                []),
            'mummer (masked male dancers)')

    def test_strips_markup_before_merging_only_dictionary_results(self):
        self.assertEqual(
            format_translation_suggestions(
                ['<b>rock &amp; <i>roll</i></b>', '<span></span>', '&lt;word&gt;'],
                ['rock & roll', '<b>plain</b>']),
            'rock & roll, <word>, <b>plain</b>')

    def test_decodes_dictionary_entities_before_merging(self):
        self.assertEqual(
            format_translation_suggestions(
                ['swallow&#39;s', 'swallows', 'martin&#x27;s', 'A&amp;B'],
                ["swallow's", 'swallow-tail']),
            "swallow's, swallows, martin's, A&B, swallow-tail")

    def test_keeps_capitalization_in_either_provider_order(self):
        for first, second in [('cigarette', 'Cigarette'),
                              ('Cigarette', 'cigarette')]:
            with self.subTest(first=first):
                suggestions = format_translation_suggestions(
                    [first, 'tobacco'], [second])
                self.assertEqual(suggestions, 'Cigarette, tobacco')

    def test_preserves_phrases_and_plain_text(self):
        self.assertEqual(
            format_translation_suggestions(['one &amp; two', '&amp;amp;'],
                                           ['one & two', 'this, too', '&lt;']),
            'one & two, &amp;, this, too, &lt;')

    def test_without_dictionary_results(self):
        self.assertEqual(
            format_translation_suggestions([], ['sun', 'sun', 'sunbathe']),
            'sun, sunbathe')
