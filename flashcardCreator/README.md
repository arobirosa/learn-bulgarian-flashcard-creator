# About the project

This tool will help you learn Bulgarian more efficiently saving you time and effort. It only generates flashcards for the irregular forms of the words.

## Goals and Motivation

- To provide a tool to learn the complexity of the Bulgarian verbs focussing on the irregular ones
- To allow any person to learn Bulgarian with their own handpicked vocabulary

## Advantages

You can study your own vocabulary with your own translations using [Ankiweb](https://ankiweb.net/). You can focus on only learning the irregular forms of the nouns, adjectives, adverbs and verbs.

## Features

* Generates flashcards for your own vocabulary. You can choose what words are important for you
* It generates additional flashcards for the irregular forms of the word
* By default, searches for the translation in English on [DeepL](https://www.deepl.com/translator) and [PONS's online dictionary](https://en.pons.com/translate/bulgarian-english/) and you can modify and extend those translations
* Stores the flashcards in a database which you can modify manually using the [SQLite Database Browser](https://sqlitebrowser.org/)

## Language preferences

Edit `conf/language.ini` in UTF-8 and restart the program. The default DeepL
pair is Bulgarian to British English. For Spanish translations, for example,
set `target_lang = ES` and leave `source_lang = BG`. Use language codes
accepted by DeepL. PONS suggestions are only added for Bulgarian to English.

You can translate the prompts independently. Under `[prompts]`, uncomment
the examples or add the exact English text on the left of `=` and your
translation on the right. Keep `{word}` where the word should appear.
Missing messages use English. Word types can have translated display names,
but the command-line values and saved word types stay the same.

The grammar dictionary still expects Bulgarian. Changing the preferences
does not rewrite existing cards or rename the database columns.

## Limitations

* Only irregular forms which are in the [grammar dictionary](https://rechnik.chitanka.info/w) are identified
* You have to enter your own vocabulary. If you want to spare time by using my flashcards, you can use [Ankiweb's decks with Bulgarian vocabulary](https://ankiweb.net/shared/decks?search=bulgarian)

# Getting stated

## Installation

On the terminal window, create a virtual environment and install the dependencies:

```bash
cd flashcardCreator
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Please run the script installDictionary.py to create a local copy of the grammatical classification of the words:

```bash
python3 installGrammaticalDictionary.py 
```

## Configuration

Create a new configuration file based on the template. You need to enter your DeepL API key to be able to search for translations in English.
```
cp apiKeys.ini.template apiKeys.ini
```

## Usage

### Export to Anki

From `flashcardCreator`, export the saved cards to a new UTF-8 CSV file.
This works offline with Python alone, without a translation key or a grammar
dictionary download.

```bash
python start.py --export-anki cards.csv
```

The default is all cards in `flashcards.sqlite`. Use `-d PATH` for another
flashcard database or add `--pending-only` for cards with no export date.
Neither command changes the database or its export dates. Choose a new
filename for each export. Existing files are never overwritten.

1. In Anki Desktop (2.1.54 or later), choose **File → Import** and open the CSV.
2. Check the preview and choose a deck. The file maps the database's read
   cards to **Basic** and write cards to **Basic (type in the answer)**.
   If your note types have different names, set `Basic` and
   `Basic (type in the answer)` under `[prompts]` in `conf/language.ini`
   to the names in your collection before exporting.
3. Review the duplicate settings before importing into an existing collection.
   Anki can match notes by the first field, and different answers can share a
   prompt. After importing, sync Anki Desktop to study the cards on AnkiWeb.

### Add words

Now you are ready to create your own flashcards. 

Add many words typing them:
```
python start.py --verbose --ask-word-continuously
```

To add words from a file:

```
python start.py --verbose ---input-file newWords.txt
```

To only add one word:

```
python start.py --verbose --word познавам 
```

# Help

## FAQ

* Is is possible to use other translation services or online dictionaries?

Yes, please create a feature request explaining what are the advantages over DeepL and PONS. If I have time, I will do the connection

* What is imported if a verb has a participle with multiple derivative forms like 'завалял'?

When having something like:
```
{'мин.деят.св.прич. м.р.': 'завалял', 
    'мин.деят.св.прич. мн.ч.': 'завалели', 
    'мин.деят.несв.прич. м.р.': 'завалял'}
```
The duplicated participles are combined and imported like this:
![particles With Multiple Derivate Forms Combination.jpg](docs/img/particlesWithMultipleDerivateFormsCombination.jpg)

## Troubleshooting

TODO To complete this section

## How to report a bug

TODO To complete this section

# Get involved

TODO To complete this section

# How to contribute

TODO To complete this section

# How to regerate the dependencies file

If you add new dependencies to the project, please regenerate the requirements.txt file using pip freeze:

```bash
pip freeze > requirements.txt
```