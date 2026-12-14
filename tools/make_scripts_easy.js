// Writes BullMooseCase/SCRIPTS_EASY.md from the game's own words.      node BullMooseCase/tools/make_scripts_easy.js
const { easy } = require('./easy_lib.js'), fs = require('fs'), path = require('path');
const ctx = easy(), blanks = s => s.replace(/\{(\d+)[!*]?\}/g, '[...]');
const md = s => blanks(s).replace(/<\/?i>/g, '_').replace(/<\/?b>/g, '**').replace(/<br\s*\/?>/g, ' / ').replace(/<[^>]+>/g, '').replace(/\|/g, '\\|').replace(/\n/g, ' ');
const out = ['# The Bull Moose Case: every line, original and easy', '',
  'Made by `tools/make_scripts_easy.js` from `prototype/simple_text.js`. Change the words there, not here, then run the script again.', '',
  '"[...]" is a part the game fills in, such as a name or a number. Lines that are the same in both are listed at the end of each scene.', ''];
for (const g of [...ctx.EASY_TEXT].sort((a, b) => (/^\d/.test(a.scene) ? 0 : 1) - (/^\d/.test(b.scene) ? 0 : 1) || (/^\d/.test(a.scene) ? a.scene.localeCompare(b.scene) : 0))) {
  out.push('## ' + g.scene, '', '| Original 1912 voice | Easy reading |', '|---|---|');
  for (const [o, e] of g.items) if (e !== '=') out.push(`| ${md(o)} | ${md(e)} |`);
  const same = [...new Set(g.items.filter(i => i[1] === '=').map(i => md(i[0])))].filter(s => /[A-Za-z]{2}/.test(s));
  out.push('', ...(same.length ? ['Same in both: ' + same.join(' · '), ''] : []));
}
out.push('## Document pictures: the "In plain words" panel', '', '| Picture | In plain words |', '|---|---|', ...Object.entries(ctx.EASY_DOCS).map(([p, t]) => `| ${p.replace('assets/', '')} | ${md(t)} |`), '');
fs.writeFileSync(path.join(__dirname, '..', fs.existsSync(path.join(__dirname, '..', 'docs')) ? 'docs' : '', 'SCRIPTS_EASY.md'), out.join('\n')); console.log('wrote SCRIPTS_EASY.md,', out.length, 'lines');
