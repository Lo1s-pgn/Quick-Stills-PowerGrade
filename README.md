# Quick-Stills-PowerGrade

A simple script to quickly generate a text thumbnail for your Powergrades.
Every Powergrade of a selected album will be duplicated into a new album, and the script will use their name to generate the thumbnail.

## Install

Copy the **`Color`** folder from this repository into Resolve’s Fusion **`Scripts`** folder.

| Platform | Scripts folder |
|----------|----------------|
| macOS | `~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/` |
| Windows | `%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\` |
| Linux | `~/.local/share/DaVinciResolve/Fusion/Scripts/` |

Merge with the existing `Color` folder if Resolve already has one. No restart needed — open **Workspace → Scripts** to refresh the menu.

## How to use it

**Requirements**

- DaVinci Resolve Studio (scripting API)
- External scripting enabled in Resolve preferences
- Color page open
- A PowerGrade album selected in the Gallery

**Steps**

1. Open the Color page.
2. Select a PowerGrade album in the Gallery.
3. Run **Workspace → Scripts → Color → QuickStillsPowerGrade**.
4. A new album appears named `{Your Album} — Quick Stills` with labeled duplicates.

Open **Window → Console** to see progress and any errors.

## Customize thumbnails

Edit the constants at the top of **`Color/lib/label_image.py`** (inside your Resolve Scripts folder after install).

| Constant | What it does |
|----------|----------------|
| `BACKGROUND_COLOR` | Thumbnail background |
| `TEXT_COLOR` | Label text color |
| `FONT_PATHS` | Font file(s) to try, in order |
| `PADDING_RATIO` | Margin around text; font size auto-fits inside this area |

## Behavior

- **Originals are unchanged** — duplicates are added to a new PowerGrade album.
- Each duplicate keeps the same grade (DRX) and label as the source.
- The thumbnail image is replaced with a generated PNG before import.
- If `{Album} — Quick Stills` already exists, the script uses `{Album} — Quick Stills (2)`, etc.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| "Could not connect to Resolve" | Ensure Resolve Studio is running; on macOS, LAN IP fallback is built in. |
| "Not a PowerGrade album" | Click a PowerGrade album in the Gallery, not a Stills album. |
| "Gallery album is empty" | Add PowerGrades to the album first. |
| Import failed for an item | Check Console for that item; export may have failed for that grade. |

## License

This project is distributed under **GNU GPL v3**.
