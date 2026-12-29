import csv
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from flashcardcreator.language import prompt


PROJECT = Path(__file__).resolve().parents[1]


class TestAnkiExport(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.db = self.directory / 'cards #1.sqlite'
        self.output = self.directory / 'cards.csv'
        # Use the actual schema and views without depending on the user's vocabulary.
        uri = (PROJECT / 'flashcards.sqlite').as_uri() + '?mode=ro'
        with closing(sqlite3.connect(uri, uri=True)) as source, \
                closing(sqlite3.connect(self.db)) as db:
            for (sql,) in source.execute(
                    "SELECT sql FROM sqlite_master WHERE type IN ('table', 'view')"):
                db.execute(sql)
            db.execute("""INSERT INTO otherWordTypes (word, meaningInEnglish, typeInCard, tags)
                          VALUES (?, ?, 0, ?)""",
                       ('добър ден', 'hello, "there"\nagain', 'greeting, two words'))
            db.execute("""INSERT INTO nouns (noun, meaningInEnglish, genderAbrev,
                                             irregularPluralEnding, flashcardExportDate)
                          VALUES ('мъж', 'man', 'm', 'мъже', '2024-01-01')""")
            db.commit()

    def run_cli(self, *args):
        # No site packages, API keys, display or grammatical database needed.
        return subprocess.run([sys.executable, '-S', PROJECT / 'start.py', *args],
                              cwd=self.directory, capture_output=True, encoding='utf-8')

    def test_export_both_note_types_without_changing_the_database(self):
        before = self.db.read_bytes()
        result = self.run_cli('-d', self.db, '--export-anki', self.output)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.db.read_bytes(), before)
        with self.output.open(encoding='utf-8', newline='') as csv_file:
            rows = list(csv.reader(csv_file))
        self.assertEqual(rows[:5], [
            ['#separator:Comma'], ['#html:false'], ['#notetype column:1'],
            ['#tags column:4'], ['#columns:Note Type', 'Front', 'Back', 'Tags']])
        write = prompt('Basic (type in the answer)')
        self.assertEqual(rows[5:], [
            [prompt('Basic'), 'hello, "there"\nagain', 'добър ден', 'greeting two_words'],
            [write, 'man (plural)', 'мъже', 'nouns'],
            [write, 'man (singular with gender)', 'един мъж', 'nouns']])

    def test_pending_only_uses_the_existing_export_dates(self):
        self.db.rename(self.directory / 'flashcards.sqlite')
        result = self.run_cli('--export-anki', self.output, '--pending-only')
        self.assertEqual(result.returncode, 0, result.stderr)
        with self.output.open(encoding='utf-8', newline='') as csv_file:
            rows = list(csv.reader(csv_file))[5:]
        self.assertEqual([row[2] for row in rows], ['добър ден'])

    def test_missing_source_does_not_create_either_file(self):
        result = self.run_cli('--export-anki', self.output)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.directory / 'flashcards.sqlite').exists())
        self.assertFalse(self.output.exists())

    def test_existing_file_is_not_overwritten(self):
        self.output.write_bytes(b'keep me')
        result = self.run_cli('-d', self.db, '--export-anki', self.output)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.output.read_bytes(), b'keep me')

    def test_export_is_separate_from_word_import(self):
        for args in [('--export-anki', self.output, '--word', 'дума'),
                     ('--export-anki', self.output, '--output-file', 'log.txt'),
                     ('--pending-only', '--word', 'дума')]:
            with self.subTest(args=args):
                result = self.run_cli('-d', self.db, *args)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(self.output.exists())
