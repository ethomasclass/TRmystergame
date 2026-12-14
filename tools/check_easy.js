// Is there an easy-reading version of everything a player can read?      node BullMooseCase/tools/check_easy.js
// Reads the game's own source files, so a new or changed line shows up here. Exit code 1 if anything is missing.
const { easy, scan, bare, FILES, DIR } = require('./easy_lib.js'), fs = require('fs'), path = require('path');
const ctx = easy(), E = ctx.Easy, groups = ctx.EASY_TEXT, docs = ctx.EASY_DOCS;

// Looked at and not a line of its own: keys and drawing data in the code, the F3 debug panel, and the pieces that are joined into other lines.
const CODE = new Set(require('./easy_ignore.json'));

const known = new Set(); groups.forEach(g => g.items.forEach(([o]) => known.add(E.norm(bare(o)))));
const used = new Set(), missing = new Map(); let seen = new Map();
for (const f of FILES) for (const x of scan(E, f)) {
  if (CODE.has(x.s) || x.s === '{0} fps' || x.s.startsWith('F3 debug')) continue;
  if (!seen.has(x.s)) seen.set(x.s, f + ':' + x.line);
  if (known.has(x.s)) { used.add(x.s); continue; }
  const r = /\{\d+\}/.test(x.s) ? null : E.find(x.s);
  if (r === null) missing.set(x.s, f + ':' + x.line);
}
let bad = 0;
const say = (t, list) => { if (list.length) { bad += list.length; console.log(`\n${t} (${list.length})`); list.forEach(l => console.log('  ' + l)); } };
say('NO EASY VERSION', [...missing].map(([s, at]) => at + '  ' + s));

// the same {0} {1} on both sides, the same numbers, no doubled entries
const off = [], twice = [], first = new Map(), num = [];
for (const g of groups) for (const [o, e] of g.items) {
  const ph = s => [...new Set(s.match(/\{\d+/g) || [])].sort().join();
  if (e !== '=' && ph(o) !== ph(e)) off.push(o + '  ->  ' + e);
  const k = E.norm(o); if (first.has(k)) { if (first.get(k) !== e) twice.push(o); } else first.set(k, e);
  const nums = s => new Set((s.replace(/<[^>]+>|\{\d+[!*]?\}/g, ' ').match(/\d[\d,:.]*\d|\d/g) || []));
  if (e !== '=') for (const n of nums(o)) if (!nums(e).has(n)) num.push(`${n}:  ${o}  ->  ${e}`);
}
const marks = []; for (const g of groups) for (const [o, e] of g.items) if (/^<(i|b)>[^<]*<\/\1>$/.test(e) && !/<(i|b)>/.test(o)) marks.push(e);
say('ITALICS OR BOLD DOUBLED', marks); say('CHANGING PARTS DO NOT MATCH', off); say('TWO DIFFERENT EASY VERSIONS', twice); say('A NUMBER IS MISSING IN THE EASY VERSION', num);

// every document picture has its plain words
const pics = new Set();
for (const f of ['case.js', 'intrigue.js', 'opening.js']) for (const m of fs.readFileSync(path.join(DIR, f), 'utf8').matchAll(/assets\/(?:lobby|depot|news|pfister|packing|intrigue|puzzles)\/[\w.]+\.(?:png|jpg)/g)) pics.add(m[0]);
const PLAIN = /schrank_card|notebook\.png|greycoat_portrait|sounder|register_left|puzzles\/case|spectacle_case|masthead|egg/;   // looked at: no writing the player has to work out
say('DOCUMENT PICTURE WITH NO "IN PLAIN WORDS"', [...pics].filter(p => !docs[p] && !PLAIN.test(p)));

// cards: about 40 words at most before the More button (not counting the small "Real / Made up" line or a real quotation)
const words = s => s.replace(/<p class="src">[\s\S]*?<\/p>/g, ' ').replace(/<i>"[\s\S]*?"<\/i>/g, ' ').replace(/<[^>]+>/g, ' ').trim().split(/\s+/).filter(w => /\w/.test(w)).length;
const ctx2 = { window: {} }; require('vm').runInNewContext(fs.readFileSync(path.join(DIR, 'case.js'), 'utf8'), ctx2);
const longCards = []; let cards = 0; E.on = true;
for (const [id, c] of Object.entries(ctx2.window.CASE.clues)) { cards++; const h = E.h(c.body), ps = h.match(/<p>[\s\S]*?<\/p>/g) || [h], n = words(h) > 40 ? words(ps[0]) : words(h); if (n > 41) longCards.push(`${id}: ${n} words (original ${words(c.body)})`); }
say('CARD OVER ABOUT 40 WORDS', longCards);

const items = groups.reduce((a, g) => a + g.items.length, 0), same = groups.reduce((a, g) => a + g.items.filter(i => i[1] === '=').length, 0);
console.log(`\n${seen.size} pieces of text found in ${FILES.length} files; ${missing.size} with no easy version.`);
console.log(`${items} entries: ${items - same} reworded, ${same} kept as they are (names, headlines, short plain words). ${Object.keys(docs).length} document pictures explained. ${cards} cards checked for length.`);
process.exit(bad ? 1 : 0);
