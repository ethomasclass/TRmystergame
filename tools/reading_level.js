// Reading level of the Easy lines in prototype/simple_text.js (Flesch-Kincaid grade).     node tools/reading_level.js [--all] [--top N] [--over G] [--json]
// No packages: our own syllable counter. Real quotations (<i>...</i> and "...") are left out of the count, because they stay word for word;
// so are {0} parts the game fills in. Lines kept as they are ('=') are measured on the original words.
// Lines under MIN words (button labels, names, headlines) are listed apart: the formula means nothing on two or three words.
const fs = require('fs'), path = require('path'), vm = require('vm');
const DIR = path.join(__dirname, '..', 'prototype');
const args = process.argv.slice(2), opt = k => { const i = args.indexOf(k); return i < 0 ? null : args[i + 1]; };
const TOP = +(opt('--top') || 20), OVER = +(opt('--over') || 6), MIN = +(opt('--min') || 8);

const ctx = {}; ctx.globalThis = ctx; vm.createContext(ctx);
const FILE = opt('--file') || path.join(DIR, 'simple_text.js');   // --file: measure another copy, e.g. a backup
vm.runInContext(fs.readFileSync(FILE, 'utf8'), ctx, { filename: 'simple_text.js' });

// ---- syllables: vowel groups, with the usual English fixes
const EXCEPT = { the: 1, every: 2, business: 2, colonel: 2, people: 2, idea: 3, area: 3, real: 1, poem: 2, being: 2, quiet: 2, science: 2,
  create: 2, created: 3, roosevelt: 3, theodore: 3, milwaukee: 3, schrank: 1, pfister: 2, armour: 2, baer: 1, taft: 1, morgan: 2, gilpatrick: 3,
  menomonee: 4, auditorium: 5, every1: 2, mr: 2, mrs: 2, dr: 2, pm: 2, am: 2, ok: 2, toward: 2, towards: 2, period: 3, piano: 3, radio: 3,
  lion: 2, quiet1: 2, cruel: 2, fuel: 2, hour: 1, hours: 1, our: 1, fire: 1, fired: 1, tired: 1, hired: 1, wire: 1, wires: 1, wired: 1, sure: 1, whole: 1,
  some: 1, come: 1, done: 1, gone: 1, one: 1, once: 1, none: 1, eyes: 1, lives: 1, gives: 1, moves: 1, loves: 1, made: 1, page: 1, pages: 2,
  houses: 2, places: 2, faces: 2, judges: 2, horses: 2, voices: 2, notepad: 2, newspaper: 3, newspapers: 3, someone: 2, sometimes: 2, anyone: 3,
  everyone: 3, everything: 3, everybody: 4, maybe: 2, ogden: 2, j: 1, p: 1, w: 3, g: 1, st: 1, vs: 2, ceo: 3, perkins: 2, pinchot: 2, keane: 1, walt: 1 };
function syllables(word) {
  let w = word.toLowerCase().replace(/[^a-z]/g, '');
  if (!w) return 0;
  if (EXCEPT[w] != null) return EXCEPT[w];
  if (w.length <= 3) return 1;
  let s = w.replace(/^(police|every|some|note|home|time|whole|safe|life|fire|care|hope|use|love|base|line|shoe|state|place|any|no)(?=[a-z]{3})/, m => m.replace(/e$/, ''))   // something, notebook
    .replace(/e(ful|ly|ment|ness|less)$/, '$1')                                          // careful, lately
    .replace(/(?:[^laeiouyszcgxh]es|[^laeiouy]ed|[^laeiouy]e)$/, '').replace(/^y/, '');   // makes, named, made (but glasses, places stay)
  let n = (s.match(/[aeiouy]{1,2}/g) || []).length;
  if (/(ia|eo|ua|uo|io(?!n))(?![aeiouy])/.test(s) && !/(cial|tial|cious|tious|geo|cian|gion)/.test(s)) n++;   // idea, video, actual, radio
  if (/ted$|ded$/.test(w)) n++;                                       // wanted, ended
  return Math.max(1, n);
}

if (opt('--syl')) { console.log(opt('--syl').split(',').map(w => w + ':' + syllables(w)).join(' ')); process.exit(0); }

const NAMES = /^(Roosevelt|Theodore|Morgan|Taft|Armour|Baer|Schrank|Perkins|Pinchot|Milwaukee|Gilpatrick|Pfister|Progressive|Republican|Republicans|Socialist|Socialists|Seidel|Debs|Wilson|Sinclair|Kessler|Baum|Northern|Securities|Pennsylvania|Mississippi|Berryman|Michtom|McKinley|Wisconsin|Chicago|America|American|Congress|Supreme|Hepburn|Sherman|Antitrust|Colonel|President|Detective)$/;

// ---- one line of easy text -> what we measure
const end = q => /[.!?]["'”]?\s*$/.test(q) ? '. ' : ' ';   // a quotation that ends a sentence still ends it
function plain(s) {
  return String(s)
    .replace(/<p class="src">[\s\S]*?<\/p>/g, ' ')                     // the small "Real / Made up" line is measured on its own elsewhere
    .replace(/<i>([\s\S]*?)<\/i>/g, (m, q) => end(q))                   // quotations and document words: kept word for word
    .replace(/"([^"]*)"|“([^”]*)”/g, (m, a, b) => end(a || b || ''))   // quoted speech or headlines
    .replace(/<b>([^a-z<]*)<\/b>/g, (m, q) => end(q))                   // a telegram or document in capitals
    .replace(/<br\s*\/?>/g, '. ').replace(/<[^>]+>/g, ' ')
    .replace(/\{\d+[!*]?\}/g, ' ')
    .replace(/&[a-z]+;|&#\d+;/g, ' ')
    .replace(/\s+/g, ' ').trim();
}
function measure(s) {
  const t = plain(s);
  const words = (t.match(/[A-Za-z][A-Za-z'’.-]*/g) || []).map(w => w.replace(/[.'’-]+$/, '')).filter(w => /[a-z]/i.test(w) && !/^[A-Z]$/.test(w));
  // sentences: . ! ? (and a colon or semicolon that ends a clause before a capital) — not "Mr." "J." "P.M."
  const cut = t.replace(/\b(Mr|Mrs|Dr|St|Gen|Col|Sen|vs|Jr)\./g, '$1').replace(/\b([A-Z])\./g, '$1').replace(/\b(a\.m|p\.m)\./gi, 'pm');
  let sentences = (cut.match(/[.!?…]+(?=\s|$|["')\]])/g) || []).length;
  if (!/[.!?…]["')\]]?\s*$/.test(cut)) sentences++;
  sentences = Math.max(1, sentences);
  const syl = words.reduce((a, w) => a + syllables(w), 0), n = words.length;
  const fk = y => n ? Math.round((0.39 * (n / sentences) + 11.8 * (y / n) - 15.59) * 10) / 10 : 0;
  // the same, with every name (a capital letter not at the start of a sentence, or a known name) counted as one syllable:
  // shows when a line is "hard" only because it says Roosevelt, Northern Securities or Progressive Party
  const starts = new Set(); (' ' + cut).replace(/(^\s*|[.!?:\u2026]["')\]]?\s+)([A-Z][\w'\u2019-]*)/g, (m, a, w) => starts.add(w));
  const named = words.reduce((a, w) => a + (/^[A-Z]/.test(w) && (!starts.has(w) || NAMES.test(w)) ? 1 : syllables(w)), 0);
  return { text: t, words: n, sentences, syl, grade: fk(syl), named: fk(named) };
}

const rows = [];
for (const g of ctx.EASY_TEXT) for (const [o, e] of g.items) {
  const easy = e === '=' ? o : e, m = measure(easy);
  rows.push({ scene: g.scene, orig: o, easy, same: e === '=', ...m });
}
for (const [p, t] of Object.entries(ctx.EASY_DOCS || {})) rows.push({ scene: 'In plain words: ' + p, orig: p, easy: t, same: false, ...measure(t) });

const long = rows.filter(r => r.words >= MIN), short = rows.filter(r => r.words > 0 && r.words < MIN);
const avg = a => a.length ? Math.round(a.reduce((x, r) => x + r.grade, 0) / a.length * 100) / 100 : 0;
const wavg = a => { const W = a.reduce((x, r) => x + r.words, 0), S = a.reduce((x, r) => x + r.sentences, 0), Y = a.reduce((x, r) => x + r.syl, 0); return Math.round((0.39 * W / S + 11.8 * Y / W - 15.59) * 100) / 100; };
const over = long.filter(r => r.grade > OVER).sort((a, b) => b.grade - a.grade);

if (args.includes('--json')) { console.log(JSON.stringify({ avg: avg(long), all: wavg(rows), over }, null, 1)); process.exit(0); }
console.log(`Easy lines measured: ${long.length} of ${MIN}+ words (${short.length} shorter labels left out of the grade).`);
console.log(`Average Flesch-Kincaid grade, line by line: ${avg(long)}.   All easy text taken together: ${wavg(rows)}.`);
console.log(`Lines above grade ${OVER}: ${over.length}\n`);
console.log(args.includes("--all") ? `All lines above grade ${OVER}:` : `Worst ${TOP}:`);
for (const r of (args.includes('--all') ? over : [...long].sort((a, b) => b.grade - a.grade).slice(0, TOP)))
  console.log(`  ${r.grade.toFixed(1).padStart(5)}  (names as 1 syllable: ${r.named.toFixed(1)})  [${r.words}w/${r.sentences}s]  ${r.easy.replace(/\s+/g, ' ').slice(0, 220)}`);
process.exit(0);
