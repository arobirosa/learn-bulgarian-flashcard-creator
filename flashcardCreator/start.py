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

# Import vocabulary or export existing flashcards.

import argparse
import logging.config
import sqlite3

from flashcardcreator.anki_export import export_anki
from flashcardcreator.util import OTHER_WORD_TYPES
from flashcardcreator.language import prompt

logger = logging.getLogger(__name__)


def help_text(english):
    # argparse treats percent signs in help messages as format specifiers.
    return prompt(english).replace('%', '%%')


parser = argparse.ArgumentParser(
    prog='flashcardCreatorBG',
    description=prompt('Selects vocabulary and generates flashcards for studying'))
parser.add_argument('-d', '--flashcard-database', type=str,
                    default='flashcards.sqlite')
parser.add_argument('-v', '--verbose', action='store_true',
                    help=help_text('Shows what the flash generator is doing'))
parser.add_argument('-vv', '--debug', action='store_true',
                    help=help_text('Shows debug information'))

action = parser.add_mutually_exclusive_group(required=True)
action.add_argument('-a', '--ask-word-continuously',
                    action='store_true',
                    help=help_text('Ask the user to enter one or more words'))
action.add_argument('-w', '--word', dest='word_to_import',
                    metavar='WORD',
                    help=help_text('One word as parameter in the command line'))
action.add_argument('-i', '--input-file', dest='input_file_path',
                    help=help_text('A file with words to import. It must exist. Please check the file format in the documentation.'))
action.add_argument('--export-anki', metavar='FILE',
                    help=help_text('Export all flashcards to a new Anki CSV file'))
parser.add_argument('--pending-only', action='store_true',
                    help=help_text('Only export cards without an export date'))
parser.add_argument('-o', '--output-file',
                    dest='output_file_path',
                    type=str,
                    help=help_text('A file where you want to store the results of the import. If it exists, the lines will be appended.'))
parser.add_argument('-t', '--other-word-type',
                    choices=OTHER_WORD_TYPES,
                    help=help_text('If the word cannot be found in the grammar dictionary, imports it with this word type'))

global_arguments = parser.parse_args()
logger.debug(f'Received parameters: {global_arguments}')
if global_arguments.export_anki is not None:
    if (global_arguments.output_file_path is not None
            or global_arguments.other_word_type is not None):
        parser.error(prompt('Cannot use --output-file or --other-word-type with --export-anki'))
    try:
        count = export_anki(global_arguments.flashcard_database,
                            global_arguments.export_anki,
                            pending_only=global_arguments.pending_only)
    except (OSError, sqlite3.Error) as error:
        parser.error(str(error))
    print(prompt('Exported {count} cards to {file}').format(
        count=count, file=global_arguments.export_anki))
    parser.exit()
if global_arguments.pending_only:
    parser.error(prompt('--pending-only requires --export-anki'))
if global_arguments.ask_word_continuously and global_arguments.other_word_type is not None:
    parser.error(
        prompt("The parameter --other-word-type can only be used when only word is imported"))
if global_arguments.input_file_path and global_arguments.output_file_path is None:
    parser.error(prompt("The parameter --output-file is missing"))

# Only word imports need Tk dialogs and initialise the online translation clients.
from tkinter import messagebox
from flashcardcreator.main import set_flashcard_database, \
    load_logging_configuration, WordFinder, \
    import_words_from_text_file
from flashcardcreator.userinput import ask_user_for_a_word_and_a_type

set_flashcard_database(global_arguments.flashcard_database)
load_logging_configuration(debug=global_arguments.debug,
                           verbose=global_arguments.verbose)


def find_word_and_create_flashcards(word_to_import, other_word_type):
    """
    Finds and creates the flashcards for the given word
    :param other_word_type: Type of the word if it isn't found in the grammar dictionary
    :param word_to_import: Flashcards will be created for this word
    :return: None if the word wasn't found. True if the flash card was created. False if the creation was aborted.
    """
    found_word = WordFinder.find_word_with_english_translation(word_to_import,
                                                               other_word_type)
    if found_word is None or found_word.exists_flashcard_for_this_word():
        return None
    if not found_word.create_flashcard():
        return False
    found_word.create_flashcards_for_linked_words()
    return True


def show_word_not_found_dialog(word):
    message = prompt("The word {word} cannot be found or has already flashcards")
    messagebox.showinfo(prompt("Error"), message.replace('{word}', word))


if global_arguments.word_to_import:
    find_word_and_create_flashcards(global_arguments.word_to_import,
                                    global_arguments.other_word_type)
elif global_arguments.ask_word_continuously:
    while True:
        result_tuple = ask_user_for_a_word_and_a_type()
        if not result_tuple:
            logger.info("The user wants to exit")
            break
        word_to_import, word_type = result_tuple
        logger.debug(f'The user entered the word {word_to_import}')
        creation_result = find_word_and_create_flashcards(word_to_import,
                                                          word_type)
        if creation_result is None:
            show_word_not_found_dialog(word_to_import)
    logger.info("Exiting")
elif global_arguments.input_file_path:
    import_words_from_text_file(global_arguments.input_file_path,
                                global_arguments.output_file_path)
