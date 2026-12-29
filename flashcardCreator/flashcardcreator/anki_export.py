"""Export the database's read and write cards as an Anki text import."""
import csv
import sqlite3
from contextlib import closing
from pathlib import Path

from flashcardcreator.language import prompt


def _cards(db):
    views = (
        ('ankiWebCardsReadAnswer', prompt('Basic')),
        ('ankiWebCardsWriteAnswer', prompt('Basic (type in the answer)')),
    )
    for view, note_type in views:
        for front, back, tags in db.execute(
                f'SELECT front, back, tags FROM {view} ORDER BY front, back, tags'):
            # The database separates tags with commas. Anki uses spaces.
            labels = ['_'.join(tag.split()) for tag in (tags or '').split(',') if tag.strip()]
            yield note_type, front, back, ' '.join(labels)


def export_anki(database_file, csv_file, pending_only=False):
    """Write a new UTF-8 file and return the card count. Never mark cards as exported."""
    uri = Path(database_file).resolve().as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True)) as source, \
            closing(sqlite3.connect(':memory:')) as snapshot:
        source.backup(snapshot)
        if not pending_only:
            # Both views filter on flashcardExportDate IS NULL. Clear dates only
            # in memory so we can reuse their rules for all the inflected forms.
            for table in ('nouns', 'adjetives', 'verbs4', 'otherWordTypes', 'wordOrder'):
                snapshot.execute(f'UPDATE {table} SET flashcardExportDate = NULL')
        cards = list(_cards(snapshot))

    with open(csv_file, 'x', encoding='utf-8', newline='') as output:
        writer = csv.writer(output)
        writer.writerow(['#separator:Comma'])
        writer.writerow(['#html:false'])
        writer.writerow(['#notetype column:1'])
        writer.writerow(['#tags column:4'])
        writer.writerow(['#columns:Note Type', 'Front', 'Back', 'Tags'])
        writer.writerows(cards)
    return len(cards)
