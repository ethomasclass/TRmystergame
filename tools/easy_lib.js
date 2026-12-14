// Shared by check_easy.js and make_scripts_easy.js: finds every piece of text the game can show, by reading the source files.
const fs = require('fs'), path = require('path'), vm = require('vm');
if (!process.execArgv.includes('--expose-internals')) {   // Node's own copy of the acorn parser; nothing to install
  const r = require('child_process').spawnSync(process.execPath, ['--no-warnings', '--expose-internals', ...process.argv.slice(1)], { stdio: 'inherit' });
  process.exit(r.status);
}
const acorn = require('internal/deps/acorn/acorn/dist/acorn');
const DIR = fs.existsSync(path.join(__dirname, '..', 'prototype')) ? path.join(__dirname, '..', 'prototype') : path.join(__dirname, '..');   // working folder or the repo
const FILES = ['index.html', 'game.js', 'case.js', 'interview.js', 'boss.js', 'intrigue.js', 'stakes.js', 'opening.js', 'guide.js', 'casebook.js', 'score.js'];

function easy() {
  const ctx = { console, EASY_LOAD: true }; ctx.globalThis = ctx; vm.createContext(ctx);
  for (const f of ['simple_text.js', 'simple.js']) if (fs.existsSync(path.join(DIR, f))) vm.runInContext(fs.readFileSync(path.join(DIR, f), 'utf8'), ctx, { filename: f });
  return ctx;
}

// ---- text inside HTML, in the same pieces the game looks up
const INLINE = /^<\/?(b|i|br|em|strong)>$/;
function pieces(E, s) {
  const out = [];
  const visit = n => {
    if (typeof n === 'string') { if (E.norm(n)) out.push(E.norm(n)); return; }
    for (const m of (n.open || '').matchAll(/\s(?:alt|title|aria-label|placeholder)="([^"]*)"/g)) if (m[1]) out.push(E.norm(m[1]));
    if (n.tag === 'style' || n.tag === 'script') return;
    const inner = n.kids.map(E.rawOf).join('');
    const tags = inner.match(/<[^>]+>/g) || [];
    if (n.kids.length && /[A-Za-z]/.test(inner.replace(/<[^>]+>/g, '')) && tags.every(t => INLINE.test(t)) && n.kids.some(k => typeof k === 'string' && /[A-Za-z]/.test(k))) { out.push(E.norm(inner)); return; }
    n.kids.forEach(visit);
  };
  visit(E.parse(s)); return out;
}

// ---- what is never on screen: ids, selectors, styles, drawing code, sounds
const DEAD_CALL = /^(\$|getElementById|querySelector|querySelectorAll|createElement|addEventListener|removeEventListener|setAttribute|getAttribute|getItem|setItem|removeItem|get|has|set|delete|getContext|matchMedia|closest|toggle|add|remove|contains|sfx|sound|warn|info|error|json|img|Event|dispatchEvent|tone|noiseHit|hiss|replace|split|test|includes|join|startsWith|addColorStop|require|jingle|scr|on|side|pick|overlay|close|bump|attempt|goScene|hs|setProperty|getPropertyValue|querySelectorAll|getData|setData|music|crowd|spot|advance|node_)$/;
const DEAD_PROP = /^(icon|kind|obj|tags|image|face|type|wave|perc|id|fill|src|cls|fx|img|pos|breaker|bar|dir|lead|row|k)$/;
const DEAD_LEFT = /^(className|id|cssText|src|fillStyle|strokeStyle|font|globalCompositeOperation|lineCap|lineJoin|textAlign|textBaseline|filter|transform|opacity|display|left|top|width|height|cursor|background|animation|transition|type|href|pointerEvents|role|position|transformOrigin|fontFamily|_)$/;
function looksReadable(s) {
  if (!/[A-Za-z]{2,}/.test(s)) return false;
  if (/^[a-z][\w-]*$/.test(s) || /^<\/(body|html)>$/.test(s)) return false;                                  // one lower-case word: an id or a key in the code
  if (/^assets\//.test(s)) return false;
  if (/[{};]\s*$/.test(s) && /[:{]/.test(s) && /\{/.test(s.replace(/\{\d+\}/g, ''))) return false;          // css
  if (/^[\w./#?=&:%,()*+\-\u0394{}]+\.(png|jpg|json|js|mp3|ogg|wav)$/i.test(s)) return false;       // files
  if (/^(rgba?|hsla?|#|url|calc|linear-gradient|radial-gradient|translate|rotate|scale)[(#\d]/i.test(s)) return false;
  if (/^[MLCQAHVZ\d\s.,{}\-a-z]+$/.test(s) && /^M?[\d{]/.test(s) && /\d/.test(s) && !/[a-z]{2,}/.test(s.replace(/\{\d+\}/g, ''))) return false;   // svg paths
  return true;
}
function scan(E, file) {
  const src = fs.readFileSync(path.join(DIR, file), 'utf8'), found = [];   // { s, line, where }
  const put = (s, node, where) => { for (const p of (/<[a-zA-Z][^>]*>/.test(s) ? pieces(E, s) : [E.norm(s)]).map(renum)) if (looksReadable(p)) found.push({ s: p, line: node.loc ? node.loc.start.line : 0, where, file }); };
  if (file.endsWith('.html')) { const body = src.slice(src.indexOf('<body>') + 6).replace(/<script[\s\S]*?<\/script>/g, ''); pieces(E, body).forEach(p => looksReadable(p) && found.push({ s: p, line: 0, where: 'html', file })); return found; }
  const ast = acorn.parse(src, { ecmaVersion: 'latest', sourceType: 'script', locations: true });
  const name = n => !n ? '' : n.type === 'Identifier' ? n.name : n.type === 'MemberExpression' ? name(n.property) : n.type === 'Literal' ? String(n.value) : '';
  const flat = n => {   // 'a' + x + `b${y}` as one string with {0} {1} in it
    if (n.type === 'Literal' && typeof n.value === 'string') return [n.value];
    if (n.type === 'TemplateLiteral') { const o = []; n.quasis.forEach((q, i) => { o.push(q.value.cooked); if (n.expressions[i]) o.push(n.expressions[i]); }); return o; }
    if (n.type === 'BinaryExpression' && n.operator === '+') return [...flat(n.left), ...flat(n.right)];
    return [n];
  };
  const textual = n => n.type === 'TemplateLiteral' || (n.type === 'Literal' && typeof n.value === 'string') || (n.type === 'BinaryExpression' && n.operator === '+' && flat(n).some(x => typeof x === 'string'));
  const visit = (n, dead) => {
    if (!n || typeof n.type !== 'string') return;
    if (textual(n)) {
      let k = 0, s = ''; const inner = [];
      for (const p of flat(n)) if (typeof p === 'string') s += p; else { s += '{' + (k++) + '}'; inner.push(p); }
      if (!dead) put(s, n, '');
      inner.forEach(p => visit(p, dead)); return;
    }
    if (n.type === 'CallExpression' || n.type === 'NewExpression') {
      const f = name(n.callee); visit(n.callee, dead);
      if (f === 'setAttribute' && /^(aria-label|title|placeholder|alt)$/.test(name(n.arguments[0]))) { visit(n.arguments[1], dead); return; }
      if (f === 'hs') { visit(n.arguments[1], dead); return; }
      n.arguments.forEach(a => visit(a, dead || (DEAD_CALL.test(f) && !/Function/.test(a.type)))); return;
    }
    if (n.type === 'Property') { if (n.computed) visit(n.key, dead); visit(n.value, dead || DEAD_PROP.test(name(n.key))); return; }
    if (n.type === 'AssignmentExpression') { const L = name(n.left); visit(n.left, dead);
      const styleEl = L === 'textContent' && /^(css|style)$/.test(name(n.left.object)); visit(n.right, dead || styleEl || DEAD_LEFT.test(L)); return; }
    if (n.type === 'BinaryExpression' && /^([!=]==?|in|<|>)$/.test(n.operator)) { visit(n.left, true); visit(n.right, true); return; }
    if (n.type === 'SwitchCase') { n.consequent.forEach(c => visit(c, dead)); return; }
    if (n.type === 'MemberExpression') { visit(n.object, dead); if (n.computed) visit(n.property, true); return; }
    if (n.type === 'VariableDeclarator' && /^(css|METAL|KEY|LOC|SPR|CASE_KEYS|ORDER|ICON|BG|LOOK\w*|MORSE|SYM)$/.test(name(n.id))) return;
    if (n.type === 'ImportExpression') return;
    for (const k in n) { if (k === 'loc' || k === 'type') continue; const v = n[k]; if (Array.isArray(v)) v.forEach(c => c && visit(c, dead)); else if (v && typeof v.type === 'string') visit(v, dead); }
  };
  visit(ast, false); return found;
}
// {3} ... {5} -> {0} ... {1}: each piece counts its own changing parts
const renum = s => { const ids = []; return s.replace(/\{(\d+)\}/g, (m, d) => { if (!ids.includes(d)) ids.push(d); return '{' + ids.indexOf(d) + '}'; }); };
const bare = s => s.replace(/\{(\d)[!*]\}/g, '{$1}');
module.exports = { renum, DIR, FILES, easy, scan, pieces, bare, looksReadable };
