#  Copyright (c) 2023 Antonio Robirosa <flashcard.creator@areko.consulting>
#
#  This file is part of the Bulgarian Flashcard Creator.
#
#  This program is free software; you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation; either version 3 of the License, or
#   (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#
#  You should have received a copy of the GNU General Public License
#  along with this program; if not, see <http://www.gnu.org/licenses/>.
#
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from flashcardcreator.main import first_cyrillic_letter_upper_case, ParsedLine, \
    import_words_from_text_file, parse_line, Verb, WordFinder
from flashcardcreator.util import OTHER_WORD_TYPES


class TestConvertingSearchWordToAName(unittest.TestCase):
    def test_first_cyrillic_letter_upper_case(self):
        self.assertEqual(first_cyrillic_letter_upper_case('софия'), 'София')
        self.assertEqual(first_cyrillic_letter_upper_case('москва'), 'Москва')
        self.assertEqual(first_cyrillic_letter_upper_case('париж'), 'Париж')
        self.assertEqual(first_cyrillic_letter_upper_case('белград'),
                         'Белград')


    def test_first_cyrillic_letter_upper_case_no_change(self):
        # Test when the word is empty or doesn't start with a Cyrillic letter
        self.assertEqual(first_cyrillic_letter_upper_case(''), '')
        self.assertEqual(first_cyrillic_letter_upper_case('123'), '123')
        self.assertEqual(first_cyrillic_letter_upper_case('abc'), 'abc')


    def test_first_cyrillic_letter_upper_case_mixed_case(self):
        # Test when the first letter is already uppercase
        self.assertEqual(first_cyrillic_letter_upper_case('София'), 'София')
        self.assertEqual(first_cyrillic_letter_upper_case('Москва'), 'Москва')
        self.assertEqual(first_cyrillic_letter_upper_case('Париж'), 'Париж')
        self.assertEqual(first_cyrillic_letter_upper_case('Белград'),
                         'Белград')


class TestImperativeLookup(unittest.TestCase):
    def setUp(self):
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE word (id, name, name_stressed, type_id, meaning);
            CREATE TABLE word_type (id, speech_part);
            CREATE TABLE derivative_form (base_word_id, name, name_stressed);
            INSERT INTO word_type VALUES (1, 'verb'), (2, 'interjection'),
                                         (3, 'name_country');
            INSERT INTO word VALUES (1, 'почвам', NULL, 1, ''),
                                    (2, 'браво!', NULL, 2, ''), (3, 'браво', NULL, 2, ''),
                                    (4, 'Хърватия', NULL, 3, '');
            INSERT INTO derivative_form VALUES (1, 'почвай', NULL);
        """)

        def query(_path, sql, params):
            return db.execute(sql, params).fetchall()

        lookup = patch('flashcardcreator.database.return_rows_of_sql_statement',
                       query)
        self.addCleanup(lookup.stop)
        lookup.start()


    @patch.object(Verb, 'exists_flashcard_for_this_word', return_value=False)
    @patch.object(Verb, '_calculate_derivative_forms', return_value={})
    @patch('flashcardcreator.main._insert_verb')
    def test_import_imperative_with_translation(self, insert, _forms, _exists):
        line = parse_line('Почвай! = Start!')
        word = WordFinder.find_word_with_english_translation(
            line.word_or_phrase, line.word_type, line.translation)
        self.assertIsInstance(word, Verb)
        self.assertTrue(word.create_flashcard())
        self.assertEqual(insert.call_args.args[2:4], ('почвам', 'Start!'))


    def test_imperative_lookup(self):
        for text in ('Почвай!', 'ПОЧВА̀Й!!', 'почвай'):
            with self.subTest(text=text):
                word = WordFinder._find_word(text, None)
                self.assertIsInstance(word, Verb)
                self.assertEqual(word._root_word, 'почвам')


    def test_country_name_with_translation(self):
        line = parse_line('Хърватия=Croatia ')
        word = WordFinder._find_word(line.word_or_phrase, line.word_type)
        self.assertEqual(word._root_word, 'Хърватия')
        self.assertEqual(line.translation, 'Croatia')


    def test_exact_dictionary_match_wins(self):
        word = WordFinder._find_word('Браво!', None)
        self.assertEqual(word._root_word, 'браво!')


    def test_keep_explicit_type_and_punctuation(self):
        word = WordFinder._find_word('Почвай!', 'interjection')
        self.assertEqual(word._root_word, 'Почвай!')


    def test_other_punctuation_is_not_removed(self):
        self.assertIsNone(WordFinder._find_word('Почвай?', None))



class TestStressedHomographs(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        directory = Path(directory.name)
        grammar_path = directory / 'grammar.sqlite'
        self.cards_path = directory / 'cards.sqlite'
        self.input_path = directory / 'words.txt'
        self.output_path = directory / 'report.txt'
        with sqlite3.connect(grammar_path) as grammar:
            grammar.executescript("""
                CREATE TABLE word (id, name, name_stressed, type_id, meaning);
                CREATE TABLE word_type (id, speech_part);
                CREATE TABLE derivative_form
                    (id, base_word_id, name, name_stressed, description);
                INSERT INTO word_type VALUES (141, 'adjective'), (136, 'adjective'),
                    (307, 'verb_transitive_terminative');
                INSERT INTO word VALUES
                    (9330, 'ранен', 'ра`нен', 141, NULL),
                    (98701, 'раня', 'раня`', 307, NULL),
                    (8278, 'победен', 'победе`н', 141, NULL),
                    (52762, 'победен', 'побе`ден', 136, NULL);
                INSERT INTO derivative_form VALUES
                    (1, 9330, 'ранен', NULL, 'м.р.'),
                    (2, 98701, 'ранен', NULL, 'мин.страд.прич. м.р.'),
                    (3, 8278, 'победен', NULL, 'м.р.'),
                    (4, 52762, 'победен', NULL, 'м.р.');
            """)

        # Use the app's real card schema without copying bundled entries.
        bundled_cards = Path(__file__).resolve().parents[1] / 'flashcards.sqlite'
        with sqlite3.connect(f'{bundled_cards.as_uri()}?mode=ro', uri=True) as bundled:
            schema = bundled.execute(
                "SELECT sql FROM sqlite_master WHERE type = 'table'").fetchall()
        with sqlite3.connect(self.cards_path) as cards:
            for (statement,) in schema:
                cards.execute(statement)
        for name, value in (
            ('flashcardcreator.main.GRAMMATICAL_DATABASE_LOCAL_FILENAME', grammar_path),
            ('flashcardcreator.affix.GRAMMATICAL_DATABASE_LOCAL_FILENAME', grammar_path),
            ('flashcardcreator.main.flashcard_database', self.cards_path),
        ):
            replacement = patch(name, value)
            self.addCleanup(replacement.stop)
            replacement.start()

    def _import(self, text):
        self.input_path.write_text(text, encoding='utf-8')
        import_words_from_text_file(self.input_path, self.output_path)

    @patch('flashcardcreator.userinput.ask_user_to_choose_a_row')
    def test_imports_the_reported_spellings_as_distinct_entries(self, choose):
        choose.side_effect = lambda rows: rows[0]
        self._import('ра̀нен = early\nранѐн = wounded\n')

        with sqlite3.connect(self.cards_path) as cards:
            self.assertEqual(cards.execute(
                'SELECT masculineForm, meaningInEnglish, externalWordId FROM adjetives'
            ).fetchall(), [('ранен', 'early', 9330)])
            self.assertEqual(cards.execute(
                'SELECT presentSingular1, meaningInEnglish, externalWordId FROM verbMeanings'
            ).fetchall(), [('раня', 'wounded', 98701)])
        choose.assert_not_called()

    @patch('flashcardcreator.userinput.ask_user_to_choose_a_row')
    def test_keeps_different_stresses_and_deduplicates_equivalent_spellings(self, choose):
        choose.side_effect = lambda rows: rows[0]
        self._import('побѐден = victory-related\nпобедѐн = defeated\nпобедѐн = duplicate\n')

        with sqlite3.connect(self.cards_path) as cards:
            rows = cards.execute(
                'SELECT masculineForm, meaningInEnglish, externalWordId FROM adjetives'
            ).fetchall()
        self.assertCountEqual(rows, [
            ('побѐден', 'victory-related', 52762),
            ('победѐн', 'defeated', 8278),
        ])
        self.assertEqual(self.output_path.read_text(encoding='utf-8').count(
            'already has flashcards'), 1)
        choose.assert_not_called()

    @patch('flashcardcreator.userinput.ask_user_to_choose_a_row')
    def test_unstressed_input_still_asks_and_legacy_id_prevents_a_duplicate(self, choose):
        choose.side_effect = lambda rows: next(row for row in rows if row[0] == 8278)
        with sqlite3.connect(self.cards_path) as cards:
            cards.execute('INSERT INTO adjetives (masculineForm, meaningInEnglish, externalWordId) '
                          'VALUES (?, ?, ?)', ('победен', 'old entry', 8278))

        self._import('победен = no automatic choice\nпобедѐн = same sense\n'
                     'побѐден = different sense\n')

        choose.assert_called_once()
        with sqlite3.connect(self.cards_path) as cards:
            self.assertCountEqual(cards.execute(
                'SELECT masculineForm, meaningInEnglish, externalWordId FROM adjetives'
            ).fetchall(), [
                ('победен', 'old entry', 8278),
                ('побѐден', 'different sense', 52762),
            ])


class TestParsedLineClass(unittest.TestCase):
    def setUp(self):
        self.parsed_line = ParsedLine("original line", "word", "translation",
                                      "word_type", "error", False)


    def test_word_type_setter_valid_word_type(self):
        self.parsed_line.word_type = "expression"
        self.assertEqual(self.parsed_line.word_type, "expression")


    def test_word_type_setter_invalid_word_type(self):
        self.parsed_line.word_type = "invalid_word_type"
        self.assertEqual(self.parsed_line.error,
                         f"Invalid word type. Must be one of {OTHER_WORD_TYPES}.")


    def test_word_type_setter_none_word_type(self):
        self.parsed_line.word_type = None
        self.assertEqual(self.parsed_line.error,
                         f"Invalid word type. Must be one of {OTHER_WORD_TYPES}.")


    def test_word_type_setter_empty_word_type(self):
        self.parsed_line.word_type = ""
        self.assertEqual(self.parsed_line.error,
                         f"Invalid word type. Must be one of {OTHER_WORD_TYPES}.")


class TestParseLineMethod(unittest.TestCase):
    def setUp(self):
        self.test_line_comment = "# This is a comment"
        self.test_line_comment_with_spaces = "   # This is a comment"
        self.test_line_empty = ""
        self.test_line_word_translation = "слово = word"
        self.test_line_word_translation_type = "слово = word = noun"
        self.test_line_invalid_format = "слово = word = noun = extra"
        self.test_line_latin_characters = "word = слово"


    def test_parse_line_handles_comment(self):
        parsed_line = parse_line(self.test_line_comment)
        self.assertTrue(parsed_line.is_comment)


    def test_parse_line_handles_comment_with_spaces(self):
        parsed_line = parse_line(self.test_line_comment_with_spaces)
        self.assertTrue(parsed_line.is_comment)


    def test_parse_line_handles_empty_line(self):
        parsed_line = parse_line(self.test_line_empty)
        self.assertTrue(parsed_line.is_comment)


    def test_parse_line_handles_word_translation(self):
        parsed_line = parse_line(self.test_line_word_translation)
        self.assertEqual(parsed_line.word_or_phrase, "слово")
        self.assertEqual(parsed_line.translation, "word")
        self.assertIsNone(parsed_line.word_type)
        self.assertIsNone(parsed_line.error)


    def test_parse_line_handles_word_translation_type(self):
        parsed_line = parse_line(self.test_line_word_translation_type)
        self.assertEqual(parsed_line.word_or_phrase, "слово")
        self.assertEqual(parsed_line.translation, "word")
        self.assertEqual(parsed_line.word_type, "noun")
        self.assertIsNone(parsed_line.error)


    def test_parse_line_handles_invalid_format(self):
        with self.assertRaises(ValueError):
            parse_line(self.test_line_invalid_format)


    def test_parse_line_handles_latin_characters(self):
        parsed_line = parse_line(self.test_line_latin_characters)
        self.assertIsNotNone(parsed_line.error)


if __name__ == '__main__':
    unittest.main()
