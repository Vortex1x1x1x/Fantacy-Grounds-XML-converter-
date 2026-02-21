# Fantasy Grounds XML -> Beginner-Friendly 5e PDF

This project converts a Fantasy Grounds VTT character `.xml` file into a readable PDF styled like a classic 5e sheet, with extra helper text aimed at newer players:

- Attack roll helpers (`d20 + mod`)
- Damage roll summaries
- Spell helper lines (attack bonus, save DC, damage)
- Ability modifiers, saves, and skill bonuses

## Why this approach

- **Small dependency footprint:** one runtime dependency (`reportlab`)
- **Portable:** pure Python CLI script works across most modern Linux distros with Python 3.10+
- **AppImage-ready:** includes packaging notes so you can ship a self-contained Linux app

## Usage

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python3 converter.py /path/to/character.xml ./character-sheet.pdf
```

## Simple desktop GUI

A built-in Tkinter GUI is included for users who don't want to use the terminal.

```bash
python3 gui.py
```

In the GUI:
- choose the input `.xml` file
- choose the output folder
- click **Convert to PDF**

The PDF file name defaults to the XML file name (for example `my-character.xml` -> `my-character.pdf`).

## Build an AppImage (recommended distribution)

A practical route is:

1. Build a standalone executable with `pyinstaller --onefile converter.py`
2. Wrap it into an AppImage using `appimage-builder`

High-level steps:

```bash
pip install pyinstaller
pyinstaller --onefile --name fgxml2pdf converter.py
# binary appears in dist/fgxml2pdf

# install appimage-builder (see official docs for your distro)
# then package dist/fgxml2pdf into AppImage with your preferred recipe
```

This keeps user dependencies minimal: they only need to download and run the AppImage.

## Notes on Fantasy Grounds XML differences

Fantasy Grounds exports can vary by ruleset/module. The parser in `converter.py` is tolerant and tries multiple common tag names. If your XML uses a different structure, add new tag aliases in the parser functions.
