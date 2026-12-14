"""Adds the easy-reading hooks to game.js: each place that puts words on screen passes them through ez() or ezh().

    python tools/hook_easy_game.py                     hooks prototype/game.js in place
    python tools/hook_easy_game.py in.js out.js        writes a hooked copy

Safe to run again on a changed or already hooked game.js. It stops with a message, and writes nothing,
if a line it needs is no longer there.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.join(HERE, '..', 'prototype', 'game.js')

# (what it is, how many times it occurs, old, new)
HOOKS = [
    ('the two helpers', 1, "const LOOKS = [",
     "const ez = s => window.Easy ? Easy.t(s) : s, ezh = s => window.Easy ? Easy.h(s) : s;   // easy reading (simple.js)\nconst LOOKS = ["),
    ('loading error', 1, "textContent = 'Could not load ' + e.message", "textContent = ez('Could not load ' + e.message)"),
    ('objectives list', 1, "  const npcSpot = { id: 'npc',",
     "  if (window.Easy && Easy.on) document.querySelectorAll('#obj p, #obj li').forEach(e => { e.innerHTML = ezh(e.innerHTML); });\n  const npcSpot = { id: 'npc',"),
    ('objective: the motorman', 1, "$('o-npc').innerHTML = 'Talk to the motorman who saw it <small>(Otto Kessler, by the curb: look for the speech bubble)</small>';",
     "$('o-npc').innerHTML = ezh('Talk to the motorman who saw it <small>(Otto Kessler, by the curb: look for the speech bubble)</small>');"),
    ('pinned board, start', 1, "    o.innerHTML = `<div style=\"background:#efe2c2;", "    o.innerHTML = ezh(`<div style=\"background:#efe2c2;"),
    ('pinned board, end', 1, "Back to the room</button></div></div>`;", "Back to the room</button></div></div>`);"),
    ('plain card', 1, "$('cardKicker').textContent = h.kicker; $('cardTitle').textContent = h.title; $('cardBody').innerHTML = h.body;",
     "$('cardKicker').textContent = ez(h.kicker); $('cardTitle').textContent = ez(h.title); $('cardBody').innerHTML = ezh(h.body);"),
    ('bystander bubble', 1, "$('bubbleText').textContent = NPC_LINE;", "$('bubbleText').textContent = ez(NPC_LINE);"),
    ('speaker name plate', 1, "$('dlgName').textContent = DLG.name; $('dlgRole').textContent = DLG.role + patience();",
     "$('dlgName').textContent = ez(DLG.name); $('dlgRole').textContent = ez(DLG.role) + ez(patience());"),
    ('role after evidence', 1, "$('dlgRole').textContent = DLG.role + (out ? '   \\u2022 thrown out' : patience());",
     "$('dlgRole').textContent = ez(DLG.role) + ez(out ? '   \\u2022 thrown out' : patience());"),
    ('speech, whole', 1, "typing = null; el.textContent = n.text;", "typing = null; el.textContent = ez(n.text);"),
    ('speech, typed on', 1, "el.textContent = n.text.slice(0, i); if (i % 6 === 0) sound('tick'); if (i >= n.text.length) typeDone();",
     "el.textContent = ez(n.text).slice(0, i); if (i % 6 === 0) sound('tick'); if (i >= ez(n.text).length) typeDone();"),
    ('click to leave', 1, "textContent = 'click to leave';", "textContent = ez('click to leave');"),
    ('answers', 2, "b.lastChild.textContent = label;", "b.lastChild.textContent = ez(label);"),
    ('show evidence', 1, "<span>Show ${SPEAKER === 'operator' ? 'her' : 'him'} something from your bag\\u2026</span>",
     "<span>${ez(`Show ${SPEAKER === 'operator' ? 'her' : 'him'} something from your bag\\u2026`)}</span>"),
    ('toasts', 1, "function toast(t) { const el = $('toast'); el.textContent = t;", "function toast(t) { const el = $('toast'); el.textContent = ez(t);"),
    ('pointer title', 1, "fgc.title = hover ? hover.label : '';", "fgc.title = hover ? ez(hover.label) : '';"),
    ('townsfolk lines', 1, "a.say = { text: L[h.n % L.length],", "a.say = { text: ez(L[h.n % L.length]),"),
    ('label: person under the pointer', 1, "t = hover.label,", "t = ez(hover.label),"),
    ('label: Tab names, people', 1, "const t = h.label;", "const t = ez(h.label);"),
    ('label: Tab names, clues', 1, "(done && !person && !exit ? '\\u2713 ' : '') + h.label;", "(done && !person && !exit ? '\\u2713 ' : '') + ez(h.label);"),
    ('label: the witness', 1, "const t = npcSpot.label;", "const t = ez(npcSpot.label);"),
]


def hook(src):
    for what, want, old, new in HOOKS:
        done = src.count(new)
        left = src.replace(new, '\0').count(old)
        assert done + left == want, f'"{what}": expected {want} place(s), found {left} to change and {done} already changed. Look for: {old[:90]}'
        if not left:
            print(f'  already there  {what}')
            continue
        src = '\0'.join(part.replace(old, new) for part in src.split(new)).replace('\0', new)
        print(f'  hooked x{left}      {what}')
    return src


if __name__ == '__main__':
    a = sys.argv[1] if len(sys.argv) > 1 else GAME
    b = sys.argv[2] if len(sys.argv) > 2 else a
    with open(a, encoding='utf-8', newline='') as f:
        src = f.read()
    crlf = '\r\n' in src
    out = hook(src.replace('\r\n', '\n') if crlf else src)
    if crlf:
        out = out.replace('\n', '\r\n')
    if b == a and out == src:
        print('game.js already has every hook; nothing written.')
    else:
        with open(b, 'w', encoding='utf-8', newline='') as f:
            f.write(out)
        print('wrote', os.path.abspath(b))
