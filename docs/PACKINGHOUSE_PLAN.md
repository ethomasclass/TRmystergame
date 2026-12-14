# Armour's scene: a packing house in the Menomonee Valley

Decided Dec 10, 2026:
- Ellis chose an **unnamed** packing house in Milwaukee's real packing district.
- J. Ogden Armour is there on business.
- Armour leaves the Pfister. Morgan and Taft stay there.
- The end card says Armour & Co. itself was in Chicago, at the Union Stock Yards.
- Nothing gory: carcasses hang on hooks, with sawdust, steam and grime. No blood pools, no killing shown.
- Build it after the usage reset (Dec 11, 22:00 UTC).

## The lesson

The Progressive Era fight over food and work. Students compare what the 1906 laws changed with what was still wrong in 1912.

- **Changed by 1912:**
  - the Meat Inspection Act and Pure Food and Drug Act (1906)
  - federal inspectors on site
  - the "U.S. Inspected and Passed" stamp
- **Still wrong in 1912:**
  - long shifts on cold, wet floors and no ventilation
  - knife and hook injuries with no compensation
  - boys at work
  - immigrant workers paid by the piece
- **Armour's motive against Roosevelt:**
  - TR pushed the 1906 law through after *The Jungle*.
  - He called the big packers the "beef trust".
  - The packers fought the inspection rules, especially who would pay for them.

## The room (one 3D set, about the size of the police station)

The camera is the same cut-away iso as the other rooms. It is night, but a late shift is still working.

- **Cutting floor** (centre): an overhead rail with hooks, and five or six dressed carcasses hanging on it, drawn as simple shapes in pale fat-white and dark red.
  - Sawdust on a tile floor, with a drain gutter.
  - Wooden cutting tables with cleavers on them. No blood.
- **Steam:** the scalding vats behind a half wall, with steam haze and hissing pipes overhead.
- **Inspector's desk** (by the door): a stamp and inkpad, a tag spike, and the inspector's logbook.
- **Foreman's office** (a glass-partitioned corner, up two steps):
  - Armour stands here in his grey suit, away from the mess.
  - The company letter is on the desk.
- **Wall by the time clock:** the work rules board, the time clock, and a rack of punch cards.
- **Catwalk / stairs:** a broken safety rail with a rope tied across it.
- **Lights:** bare electric bulbs in cages, one swinging. The light is cold, with warm pools of light.
- **Sound:** dripping, a chain hoist clanking, hissing steam, a far-off whistle, low voices in other languages (no words), and room-tone hum. This reuses `setIndoor`, with a new bed.

Walkable floor: the centre aisle between the carcass rail and the tables, the desk corner and the office steps. The office floor is walkable so the player can stand by Armour.

## Clues

| id | kind | where | what it shows | source note on the card |
|---|---|---|---|---|
| `stamp` | item | inspector's desk | The "U.S. Inspected and Passed" stamp and a carcass tag. Inspection is real now. | The 1906 Meat Inspection Act put federal inspectors in plants that shipped across state lines. |
| `inspector_log` | fact | inspector's desk | Logbook: "condemned" carcasses tonight, and a note saying the inspector is one man for the whole night shift. | The entries are the game's. Understaffed inspection was a real complaint. |
| `rules` | fact | time clock wall | Work rules: a 10-hour shift, fines for lateness, a cut to piece rates, "No talking". | The wording is the game's, based on rules of the time. |
| `jungle` | fact | pinned in the foreman's office | Newspaper clipping on *The Jungle* (1906) and the uproar over it. | Sinclair's book is real. The clipping text is the game's own summary, not a quote. |
| `child_ledger` | fact | time clock rack | Pay ledger: several workers listed as "boy", with low pay. | The entries are the game's. Boys did work in packing houses. |
| `rail` | fact | catwalk | A broken safety rail with a rope across it, and a note about a worker hurt last month. | The game's. Injuries were common and rarely paid for. |
| `company_letter` | item (Armour's lie-breaker) | office desk | Company letter: the firm will "resist" paying for inspectors and rules that "hurt the trade". | **Invented document.** It reflects the packers' real 1906 fight over inspection costs and rules. The card must say it is a recreation. |

Armour's dialogue (the lines are written later):
- First he claims he only came to see the plant and has nothing against Roosevelt.
- `company_letter` breaks that lie. It shows his firm's fight with TR's inspection law, which is a real reason to want TR beaten. But it is a motive, not a shot fired.
- The Schrank evidence (his papers, the ledger) still points to a lone shooter.

## Flow props (put them in the assets artifact under `packinghouse/`)

| file | size | what | background |
|---|---|---|---|
| `inspected_stamp.png` | 768×768 | Brass hand stamp, an inkpad, and a paper tag reading "U.S. INSPECTED AND PASSED" with a circle mark | #FF00FF |
| `inspector_logbook.png` | 1024×768 | Open logbook with columns (date, lot, passed, condemned), mostly scrawl; only "Oct 14" and "condemned" read | #FF00FF |
| `work_rules.png` | 768×1024 | Printed rules sheet, with "RULES" and about 6 short numbered lines; keep the text short and real-sounding | #FF00FF |
| `jungle_clipping.png` | 768×1024 | Yellowed newspaper clipping with the headline "THE JUNGLE" and a little column of illegible text | #FF00FF |
| `pay_ledger.png` | 1024×768 | Pay ledger page, scrawl except a few "boy" entries and small sums | #FF00FF |
| `company_letter.png` | 768×1024 | Letterhead with a cattle-head emblem and no company name, a scrawled body, and a signature scrawl | #FF00FF |
| `time_clock.png` | 512×768 | Oak wall time clock with a card rack | #FF00FF |
| `plant_sign.png` | 1024×256 | Painted sign "PACKING HOUSE · NO 3 FLOOR · KEEP OFF THE RAIL" | none |
| `carcass_sheet.png` | 1024×1024 | 3 hanging dressed carcass sides on hooks, non-gory, pale fat with dark red, painted like the other props | #FF00FF |

Readable text: only the words listed above. Anything else is scrawl; `scenes/tools/scribble_text.py` can clean it if needed.

## Build notes (after the reset)

- `scenes/packing_house.py` imports `gilpatrick_lobby as L`, like `police_station.py`.
- In the game, `?scene=packing`, and `SPEAKER = 'armour'`.
- Points: `lobby_start`, `lobby_exit`, `clerk` (Armour), `clue_*` / `*_stand`.
- Armour's sprite and portrait are ready: `assets/ink/armour.*` and `assets/dialog/ink/armour_*`.
- Route: from the street or the map. Decide this when the Pfister and the depot are wired.

## Flow props received (Dec 10, 17:02 UTC), in `flow/in/packinghouse/`

Six props are here: inspected_stamp, inspector_logbook, work_rules, jungle_clipping, pay_ledger and company_letter. Clean the text when the room is built:

- **work_rules:**
  - Paint out the six lorem-ipsum lines and typeset six period rules (wording below).
  - Mark the card as a recreation.
  1. "Work begins at the 6 o'clock whistle. Late men lose the hour."
  2. "No talking on the killing floor."
  3. "Knives are the workman's own and must be kept sharp."
  4. "Injured men report to the foreman. The company is not responsible for accidents."
  5. "Boys under 16 must show a certificate of age."
  6. "Wages are paid Saturday. Absent men forfeit the week's bonus."
- **jungle_clipping:**
  - Turn the body columns and the "Totally Newshouse" byline into illegible newsprint.
  - Keep "THE JUNGLE" and the engraving.
- **inspector_logbook:** scribble out "good", "The may be", "woul", "planned" and "of". Only "Oct 14" and "condemned" should read. Use `scenes/tools/scribble_text.py`.
- **company_letter:** scribble out "Dear", "location", "the", "with" and "company" so the whole letter is scrawl.
- **pay_ledger, inspected_stamp:** fine as they are.

Still to come from Flow: time_clock, plant_sign, carcass_sheet.
