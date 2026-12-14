# The Bull Moose Case

A 45-minute classroom detective game for U.S. History. It is October 14, 1912, in Milwaukee, and Theodore Roosevelt has just been shot on his way to give a speech. The player is a private detective hired by the *Milwaukee Morning Star*. They walk through six places in 1912 Milwaukee, gather clues, question five suspects and give their report before Roosevelt's train leaves at 6:00 AM. The verdict is left open; the game is about weighing evidence.

## Playing it

The game is plain HTML and JavaScript with no build step. `index.html` is at the top of the repo.

- **Online:** turn on GitHub Pages for the `main` branch (root folder) and open the Pages address.
- **On your own computer:** the game loads its rooms with `fetch`, so opening `index.html` straight from disk won't work. Serve the folder instead, for example:

  ```
  python -m http.server 8000
  ```

  then open http://localhost:8000.

Handy links (add to the address):
- `?reading=easy` or `?reading=original`: start in Easy reading or the Original 1912 voice
- `?scene=pfister|station|packing|depot|news|lobby`: jump straight to a room (for testing)

## Teacher settings

On the title screen, click the brass lock in the bottom-right corner and type the teacher password. The panel sets music, text size, pace, hints, whether to skip the opening, and the **class reading level** (Original 1912 voice or Easy reading). You can change the password there, and settings are saved in the browser.

Players can also switch reading level themselves on the title menu, in Settings, or in the notepad, without losing progress.

## F3 panel

Press **F3** in a room to show the test panel: frame rate, camera, any errors, and every click area (people in red, clues in green and yellow). It also has the switch between the painted 3D cast and the 2D cast.

## What's in the repo

| Folder | What it is |
|---|---|
| `/` (top) | The playable game: `index.html`, the `.js` files, `casebook.css` |
| `assets/` | Everything the game shows: rendered rooms, walk and height maps, sprites, portraits, clue cards |
| `scenes/` | Blender Python scripts that build and render each room (`set_kit.py` is the shared kit) and export its walk data (`nav_export.py`, `street_nav.py`); `scenes/sprites/` builds the character sheets |
| `templates/` | Source art for the characters: sprite templates and the painted sheets made from them |
| `textures/` | Painted textures and poster art used by the room scripts |
| `assets_ext/` | CC0 models and textures from Poly Haven and ambientCG (see `CREDITS.md`) |
| `concepts/` | Concept plates for each set |
| `tools/` | Easy reading tools: `check_easy.js` (checks every piece of text has an easy version), `make_scripts_easy.js` (writes `docs/SCRIPTS_EASY.md`), `hook_easy_game.py`, plus `navtest.js` (walk and click tests to paste into the browser console) |
| `docs/` | `SCRIPTS_EASY.md` (every line in both reading levels, side by side) and planning notes |

## Rebuilding

The room scripts were written for the working folder, where the game lived in a `prototype/` subfolder, so they write to `prototype/assets/<room>/`. To rebuild a room, run its script with Blender 5.x and copy the output into `assets/<room>/`:

```
blender -b -P scenes/police_station.py
```

Each room writes `beauty.png`, `walkmask.png`, `depth16.png`, `light.png`, `nav.png` and `scene.json`. The street's walk data is rebuilt with `blender -b -P scenes/street_nav.py`.

To change Easy reading text, edit `simple_text.js`, then run `node tools/check_easy.js` and `node tools/make_scripts_easy.js`.

## Credits

The 3D models and textures from outside the project are CC0 and listed in `CREDITS.md`. Character and prop paintings were made in the author's own Google Flow project. Historical quotes are kept word for word; anything written for the game is ours.
