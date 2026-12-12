#!/usr/bin/env python3
"""Builds index.html, the Context Graph explainer: a static page with inline SVG diagrams
and screenshots of mock.html (rendered by shoot.cjs). Run: python3 build.py"""
import html
import pathlib

HERE = pathlib.Path(__file__).parent


def e(s):
    return html.escape(str(s), quote=True)


# ---------------------------------------------------------------- SVG helpers
class Fig:
    def __init__(s, fid, w, h, label, mw=None):
        s.id, s.w, s.h, s.label = fid, w, h, label
        s.mw = mw or max(560, int(w * 0.8))
        s.o = []

    def add(s, *parts):
        s.o.extend(parts)
        return s

    def line(s, pts, c='ln', end='a', start=None):
        return s.path('M' + ' L'.join(f'{x:g} {y:g}' for x, y in pts), c, end, start)

    def path(s, d, c='ln', end='a', start=None):
        me = f' marker-end="url(#{s.id}-{end})"' if end else ''
        ms = f' marker-start="url(#{s.id}-{start})"' if start else ''
        return f'<path d="{d}" class="{c}"{me}{ms}/>'

    def svg(s):
        def mk(k, cls):
            return (f'<marker id="{s.id}-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                    f'orient="auto-start-reverse"><path d="M0 1L10 5L0 9z" class="{cls}"/></marker>')
        return (f'<svg viewBox="0 0 {s.w} {s.h}" role="img" aria-label="{e(s.label)}" class="dg" style="--mw:{s.mw}px">'
                f'<defs>{mk("a", "mf")}{mk("k", "mk")}</defs>{"".join(s.o)}</svg>')


def R(x, y, w, h, c='b', rx=8):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx}" class="{c}"/>'


def T(x, y, t, c='', a='middle'):
    lines = str(t).split('\n')
    cls = f' class="{c}"' if c else ''
    if len(lines) == 1:
        return f'<text x="{x:g}" y="{y:g}" text-anchor="{a}"{cls}>{e(t)}</text>'
    sp = ''.join(f'<tspan x="{x:g}" dy="{0 if i == 0 else 1.32}em">{e(l)}</tspan>' for i, l in enumerate(lines))
    return f'<text x="{x:g}" y="{y:g}" text-anchor="{a}"{cls}>{sp}</text>'


def BOX(x, y, w, h, title, sub=None, c='b', tc='h', sc='s', a='middle'):
    tx = x + w / 2 if a == 'middle' else x + 12
    out = R(x, y, w, h, c)
    if sub is None:
        return out + T(tx, y + h / 2 + 4.5, title, tc, a)
    n = len(sub.split('\n'))
    block = 15 + n * 15.2
    ty = y + (h - block) / 2 + 11
    return out + T(tx, ty, title, tc, a) + T(tx, ty + 18, sub, sc, a)


def LAB(x, y, t, c='s'):
    w = len(t) * 6.2 + 14
    return f'<rect x="{x - w / 2:g}" y="{y - 11.5:g}" width="{w:g}" height="17" rx="8.5" class="lb"/>' + T(x, y + 1, t, c)


def DOT(x, y, c='dt', r=6):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r}" class="{c}"/>'


def RING(x, y, r=5.5):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r}" class="ring"/>'


def DIA(x, y, c='da', s=11):
    return (f'<rect x="{x - s / 2:g}" y="{y - s / 2:g}" width="{s}" height="{s}" rx="1.5" '
            f'transform="rotate(45 {x:g} {y:g})" class="{c}"/>')


def CH(x, y, t, txt=None, c=''):
    out = (f'<rect x="{x:g}" y="{y:g}" width="18" height="18" rx="4.5" class="t{t}"/>'
           f'<text x="{x + 9:g}" y="{y + 13:g}" text-anchor="middle" class="tl">{t}</text>')
    if txt:
        out += T(x + 26, y + 13.5, txt, c, 'start')
    return out


def SEG(x, y, w, h, label, c='b', tc='s'):
    return R(x, y, w, h, c, 6) + T(x + w / 2, y + h / 2 + 4.2, label, tc)


def X(x, y, s=9):
    return f'<path d="M{x - s:g} {y - s:g} L{x + s:g} {y + s:g} M{x + s:g} {y - s:g} L{x - s:g} {y + s:g}" class="x"/>'


def FLAG(x, y, h):
    return (f'<path d="M{x:g} {y:g} V{y + h:g}" class="lk"/>'
            f'<path d="M{x:g} {y:g} L{x + 11:g} {y + 5:g} L{x:g} {y + 10:g} z" class="mk"/>')


def figure(fig, caption):
    return f'<figure class="fig"><div class="scroll">{fig.svg()}</div><figcaption>{caption}</figcaption></figure>'


# ---------------------------------------------------------------- diagrams
def d_concepts():
    f = Fig('cm', 960, 372, 'Concept map: a chat is an append-only log of message and attach events. Components have '
            'immutable versions, each proven by evidence spans that point into message text. Attach events and Library '
            'notes reference specific versions.')
    f.add(BOX(30, 40, 190, 64, 'Chat', 'append-only event log'),
          BOX(320, 40, 210, 64, 'Message event', 'content blocks, verbatim'),
          BOX(640, 40, 210, 64, 'Evidence span', 'event · start · end'),
          BOX(30, 200, 190, 64, 'Attach event', 'pins one version'),
          BOX(320, 200, 210, 64, 'Component version', 'title + body · immutable', c='bk'),
          BOX(640, 200, 210, 64, 'Component', 'type · topic · state'),
          BOX(320, 304, 210, 56, 'Library note', 'cites versions'))
    f.add(f.line([(220, 72), (316, 72)]), LAB(268, 67, 'has many'),
          f.line([(125, 104), (125, 196)]), LAB(125, 154, 'has many'),
          f.line([(220, 232), (316, 232)]), LAB(268, 227, 'pins'),
          f.line([(640, 232), (534, 232)]), LAB(587, 227, 'versions'),
          f.line([(500, 200), (660, 108)]), LAB(580, 157, 'proven by'),
          f.line([(640, 72), (534, 72)]), LAB(587, 67, 'points into'),
          f.line([(425, 304), (425, 268)]), LAB(425, 289, 'cites'))
    f.add(T(745, 292, 'Group: components in one chat\nthat share a topic (not stored)', 's'))
    return figure(f, 'A chat is an append-only list of events. Components are versioned, and every version is proven '
                     'by evidence spans that point into message text. Attachments and notes always reference one '
                     'specific version, so later edits never change what an earlier chat saw.')


def d_rule():
    f = Fig('ru', 960, 372, 'Append-only rule: each turn repeats the previous request exactly and adds new blocks at '
            'the end. Editing sent context in place is refused; a rebase starts a new chat instead.')
    segs = [('system', 64), ('preamble', 110), ('you 1', 56), ('reply 1', 92), ('you 2', 56), ('reply 2', 92),
            ('context + you 3', 132), ('reply 3', 92), ('you 4', 56)]
    x0, H = 110, 32
    for i, n in enumerate([3, 5, 7, 9]):
        y, prev = 24 + i * 48, [0, 3, 5, 7][i]
        f.add(T(20, y + 21, f'turn {i + 1}', 'h', 'start'))
        x = x0
        for j in range(n):
            lab, w = segs[j]
            new = j >= prev
            f.add(SEG(x, y, w - 4, H, lab, 'nw' if new else 'pc', 'nwt' if new else 's'))
            x += w
    f.add(R(110, 222, 16, 16, 'pc', 4), T(134, 234, 'same bytes as the turn before', 's', 'start'),
          R(350, 222, 16, 16, 'nw', 4), T(374, 234, 'new this turn', 's', 'start'))
    y = 262
    f.add(T(20, y + 21, 'edit in place', 'h', 'start'))
    x = x0
    for lab, w in segs:
        if lab.startswith('context'):
            f.add(R(x, y, w - 4, H, 'bd', 6), T(x + (w - 4) / 2, y + 20.5, 'removed', 's'))
        else:
            f.add(SEG(x, y, w - 4, H, lab, 'pc', 's'))
        x += w
    f.add(X(x + 14, y + 16, 9), T(110, y + 52, 'refused (409): it changes bytes the model already read', 'sk', 'start'))
    y = 330
    f.add(T(20, y + 21, 'rebase', 'h', 'start'),
          SEG(110, y, 60, H, 'system', 'pc', 's'),
          SEG(174, y, 166, H, 'trimmed preamble', 'nw', 'nwt'),
          SEG(344, y, 52, H, 'you 1', 'nw', 'nwt'),
          T(414, y + 21, 'a new chat starts from the trimmed context; the original stays as it is', 's', 'start'))
    return figure(f, 'A property test runs random sequences of send, attach, branch, merge and rebase, and checks after '
                     'every step that each chat’s request at turn n is a prefix of its request at turn n+1.')


def d_anatomy():
    f = Fig('an', 960, 344, 'Anatomy of one request: a fixed system prompt; the first user message holds the preamble '
            'block with breakpoint 1; assistant turns are replayed unchanged; later attachments form one block before '
            'the next message; breakpoint 2 is automatic and sits on the newest block.')
    rows, H = [24, 76, 128, 180, 232, 284], 38
    for y, r in zip(rows, ['system', 'user', 'assistant', 'user', 'assistant', 'user']):
        f.add(R(20, y + 7, 84, 24, 'b', 12), T(62, y + 23, r, 'mono'))
    y = rows[0]
    f.add(SEG(116, y, 400, H, 'fixed system prompt', 'b', 's'))
    y = rows[1]
    f.add(SEG(116, y, 226, H, 'preamble · 9 components', 'bk', 'k'), SEG(348, y, 168, H, 'your first message', 'b', 's'),
          FLAG(345, y - 8, H + 14))
    y = rows[2]
    f.add(SEG(116, y, 110, H, 'thinking', 'bf', 's'), SEG(232, y, 284, H, 'reply', 'b', 's'))
    y = rows[3]
    f.add(SEG(116, y, 196, H, '4 attachments · one block', 'b2', 'k'), SEG(318, y, 198, H, 'your next message', 'b', 's'))
    y = rows[4]
    f.add(SEG(116, y, 110, H, 'thinking', 'bf', 's'), SEG(232, y, 284, H, 'reply', 'b', 's'))
    y = rows[5]
    f.add(SEG(116, y, 400, H, 'your latest message', 'b', 's'), FLAG(519, y - 8, H + 14))
    notes = {0: 'Fixed for every chat. Component text never\ngoes here: it may come from pasted content.',
             1: 'Breakpoint 1 ends the preamble. Chats with\nthe same seed send the same bytes here.',
             2: 'Assistant turns, thinking included, are\nreplayed exactly as they came back.',
             3: 'Later attachments join into one block, so a\nbig drop adds one position, not twenty.',
             5: 'Breakpoint 2 is automatic and moves to\nthe newest block every turn.'}
    for i, t in notes.items():
        y = rows[i]
        f.add(f.line([(538 if i == 5 else 526, y + 19), (562, y + 19)], 'lf ld', None), T(572, y + 14, t, 's', 'start'))
    return figure(f, 'Breakpoints mark where cache entries are written. Both use the chat’s TTL: 1 hour by default, '
                     'on the assumption that replies come 5 to 60 minutes apart. A 1-hour write costs 2× base input '
                     'and breaks even by the third request; quicker back-and-forth is cheaper on 5 minutes.')


def d_cache():
    f = Fig('ca', 960, 262, 'Prefix sharing: chat A, a full branch of A, and chat B seeded with the same components '
            'all share the system and preamble prefix; the branch also shares A’s first turn.')
    H = 32

    def seg(x, y, w, lab, c='b'):
        return SEG(x, y, w - 4, H, lab, c, 's')
    f.add(seg(40, 112, 64, 'system', 'pc'), seg(104, 112, 118, 'preamble P', 'pc'), DOT(222, 128, 'dtk', 4.5))
    f.add(f.path('M222 128 C242 128,238 74,256 74', 'ln', None), seg(260, 58, 56, 'you', 'pc'),
          seg(316, 58, 92, 'reply', 'pc'), DOT(314, 74, 'dtk', 4.5))
    f.add(f.path('M404 74 C424 74,420 40,442 40', 'ln', None), seg(446, 24, 56, 'you'), seg(502, 24, 92, 'reply'),
          f.path('M404 74 C424 74,420 108,442 108', 'ln', None), seg(446, 92, 56, 'you'), seg(502, 92, 92, 'reply'))
    f.add(f.path('M222 128 C242 128,238 216,256 216', 'ln', None), seg(260, 200, 56, 'you'), seg(316, 200, 92, 'reply'))
    f.add(T(616, 45, 'Chat A', 'h', 'start'), T(616, 113, 'Full branch of A after its first reply', 'h', 'start'),
          T(432, 221, 'Chat B, seeded with the same components in the same order', 'h', 'start'))
    f.add(R(616, 148, 16, 16, 'pc', 4), T(642, 160, 'shared bytes: one prefix, stored once in the cache', 's', 'start'),
          DOT(624, 186, 'dtk', 4.5), T(642, 190, 'cache entry written by an earlier request', 's', 'start'))
    return figure(f, 'Caches match byte-identical prefixes, per model and per workspace, and only at positions where '
                     'an earlier request wrote an entry. A full branch reads its parent’s entries up to the branch '
                     'point. Chats seeded with the same components in the same order share the preamble entry.')


def d_ops():
    f = Fig('op', 960, 552, 'Six ways context moves: a full branch inherits by reference; a clean branch seeds a '
            'preamble from extracted components; a merge into a chat appends pending attachments; a merge into a new '
            'chat seeds a deduplicated union; a rebase starts a new chat without the removed context; splicing '
            'transcripts is not offered.', mw=820)
    f.add(DOT(24, 20, 'dt', 5), T(36, 24.5, 'message', 's', 'start'),
          DIA(120, 20, 'da', 9), T(132, 24.5, 'attach event', 's', 'start'),
          CH(226, 11, 'D'), T(250, 24.5, 'component', 's', 'start'),
          R(334, 12, 26, 16, 'bd', 5), T(368, 24.5, 'inherited by reference', 's', 'start'))
    P = [(10, 44), (330, 44), (650, 44), (10, 302), (330, 302), (650, 302)]
    for ox, oy in P:
        f.add(R(ox, oy, 300, 240, 'pf', 12))

    def xs(ox, i):
        return ox + 70 + i * 27

    # 1 full branch
    ox, oy = P[0]
    y1, y2 = oy + 70, oy + 146
    f.add(T(ox + 14, oy + 26, 'Full branch at e', 'h', 'start'), T(ox + 14, y1 + 4, 'parent', 's', 'start'),
          T(ox + 14, y2 + 4, 'branch', 's', 'start'))
    for i in range(7):
        f.add(DOT(xs(ox, i), y1, 'dtk' if i == 3 else 'dt'))
    f.add(T(xs(ox, 3), y1 - 13, 'e', 'sk'), R(xs(ox, 0) - 12, y2 - 13, xs(ox, 3) - xs(ox, 0) + 24, 26, 'bd', 8))
    for i in range(4):
        f.add(DOT(xs(ox, i), y2, 'dtf'))
    for i in (4, 5):
        f.add(DOT(xs(ox, i), y2, 'dtk'))
    f.add(f.line([(xs(ox, 3), y1 + 9), (xs(ox, 3), y2 - 16)], 'lf ld'))
    f.add(T(ox + 14, oy + 196, "Inherits events up to e by reference\nand shares the parent's cached prefix.", 's', 'start'))
    # 2 clean branch
    ox, oy = P[1]
    y1, y3, cy = oy + 70, oy + 160, oy + 104
    f.add(T(ox + 14, oy + 26, 'Clean branch at e', 'h', 'start'), T(ox + 14, y1 + 4, 'parent', 's', 'start'),
          T(ox + 14, y3 + 4, 'branch', 's', 'start'))
    for i in range(7):
        f.add(DOT(xs(ox, i), y1, 'dtk' if i == 3 else 'dt'))
    f.add(T(xs(ox, 3), y1 - 13, 'e', 'sk'), f.line([(xs(ox, 0), y1 + 13), (xs(ox, 3), y1 + 13)], 'lf', None))
    f.add(CH(xs(ox, 0) - 9, cy, 'D'), CH(xs(ox, 0) + 15, cy, 'C'), CH(xs(ox, 0) + 39, cy, 'Q'),
          T(xs(ox, 0) + 66, cy + 13.5, 'extracted from ≤ e', 's', 'start'))
    f.add(f.line([(xs(ox, 1) + 10, y1 + 14), (xs(ox, 1) + 10, cy - 4)]))
    f.add(R(xs(ox, 0) - 12, y3 - 12, 84, 24, 'bk', 7), T(xs(ox, 0) + 30, y3 + 4.5, 'preamble', 'sk'))
    for i in (4, 5):
        f.add(DOT(xs(ox, i), y3, 'dtk'))
    f.add(f.line([(xs(ox, 1) + 10, cy + 22), (xs(ox, 1) + 10, y3 - 15)]))
    f.add(T(ox + 14, oy + 206, 'Seeds a preamble from components:\nfar fewer tokens, a new prefix.', 's', 'start'))
    # 3 merge into a chat
    ox, oy = P[2]
    ys, yt = oy + 66, oy + 150
    f.add(T(ox + 14, oy + 26, 'Merge into a chat', 'h', 'start'), T(ox + 14, ys + 4, 'source', 's', 'start'),
          T(ox + 14, yt + 4, 'target', 's', 'start'))
    f.add(CH(xs(ox, 0) - 9, ys - 9, 'D'), CH(xs(ox, 0) + 15, ys - 9, 'C'), CH(xs(ox, 0) + 39, ys - 9, 'Q'),
          T(xs(ox, 0) + 66, ys + 4.5, 'picked', 's', 'start'))
    for i in range(5):
        f.add(DOT(xs(ox, i), yt, 'dt'))
    for i in (5, 6):
        f.add(DIA(xs(ox, i), yt, 'da'))
    f.add(f.path(f'M{xs(ox, 0) + 48} {ys + 12} C{xs(ox, 0) + 48} {ys + 60},{xs(ox, 5) + 13} {yt - 50},'
                 f'{xs(ox, 5) + 13} {yt - 14}'))
    f.add(T(ox + 14, oy + 196, "Pending attachments land at the tail;\nthe target's prefix is unchanged.", 's', 'start'))
    # 4 merge into a new chat
    ox, oy = P[3]
    yc, yu, yn = oy + 62, oy + 118, oy + 176
    f.add(T(ox + 14, oy + 26, 'Merge into a new chat', 'h', 'start'), T(ox + 14, yc + 4, 'C1, C2', 's', 'start'),
          T(ox + 14, yn + 4, 'new', 's', 'start'))
    f.add(CH(ox + 70, yc - 9, 'D'), CH(ox + 94, yc - 9, 'F'), CH(ox + 160, yc - 9, 'D'), CH(ox + 184, yc - 9, 'C'))
    f.add(R(ox + 60, yu - 17, 176, 34, 'b', 9), CH(ox + 72, yu - 9, 'D'), CH(ox + 96, yu - 9, 'F'),
          CH(ox + 120, yu - 9, 'C'), CH(ox + 144, yu - 9, 'S'), T(ox + 172, yu + 4.5, 'union', 's', 'start'))
    f.add(f.line([(ox + 91, yc + 12), (ox + 91, yu - 20)]), f.line([(ox + 181, yc + 12), (ox + 152, yu - 20)]))
    f.add(R(ox + 58, yn - 12, 84, 24, 'bk', 7), T(ox + 100, yn + 4.5, 'preamble', 'sk'))
    for i in (4, 5):
        f.add(DOT(xs(ox, i), yn, 'dtk'))
    f.add(f.line([(ox + 100, yu + 19), (ox + 100, yn - 15)]))
    f.add(T(ox + 14, oy + 212, 'Duplicates removed; S is the optional brief.\nSource chats stay where they are.', 's', 'start'))
    # 5 rebase
    ox, oy = P[4]
    yt, yr = oy + 66, oy + 156
    f.add(T(ox + 14, oy + 26, 'Rebase', 'h', 'start'), T(ox + 14, yt + 4, 'T', 's', 'start'),
          T(ox + 14, yr + 4, 'T′', 's', 'start'))
    for i in range(7):
        f.add(DIA(xs(ox, i), yt, 'da') + X(xs(ox, i), yt, 8) if i == 2 else DOT(xs(ox, i), yt, 'dt'))
    f.add(T(xs(ox, 0) - 12, yt + 30, 'T keeps its place and gets a badge', 's', 'start'))
    f.add(R(xs(ox, 0) - 12, yr - 12, 124, 24, 'bk', 7), T(xs(ox, 0) + 50, yr + 4.5, 'context − removed', 'sk'))
    for i in (5, 6):
        f.add(DOT(xs(ox, i), yr, 'dtk'))
    f.add(f.line([(xs(ox, 3), yt + 40), (xs(ox, 3), yr - 16)]))
    f.add(T(ox + 14, oy + 206, 'Sent context is never cut out of T;\nthe new chat starts without it.', 's', 'start'))
    # 6 not offered
    ox, oy = P[5]
    ya, yb, ym = oy + 60, oy + 94, oy + 160
    f.add(T(ox + 14, oy + 26, 'Not offered: splicing', 'h', 'start'), T(ox + 14, ya + 4, 'A', 's', 'start'),
          T(ox + 14, yb + 4, 'B', 's', 'start'), T(ox + 14, ym + 4, 'A+B', 's', 'start'))
    for i in range(5):
        f.add(DOT(xs(ox, i), ya, 'dt'), RING(xs(ox, i), yb))
    for i in range(7):
        f.add(DOT(xs(ox, i), ym, 'dt') if i % 2 == 0 else RING(xs(ox, i), ym))
    f.add(f.line([(xs(ox, 2), yb + 10), (xs(ox, 2), ym - 14)], 'lf'), X(xs(ox, 3), ym, 16))
    f.add(T(ox + 14, oy + 206, 'Interleaved transcripts read as nonsense\nand rewrite what was already sent.', 's', 'start'))
    return figure(f, 'Only a full branch shares its parent’s cache. Editing a sent user message is a full branch '
                     'at the event just before it.')


def d_extract():
    f = Fig('ex', 960, 300, 'Extraction pipeline: triggers lead to a deterministic pre-pass, an LLM pass with '
            'structured output, validation of quotes into character spans, and one transaction that applies the ops '
            'and advances the watermark. Components without a valid quote are stored unverified.')
    f.add(BOX(20, 30, 160, 40, 'Turn done, 30 s idle', tc='s'), BOX(20, 80, 160, 40, 'Re-extract', tc='s'),
          BOX(20, 130, 160, 40, 'Import via Batches', tc='s'))
    f.add(f.line([(180, 100), (206, 100)]), BOX(210, 60, 160, 80, 'Pre-pass', 'code, tables, URLs\n→ artifact candidates'))
    f.add(f.line([(370, 100), (396, 100)]), BOX(400, 60, 170, 80, 'LLM pass', 'structured output\nExtractionResult', c='bk'))
    f.add(f.line([(570, 100), (596, 100)]), BOX(600, 60, 150, 80, 'Validate', 'quotes → exact\ncharacter spans'))
    f.add(f.line([(750, 100), (776, 100)]), BOX(780, 60, 160, 80, 'Apply', 'one transaction:\nops + watermark'))
    f.add(R(300, 176, 290, 112, 'bd', 10), T(316, 198, 'Input to the LLM pass', 'h', 'start'),
          T(316, 220, 'active components of this chat\nattached: known, not re-extracted\nexisting topic labels\n'
                      'new events since the watermark (+2)\nartifact candidates, by id', 's', 'start'))
    f.add(f.line([(485, 176), (485, 144)]))
    f.add(f.line([(675, 140), (675, 196)]), BOX(605, 200, 140, 54, 'No valid quote', 'verified = 0, hidden'))
    for i, t in enumerate(['create', 'update → new version', 'supersede', 'resolve', 'reject']):
        f.add(R(800, 160 + i * 26, 130, 20, 'b', 10), T(865, 174 + i * 26, t, 's'))
    f.add(f.line([(865, 140), (865, 156)], 'ln', None))
    return figure(f, 'The pre-pass finds code blocks, tables and links deterministically, so the model only titles '
                     'and classifies them and never retypes code. The LLM pass uses structured outputs, because '
                     'Opus 5.5 rejects forced <code>tool_choice</code>. Bulk imports go through Message Batches at '
                     'half price.')


T13 = ("NTP on a busy LAN often drifts by milliseconds, which matches the 4–8 ms you measured. PTP (IEEE 1588) with "
       "hardware timestamping typically holds well under 1 ms, as long as the NIC timestamps packets in hardware.")
Q13 = "PTP (IEEE 1588) with hardware timestamping typically holds well under 1 ms"


def d_validate():
    s = T13.find(Q13)
    assert s >= 0
    end = s + len(Q13)
    f = Fig('va', 960, 302, f'Validation: the first quote is found in message 13 at characters {s} to {end} and becomes '
            'an evidence row; the second quote is not in the message and is dropped.')
    f.add(R(20, 30, 290, 222, 'b', 12), T(36, 54, 'Model output · 2 quotes', 'h', 'start'),
          T(36, 84, '“PTP (IEEE 1588) with hardware\ntimestamping typically holds well\nunder 1 ms”', '', 'start'),
          T(36, 140, 'event e13', 's mono', 'start'),
          T(36, 178, '“PTP guarantees sub-microsecond\nsync”', '', 'start'), T(36, 218, 'event e13', 's mono', 'start'))
    lines = [("NTP on a busy LAN often drifts by", None), ("milliseconds, which matches the 4–8 ms", None),
             ("you measured. ", "PTP (IEEE 1588) with"), ("", "hardware timestamping typically holds"),
             ("", "well under 1 ms"), ("as long as the NIC timestamps packets in", None), ("hardware.", None)]
    f.add(R(350, 30, 300, 222, 'b', 12), T(366, 54, 'msg 13 · event e13', 'h', 'start'))
    for i, (pre, hit) in enumerate(lines):
        y = 82 + i * 20
        if i == 4:
            f.add(f'<text x="366" y="{y}" text-anchor="start"><tspan class="hit">well under 1 ms</tspan><tspan>, as long</tspan></text>')
            continue
        if i == 5:
            pre = 'as the NIC timestamps packets in'
        sp = (f'<tspan>{e(pre)}</tspan>' if pre else '') + (f'<tspan class="hit">{e(hit)}</tspan>' if hit else '')
        f.add(f'<text x="366" y="{y}" text-anchor="start">{sp}</text>')
    f.add(T(366, 236, 'whitespace is normalized before matching', 's', 'start'))
    f.add(R(690, 40, 250, 104, 'bk', 12), T(706, 64, 'Evidence row', 'h', 'start'))
    for i, (k, v) in enumerate([('event_id', 'e13'), ('start_char', str(s)), ('end_char', str(end))]):
        f.add(T(706, 88 + i * 18, k, 's mono', 'start'), T(820, 88 + i * 18, v, 'k mono', 'start'))
    f.add(R(690, 164, 250, 72, 'b', 12), T(706, 188, 'No match: dropped', 'h', 'start'),
          T(706, 208, 'a version left with no valid quote\nis stored with verified = 0', 's', 'start'))
    f.add(f.line([(310, 104), (346, 120)], 'lk', 'k'), f.line([(650, 120), (686, 96)], 'lk', 'k'))
    f.add(f.line([(310, 186), (330, 186), (330, 280), (670, 280), (670, 202), (686, 202)], 'ln ld'), LAB(500, 283, 'not found'))
    return figure(f, 'The offsets become the evidence row that the inspector shows and the transcript highlights. '
                     'Artifacts skip this step: their spans come from the pre-pass, so code is verbatim by construction.')


def d_complife():
    f = Fig('cl', 960, 262, 'Component lifecycle: created active; an update adds a version and stays active; '
            'supersede, resolve and reject end it. Verified is a separate flag.')
    f.add(DOT(40, 131, 'dt', 7), f.line([(48, 131), (116, 131)]), LAB(82, 134, 'create'))
    f.add(BOX(120, 104, 150, 54, 'active', 'versions can be added', c='bk'))
    f.add(f.path('M165 104 C150 50,240 50,225 100'), LAB(195, 52, 'update: v1 → v2'))
    f.add(BOX(520, 24, 180, 48, 'superseded', 'replaced by a newer one'), BOX(520, 107, 180, 48, 'resolved', 'questions and tasks'),
          BOX(520, 190, 180, 48, 'rejected', 'wrong or irrelevant'))
    f.add(f.path('M270 120 C380 120,400 48,516 48'), LAB(392, 80, 'supersede'),
          f.line([(270, 131), (516, 131)]), LAB(400, 134, 'resolve'),
          f.path('M270 142 C380 142,400 214,516 214'), LAB(392, 190, 'reject'))
    f.add(R(750, 58, 190, 150, 'bd', 12), T(766, 82, 'A separate flag', 'h', 'start'),
          R(766, 96, 158, 26, 'bk', 13), T(845, 113.5, 'verified', 'sk'),
          R(766, 132, 158, 26, 'b', 13), T(845, 149.5, 'unverified', 's'),
          T(766, 182, 'hidden by default and\nnever preselected', 's', 'start'))
    return figure(f, 'An update creates a new version and keeps the component active. Chats that attached an older '
                     'version keep it until you attach the new one.')


def d_supersede():
    f = Fig('ss', 960, 280, 'Cross-chat changes. Left: chat B revises a decision it received from chat A, so '
            'extraction creates a new component in B that supersedes it and A shows a badge. Right: chat A updates '
            'its own component; B keeps v1, sees an update badge, and applying it appends a new attach event.')
    f.add(T(20, 26, 'Revised in another chat', 'h', 'start'), T(510, 26, 'Updated where it came from', 'h', 'start'),
          f'<path d="M480 14 V266" class="lf"/>')
    # left
    f.add(T(20, 64, 'A · Lidar driver bring-up', 's', 'start'), f'<path d="M20 90 H460" class="lf"/>')
    for x in (40, 70, 100):
        f.add(DOT(x, 90))
    f.add(R(36, 104, 160, 26, 'b', 13), CH(44, 108, 'D'), T(70, 121.5, '10 Hz · v1', 's', 'start'),
          R(214, 104, 126, 26, 'b2', 13), T(277, 121.5, 'superseded in B', 'sk'))
    f.add(T(20, 184, 'B · Fusion EKF tuning', 's', 'start'), f'<path d="M20 210 H460" class="lf"/>', DIA(150, 210))
    for x in (200, 240):
        f.add(DOT(x, 210))
    f.add(DOT(290, 210, 'dtk'), T(290, 196, 'msg 22', 's'))
    f.add(f.path('M116 130 C116 165,150 165,150 196', 'lk', 'k'), LAB(176, 160, 'attach v1'))
    f.add(R(250, 226, 190, 26, 'bk', 13), CH(258, 230, 'D'), T(284, 243.5, '20 Hz · supersedes v1', 'sk', 'start'))
    f.add(f.path('M350 226 C350 180,300 170,290 134', 'lk ld', 'k'))
    # right
    f.add(T(510, 64, 'A · IMU noise model', 's', 'start'), f'<path d="M510 90 H950" class="lf"/>')
    for x in (530, 560, 590, 650, 680):
        f.add(DOT(x, 90))
    f.add(R(520, 104, 150, 26, 'b', 13), CH(528, 108, 'F'), T(554, 121.5, '100 Hz · v1', 's', 'start'),
          R(706, 104, 150, 26, 'bk', 13), CH(714, 108, 'F'), T(740, 121.5, '200 Hz · v2', 'sk', 'start'),
          f.line([(670, 117), (702, 117)]))
    f.add(T(510, 184, 'B · Fusion EKF tuning', 's', 'start'), f'<path d="M510 210 H950" class="lf"/>', DIA(600, 210))
    for x in (640, 680, 720):
        f.add(DOT(x, 210))
    f.add(DIA(910, 210), T(910, 196, 'v2', 'sk'))
    f.add(f.path('M595 130 C595 165,600 170,600 196', 'lk', 'k'), LAB(632, 160, 'attach v1'))
    f.add(f.path('M781 130 C781 175,790 195,790 222', 'ln ld'))
    f.add(R(720, 226, 140, 26, 'b2', 13), T(790, 243.5, 'update available', 'sk'),
          f.path('M860 239 C900 239,910 236,910 222', 'ln'), LAB(860, 270, 'applying appends a new attach'))
    return figure(f, 'History stays append-only across chats too: nothing in B is rewritten when A changes, and A is '
                     'never edited when B disagrees with it.')


def TABLE(x, y, w, name, cols):
    h = 30 + len(cols) * 19 + 6
    out = R(x, y, w, h, 'b', 8) + f'<path d="M{x} {y + 30} H{x + w}" class="lf"/>' + T(x + 12, y + 20, name, 'h mono', 'start')
    for i, c in enumerate(cols):
        out += T(x + 12, y + 45 + i * 19, c, 's mono', 'start')
    return out


def ry(y, i):
    return y + 40 + i * 19


def d_er():
    f = Fig('er', 960, 510, 'Entity relationships: event, component and evidence rows point to chat, event and '
            'component_version rows through foreign keys; token counts are keyed by content hash.', mw=800)
    f.add(TABLE(30, 30, 200, 'chat', ['id', 'parent_chat_id', 'branch_mode', 'branch_after_event_id', 'status', 'model']),
          TABLE(300, 30, 240, 'event', ['id', 'chat_id', 'seq', 'kind', 'role', 'content_json', 'component_version_id', 'sent']),
          TABLE(610, 30, 200, 'evidence', ['component_version_id', 'event_id', 'start_char', 'end_char']),
          TABLE(830, 30, 120, 'token_count', ['content_hash', 'model', 'tokens']),
          TABLE(30, 262, 200, 'component', ['id', 'kind', 'origin_chat_id', 'type', 'topic', 'state', 'head_version_id']),
          TABLE(300, 262, 240, 'component_version', ['id', 'component_id', 'version', 'title', 'body',
                                                     'supersedes_version_id', 'verified', 'content_hash']),
          TABLE(610, 262, 200, 'cites', ['component_version_id', 'cited_version_id']),
          TABLE(610, 370, 200, 'embedding', ['component_version_id', 'model', 'dim', 'vec']))
    f.add(T(890, 146, 'keyed by\ncontent_hash\n+ model', 's'))
    f.add(f.line([(300, ry(30, 1)), (265, ry(30, 1)), (265, ry(30, 0)), (234, ry(30, 0))]),
          f.path(f'M30 {ry(30, 1)} H16 V{ry(30, 0)} H26'),
          f.line([(230, ry(30, 3)), (250, ry(30, 3)), (250, 16), (320, 16), (320, 26)], 'lf ld'),
          f.line([(420, 218), (420, 258)]),
          f.line([(130, 262), (130, 184)]),
          f.line([(300, ry(262, 1)), (265, ry(262, 1)), (265, ry(262, 0)), (234, ry(262, 0))]),
          f.path('M470 450 C470 482,420 482,420 454'), T(445, 500, 'supersedes', 's'),
          f.line([(640, 142), (640, 240), (520, 240), (520, 258)]),
          f.line([(610, ry(30, 1)), (575, ry(30, 1)), (575, ry(30, 0)), (544, ry(30, 0))]),
          f.line([(610, ry(262, 0)), (544, ry(262, 0))]),
          f.line([(610, ry(262, 1)), (590, ry(262, 1)), (590, ry(262, 0))], 'ln', None),
          f.line([(610, ry(370, 0)), (575, ry(370, 0)), (575, ry(262, 0) + 10), (544, ry(262, 0) + 10)]))
    f.add(T(30, 472, 'Also: layout, extraction_watermark, fts', 's mono', 'start'))
    return figure(f, 'Arrows point from a foreign key to the row it references; the dashed one is set only for full '
                     'branches. The canvas graph is not stored as edges. It is derived from these rows, as the next '
                     'figure shows.')


def d_edges():
    rows = [('chat.parent_chat_id, mode full or clean', 'branched from', 'ln', 'a'),
            ('attach in T of a component from C', 'merged into', 'lk ld', 'k'),
            ('chat.parent_chat_id, mode rebase', 'rebased from', 'ln lo', 'a'),
            ('attach events', 'attached to (component → chat)', 'lf', 'a'),
            ('component_version.supersedes_version_id', 'supersedes', 'ln', 'a'),
            ('cites, where the citing version is a note', 'promoted to', 'ln', 'a'),
            ('embeddings, computed on demand', 'similar (never stored)', 'lf ld', None)]
    f = Fig('ed', 960, 286, 'Canvas edges and where each comes from: branch, merge, rebase, attach, supersede, '
            'promote and similarity edges, each with its line style.')
    f.add(T(20, 18, 'source of truth', 's', 'start'), T(470, 18, 'drawn as', 's', 'start'), T(612, 18, 'edge', 's', 'start'))
    for i, (src, name, cls, mk) in enumerate(rows):
        y = 50 + i * 34
        f.add(T(20, y + 4, src, 'mono', 'start'), f.line([(470, y), (590, y)], cls, mk), T(612, y + 4.5, name, 'h', 'start'))
    return figure(f, 'Derived edges can’t drift out of sync with the data. Similarity edges are recomputed from '
                     'embeddings whenever Topic view needs them.')


def d_seq():
    f = Fig('sq', 960, 522, 'Drop sequence: hovering estimates locally; dropping components commits at once with undo; '
            'dropping a chat opens a picker with an exact count from count_tokens; pending attachments go out as one '
            'block on the next send.')
    L = {'you': 90, 'cv': 330, 'be': 590, 'api': 850}
    names = {'you': 'You', 'cv': 'Canvas', 'be': 'Backend', 'api': 'Claude API'}
    for k, x in L.items():
        f.add(BOX(x - 70, 14, 140, 34, names[k], c='bk' if k == 'api' else 'b'), f'<path d="M{x} 48 V488" class="lf ld"/>')

    def msg(a, b, y, t, dash=False):
        xa, xb = L[a], L[b]
        return f.line([(xa, y), (xb - 5 if xb > xa else xb + 5, y)], 'ln ld' if dash else 'ln') + LAB((xa + xb) / 2, y - 7, t)
    f.add(msg('you', 'cv', 84, 'drag over chat T'),
          R(L['cv'] + 10, 102, 196, 26, 'b2', 8), T(L['cv'] + 108, 119.5, 'estimate locally, no network', 'sk'),
          msg('cv', 'you', 156, 'ghost: +499 tok (est), 1 duplicate', True),
          msg('you', 'cv', 190, 'drop'))
    f.add(R(150, 206, 520, 84, 'fr', 8), T(162, 222, 'components or a group', 'sk', 'start'),
          msg('cv', 'be', 244, 'POST /attachments'), msg('be', 'cv', 276, 'pending attach events + undo toast', True))
    f.add(R(150, 300, 790, 128, 'fr', 8), T(162, 316, 'a whole chat', 'sk', 'start'),
          msg('cv', 'be', 338, 'POST /preview (exact)'), msg('be', 'api', 364, 'count_tokens(render(T) + picks)'),
          msg('api', 'be', 390, 'input_tokens', True), msg('be', 'cv', 416, 'picker shows the exact delta', True))
    f.add(msg('cv', 'be', 452, 'send next message'), msg('be', 'api', 480, 'messages.stream: pending as one block'),
          T(590, 512, 'reply stored and attachments marked sent in one transaction', 's'))
    return figure(f, 'The hover path never touches the network, so the preview keeps up with the pointer. The exact '
                     'number only matters once you commit to a whole chat’s worth of context.')


def d_chatlife():
    f = Fig('cy', 960, 250, 'Chat lifecycle: active and dormant switch automatically on idle time and activity; '
            'archive and unarchive are manual. Merged and rebased are badges, not states, and nothing collapses '
            'automatically.')
    f.add(DOT(40, 98, 'dt', 7), f.line([(48, 98), (136, 98)]), LAB(92, 101, 'created'))
    f.add(BOX(140, 70, 160, 56, 'active', c='bk'), BOX(440, 70, 160, 56, 'dormant', 'faded on the canvas'),
          BOX(740, 70, 180, 56, 'archived', 'hidden, still searchable'))
    f.add(f.line([(300, 88), (436, 88)]), LAB(368, 85, '7 idle days'), f.line([(440, 110), (304, 110)]),
          LAB(372, 128, 'any activity'), f.line([(600, 98), (736, 98)]), LAB(668, 101, 'archive'))
    f.add(f.path('M220 70 C220 20,830 20,830 66', 'ln ld'), LAB(525, 35, 'archive (manual)'),
          f.path('M830 126 C830 176,220 176,220 130', 'ln ld'), LAB(525, 168, 'unarchive'))
    f.add(T(40, 216, 'Badges, not states:', 'h', 'start'),
          R(196, 199, 140, 26, 'b2', 13), T(266, 216.5, 'merged into T', 'sk'),
          R(346, 199, 150, 26, 'b2', 13), T(421, 216.5, 'rebased into T′', 'sk'),
          R(506, 199, 176, 26, 'b', 13), T(594, 216.5, 'collapse: manual only', 's'),
          T(696, 216, 'A merge never moves or hides its source.', 's', 'start'))
    return figure(f, 'Dormancy is automatic after 7 idle days by default. Archiving is the only way a chat leaves '
                     'the canvas.')


def d_lod():
    f = Fig('lo', 960, 272, 'Level of detail: below zoom 0.4 only cluster hulls show; from 0.4 to 1.0 chat cards; '
            'at 1.0 and above, or when a chat is expanded, its groups and component chips.')
    for ox, t in [(10, 'zoom below 0.4'), (330, 'zoom 0.4 to 1.0'), (650, 'zoom 1.0+, or expanded')]:
        f.add(R(ox, 36, 300, 200, 'pf', 12), T(ox + 150, 24, t, 'h'))
    for i, (t, n) in enumerate([('Sensor fusion', 5), ('Motion planning', 5), ('Fleet telemetry', 4)]):
        f.add(R(30, 54 + i * 58, 260, 46, 'hl', 22), T(160, 82 + i * 58, f'{t} · {n} chats', 'h'))
    ox = 330
    f.add(R(ox + 14, 50, 272, 172, 'hl', 16), T(ox + 28, 68, 'Sensor fusion', 's', 'start'))
    cards = [(ox + 24, 116), (ox + 112, 82), (ox + 112, 160), (ox + 200, 116)]
    for a, b in [(0, 1), (0, 2), (0, 3)]:
        (x1, y1), (x2, y2) = cards[a], cards[b]
        f.add(f.path(f'M{x1 + 70} {y1 + 14} C{x1 + 82} {y1 + 14},{x2 - 12} {y2 + 14},{x2} {y2 + 14}', 'lf', None))
    for x, y in cards:
        f.add(R(x, y, 70, 28, 'b', 6), DOT(x + 10, y + 10, 'dtk', 3), R(x + 18, y + 7, 42, 5, 'bf', 2), R(x + 10, y + 17, 34, 4, 'bf', 2))
    ox = 650
    f.add(R(ox + 16, 50, 268, 174, 'bk', 10), T(ox + 30, 70, 'Lidar driver bring-up', 'h', 'start'))
    for gx, gname, types in [(ox + 28, 'Time sync', 'DCQF'), (ox + 154, 'Driver API', 'ADF')]:
        f.add(R(gx, 82, 118, 132, 'b', 8), T(gx + 10, 100, gname, 's', 'start'))
        for i, t in enumerate(types):
            f.add(CH(gx + 10, 110 + i * 25, t), R(gx + 34, 116 + i * 25, 68, 6, 'bf', 3))
    for ox, t in [(10, 'cluster hulls and counts'), (330, 'cards: status, tokens, open loops'), (650, 'topic groups and component chips')]:
        f.add(T(ox + 150, 260, t, 's'))
    return figure(f, 'Only expanded chats render their components, which keeps a canvas of hundreds of chats light.')


def d_views():
    f = Fig('vw', 960, 300, 'The same six chats in Lineage view, arranged by branches, and in Topic view, arranged by '
            'meaning; Fusion EKF moves into an estimation cluster.')
    f.add(T(240, 26, 'Lineage view: branches decide position', 'h'), T(720, 26, 'Topic view: meaning decides position', 'h'),
          f'<path d="M480 40 V286" class="lf"/>')

    def card(x, y, t, key=False):
        return R(x, y, 112, 30, 'bk' if key else 'b', 7) + T(x + 56, y + 19.5, t, 'k' if key else 's')
    f.add(card(30, 120, 'Lidar driver'), card(180, 70, 'PTP sync'), card(180, 170, 'Jitter debug'),
          card(330, 120, 'Fusion EKF', True), card(330, 210, 'IMU noise'), card(30, 236, 'MPC design'))
    f.add(f.path('M142 135 C160 135,160 85,176 85'), f.path('M142 135 C160 135,160 185,176 185'),
          f.line([(142, 135), (326, 135)], 'lk ld', 'k'), f.line([(386, 150), (386, 206)]))
    f.add(R(510, 52, 250, 136, 'hl', 40), T(635, 72, 'Time sync', 's'),
          R(780, 52, 160, 160, 'hl', 40), T(860, 72, 'Estimation', 's'),
          R(510, 206, 210, 76, 'hl', 30), T(615, 226, 'Control', 's'))
    f.add(card(530, 88, 'Lidar driver'), card(640, 138, 'PTP sync'), card(522, 138, 'Jitter debug'),
          card(804, 90, 'Fusion EKF', True), card(804, 150, 'IMU noise'), card(560, 238, 'MPC design'))
    f.add(f.line([(642, 103), (800, 103)], 'lf ld', None), LAB(720, 106, '0.81'))
    return figure(f, 'Each view stores its own positions, and positions you pin are never moved by auto-layout.')


def d_sim():
    f = Fig('si', 960, 200, 'Cosine similarity thresholds: below 0.75 no edge; 0.75 to 0.90 similar; 0.90 and above '
            'with the same type, a possible duplicate. Both thresholds are starting guesses.')

    def x(v):
        return 60 + (v - 0.5) * 1680
    f.add(R(x(0.5), 60, x(0.75) - x(0.5) - 3, 36, 'pf', 6), T((x(0.5) + x(0.75)) / 2, 83, 'no edge', 's'),
          R(x(0.75), 60, x(0.9) - x(0.75) - 3, 36, 'b', 6), T((x(0.75) + x(0.9)) / 2, 83, 'similar', 'h'),
          R(x(0.9), 60, x(1.0) - x(0.9), 36, 'bk', 6), T((x(0.9) + x(1.0)) / 2, 83, 'possible duplicate', 'k'))
    f.add(f'<path d="M{x(0.5)} 112 H{x(1.0)}" class="ln"/>')
    for v in (0.5, 0.6, 0.7, 0.75, 0.8, 0.9, 1.0):
        f.add(f'<path d="M{x(v):g} 108 V116" class="ln"/>', T(x(v), 132, f'{v:g}', 's'))
    for v, t in ((0.75, 'τ sim = 0.75'), (0.9, 'τ dup = 0.90')):
        f.add(f'<path d="M{x(v):g} 50 V116" class="lk"/>', T(x(v), 42, t, 'sk'))
    f.add(T(x(0.5), 150, 'axis starts at 0.5', 's', 'start'),
          T((x(0.75) + x(0.9)) / 2, 166, 'neighbors and faint edges; decision and\nconstraint pairs get a conflict check (M4)', 's'),
          T((x(0.9) + x(1.0)) / 2, 166, 'same type: a badge\nand a Consolidate action', 's'))
    return figure(f, 'Both thresholds are tuned on the evaluation set before anything depends on them.')


def d_prov():
    f = Fig('pv', 960, 220, 'Provenance: a note cites component versions; each version is proven by a span in a '
            'message; exporting writes a Markdown file whose front matter lists the sources.')
    f.add(BOX(20, 64, 200, 92, 'msg 14 · you', '“go with PTP hardware\ntimestamps” · chars 4–35'),
          BOX(290, 64, 190, 92, 'Decision · v2', 'Use PTP hardware\ntimestamps', c='bk'),
          BOX(550, 64, 190, 92, 'Note · v3', 'Time sync: PTP with\nhardware timestamps'))
    f.add('<path d="M812 54 H900 L930 84 V166 H812 Z" class="b"/><path d="M900 54 V84 H930" class="ln"/>',
          T(871, 104, 'time-sync-ptp.md', 'mono'), T(871, 126, 'front matter lists\nthe sources', 's'))
    f.add(f.line([(290, 110), (224, 110)]), LAB(255, 104, 'evidence'), f.line([(550, 110), (484, 110)]),
          LAB(517, 104, 'cites'), f.line([(740, 110), (808, 110)]), LAB(776, 104, 'export'))
    return figure(f, 'Follow any line of a note back to the exact words it came from.')


def d_import():
    f = Fig('im', 960, 300, 'Import: claude.ai and ChatGPT exports become read-only source chats, and their components '
            'are extracted with Message Batches. Whether claude.ai exports include branch structure is unverified.')
    f.add(BOX(20, 30, 210, 64, 'claude.ai export', 'conversations.json in a .zip'),
          BOX(290, 30, 200, 64, 'app/parser.py', 'extended to keep message uuids'))
    cx, cy = 600, 62
    f.add(f'<path d="M{cx} {cy - 38} L{cx + 62} {cy} L{cx} {cy + 38} L{cx - 62} {cy} Z" class="bd"/>',
          T(cx, cy - 2, 'branch fields?', 'h'), T(cx, cy + 14, 'unverified', 's'))
    f.add(BOX(710, 14, 230, 44, 'Rebuild the tree as full branches', tc='s'),
          BOX(710, 70, 230, 44, 'One linear chat per conversation', tc='s'))
    f.add(f.line([(230, 62), (286, 62)]), f.line([(490, 62), (534, 62)]),
          f.path('M662 62 C686 62,684 36,706 36'), LAB(684, 30, 'yes'),
          f.path('M662 62 C686 62,684 92,706 92'), LAB(684, 110, 'no'))
    f.add(BOX(20, 190, 210, 64, 'ChatGPT export', 'mapping of parent / children', c='bd'),
          T(125, 274, 'inferred: check a real export', 's'))
    f.add(BOX(290, 190, 200, 64, 'Paths become branches', 'shared prefixes → full branches'),
          BOX(550, 190, 170, 64, 'Read-only source chats', 'distill, don’t continue'),
          BOX(780, 190, 160, 64, 'Message Batches', 'extraction at half price', c='bk'))
    f.add(f.line([(230, 222), (286, 222)]), f.line([(490, 222), (546, 222)]), f.line([(720, 222), (776, 222)]),
          f.path('M825 114 C825 152,640 150,635 186'))
    return figure(f, 'Imported chats are sources: you distill from them rather than continue them, because tool '
                     'calls, files and thinking blocks can’t be replayed faithfully. “Continue as-is” '
                     'exists as a text-only replay into a new chat and is labeled lossy.')


def d_arch():
    f = Fig('ar', 960, 400, 'Architecture: the browser UI, a FastAPI backend, SQLite and a local embedder all run on '
            'your machine; only model calls to the Claude API leave it.')
    f.add(R(16, 16, 708, 368, 'bd', 18), T(36, 42, 'Your machine', 'h', 'start'))
    f.add(R(40, 64, 200, 290, 'b', 12), T(140, 92, 'Browser', 'h'))
    for i, t in enumerate(['Canvas · @xyflow/react', 'Inspector', 'Transcript + composer', 'Library · Triage']):
        f.add(R(54, 108 + i * 34, 172, 26, 'bf', 6), T(66, 125.5 + i * 34, t, 's', 'start'))
    f.add(R(310, 64, 210, 290, 'b', 12), T(415, 92, 'FastAPI backend', 'h'))
    for i, t in enumerate(['render() · append-only', 'Extraction worker', 'Token counter · cached',
                           'Embedder · local model', 'Import · Batches client']):
        f.add(R(324, 108 + i * 34, 182, 26, 'bf', 6), T(336, 125.5 + i * 34, t, 's', 'start'))
    f.add('<path d="M580 140 V270 A60 12 0 0 0 700 270 V140" class="b"/><ellipse cx="640" cy="140" rx="60" ry="12" class="b"/>',
          T(640, 184, 'SQLite', 'h'), T(640, 206, 'events\ncomponents\nFTS5 · vectors', 's'))
    f.add(R(776, 64, 168, 200, 'b', 12), T(860, 92, 'Claude API', 'h'))
    for i, t in enumerate(['messages.stream', 'messages.parse', 'count_tokens', 'Message Batches', 'Models']):
        f.add(T(792, 124 + i * 26, t, 's mono', 'start'))
    f.add(f.line([(240, 186), (306, 186)]), LAB(273, 180, 'REST'), f.line([(310, 226), (244, 226)]), LAB(277, 220, 'SSE'),
          f.line([(520, 205), (576, 205)], 'ln', 'a', 'a'), LAB(548, 199, 'SQL'),
          f.line([(520, 100), (772, 100)], 'lk', 'k', 'k'), LAB(648, 94, 'model calls only'))
    return figure(f, 'All state lives in one SQLite file. Embeddings come from a local model, so text leaves the '
                     'machine only inside model calls.')


def d_eval():
    f = Fig('ev', 960, 250, 'Distill fidelity: the same five questions are answered from the full transcript and from '
            'the default picker components only. It passes if the components score at least 90 percent of the '
            'transcript using no more than 20 percent of the tokens.')
    f.add(BOX(20, 93, 150, 64, 'Chat transcript', 'from your export'),
          BOX(220, 93, 170, 64, '5 questions', 'answerable from it'),
          BOX(450, 26, 230, 64, 'Answer from the transcript', 'all of its tokens'),
          BOX(450, 160, 230, 64, 'Answer from picker defaults', '20% of the tokens or less', c='bk'),
          BOX(730, 26, 100, 64, 'accuracy a'), BOX(730, 160, 100, 64, 'accuracy b', c='bk'),
          BOX(860, 82, 90, 86, 'pass if', 'b ≥ 0.9 × a'))
    f.add(f.line([(170, 125), (216, 125)]), f.line([(390, 114), (446, 60)]), f.line([(390, 136), (446, 190)]),
          f.line([(680, 58), (726, 58)]), f.line([(680, 192), (726, 192)]), f.line([(830, 62), (856, 104)]),
          f.line([(830, 188), (856, 146)]))
    return figure(f, 'This is the number that decides the picker’s defaults: if distilled context can’t '
                     'answer what the transcript can, the defaults change.')


# ---------------------------------------------------------------- page parts
SHOTS = {
    'overview': 'Mockup of the canvas in Lineage view: three topic clusters of chat nodes joined by branch, merge and '
                'rebase edges, with a workspace summary panel.',
    'expanded': 'Mockup: the Lidar driver bring-up node expanded into topic groups of typed components, with the '
                'inspector listing them under a context gauge.',
    'component': 'Mockup: details of a decision component with two evidence quotes, highlighted in the transcript '
                 'beside it.',
    'drag': 'Mockup: the Time sync group dragged onto the Fusion EKF tuning node, which shows a drop preview with a '
            'token estimate and a possible duplicate.',
    'drag-close': 'Close-up of the drop preview: Attach 4 components, plus 499 tokens estimated, 1 possible duplicate.',
    'pending': 'Mockup: the Fusion EKF tuning transcript with four pending attachments above the composer and an '
               'undo toast.',
    'picker': 'Mockup: the merge picker with preselected components, estimated and exact token deltas, and a merge '
              'brief option.',
    'rebase': 'Mockup: a dialog explaining that removing a sent component creates a rebased chat, with token sizes '
              'before and after.',
    'openloops': 'Mockup: the Open loops panel listing unresolved questions and tasks by chat, with matching nodes '
                 'highlighted on the canvas.',
    'topic': 'Mockup: Topic view with chats grouped into labeled clusters by meaning and a cluster inspector listing '
             'possible duplicates.',
    'triage': 'Mockup: the Triage table of chats sorted by last activity, with two dormant chats selected for bulk '
              'actions.',
    'library': 'Mockup: the Library with a note, its numbered source citations and a Markdown export preview.',
}


def shot(name, hero=False, w=1440, h=900):
    attrs = 'fetchpriority="high"' if hero else 'loading="lazy"'
    return (f'<button class="shot" type="button" aria-label="Open full size: {e(SHOTS[name])}">'
            f'<img src="shots/{name}.webp" width="{w}" height="{h}" {attrs} decoding="async" alt="{e(SHOTS[name])}">'
            f'</button>')


STEPS = [
    ('overview', 'See every branch at once',
     'Lineage view lays chats out as a branch forest inside topic clusters. Each node shows its status, size, open '
     'loops and pending attachments. Dashed edges are merges; the dotted one is a rebase.'),
    ('expanded', 'Click a chat to see what it knows',
     'The node opens into topic groups of typed components. The inspector repeats them with token counts, under a '
     'gauge of the chat’s context against the model’s window.'),
    ('component', 'Every component points back to its source',
     'Evidence quotes are matched to exact character spans and highlighted in the transcript. A component whose '
     'quotes can’t be matched is unverified and hidden by default. Similar components in other chats are '
     'flagged as possible duplicates.'),
    ('drag-close', 'Drag a group onto another chat',
     'This is the screen at the top of the page, up close. While you hover, the target shows the token cost from '
     'cached counts, with no network call, and flags possible duplicates. Dropping components commits at once, with '
     'an undo toast.'),
    ('pending', 'Attachments wait for your next message',
     'Dropped components sit in a tray, removable until you send. Then they go in front of your text as one block, '
     'so the request only grows at the end.'),
    ('picker', 'Dragging a whole chat opens a picker',
     'Decisions, constraints, facts, artifacts and open questions and tasks are preselected. Summaries, and possible '
     'duplicates of what the target already has, are not. The exact delta comes from count_tokens before you '
     'confirm.'),
    ('rebase', 'Removing sent context means a rebase',
     'The model has already read it, so the chat is never edited. A new chat starts from the current context minus '
     'what you removed. The original keeps its place and gets a badge.'),
    ('openloops', 'Open loops: what you left unresolved',
     'Every open question and task in the workspace, oldest first, each one click from its source. Extraction marks '
     'one resolved when a later message answers it.'),
    ('topic', 'Topic view groups chats by meaning',
     'The same chats, placed by component embeddings, with generated cluster labels. The cluster inspector lists '
     'possible duplicates to consolidate.'),
    ('triage', 'Triage the long tail',
     'Chats sorted by last activity, with status, size and open loops. Select a few, then archive them, distill them '
     'to notes or merge them into a new chat.'),
    ('library', 'Keep what you learned as notes',
     'A note cites the component versions it came from, so every line traces back to a message. Notes export as '
     'Markdown files with their sources in the front matter.'),
]

TYPES = [('D', 'Decision'), ('F', 'Fact'), ('C', 'Constraint'), ('A', 'Artifact'), ('Q', 'Question'), ('T', 'Task'),
         ('S', 'Summary')]

COMPONENT_XML = '''<context_component id="k_01JF8Q" v="2" type="decision" topic="Time sync" source="Lidar driver bring-up › msgs 13–14">
Sync lidar and IMU clocks with PTP (IEEE 1588) using NIC hardware timestamps.
Rationale: the EKF needs ≤ 1 ms skew; NTP measured 4–8 ms on target.
</context_component>'''

NOTE_MD = '''---
id: n_01JF8QK2
version: 3
topic: Time synchronization
sources:
  - chat: Lidar driver bring-up
    messages: 12–14
    component: k_01JF8Q@v2
  - chat: PTP time sync
    messages: 5
    component: k_01JG2M@v1
---
# Time sync: PTP with hardware timestamps

- Sync lidar and IMU clocks with PTP (IEEE 1588) using NIC hardware timestamps.
- The EKF needs ≤ 1 ms lidar–IMU skew; NTP measured 4–8 ms on target.
- Use a PTP-capable switch as boundary clock; keep all sensors on one L2 segment.
- Open: confirm NIC support with `ethtool -T`.'''

ROAD = [
    ('M0', 'Core loop', 'Schema, event log, render(), streaming send, full and clean branches, claude.ai import, CLI.',
     'The append-only property test passes, and cache reads appear from turn 2 on a 3-turn chat whose prefix is above '
     'the cache minimum.'),
    ('M1', 'Extraction', 'Pre-pass, LLM pass and validation; manual components; inspector list UI; eval harness.',
     'The eval runs end to end, and evidence validity is at least 98%.'),
    ('M2', 'Canvas', 'Lineage view, level of detail, click to expand groups, the full drag-and-drop matrix, '
     'preview and confirm, pending attachments, undo, rebase.',
     'Assembling a chat from parts of others takes under 30 s on 3 real tasks.'),
    ('M3', 'Orientation and knowledge', 'Embeddings, Topic view and clusters, duplicates, open loops, triage, Library '
     'and Markdown export, ChatGPT import.',
     'Open loops matches the hand-labeled open items with at least 85% recall.'),
    ('M4', 'After v1', 'Conflict detection, citation-backed answers, a second provider adapter.', None),
]

TARGETS = [('≥ 98%', 'evidence validity: quotes that match'), ('≥ 85%', 'recall of hand-labeled items'),
           ('≤ 5%', 'duplicates within one chat'), ('≤ 5%', 'questions wrongly marked resolved'),
           ('≥ 90%', 'distill fidelity, at ≤ 20% of the tokens')]

NAV = [('walkthrough', 'Walkthrough'), ('concepts', 'Concepts'), ('rule', 'The rule'), ('requests', 'Requests'),
       ('operations', 'Operations'), ('extraction', 'Extraction'), ('data', 'Data model'), ('drops', 'Drag and drop'),
       ('orientation', 'Orientation'), ('library', 'Library'), ('import', 'Import'), ('architecture', 'Architecture'),
       ('evaluation', 'Evaluation'), ('roadmap', 'Roadmap'), ('decisions', 'Decisions')]

CSS = r'''
:root{color-scheme:dark;--bg:#1a0f1f;--ink:#f8f2fa;--mut:#cbbbd8;--dusk:#8f7aa8;--rose:#ff8fa3;
--box:rgba(143,122,168,.17);--edge:rgba(248,242,250,.55);--key:#ff8fa3;--keybox:rgba(255,143,163,.14);
--D:#ff8fa3;--C:#d9adff;--F:#a9c4ff;--A:#88d3d8;--Q:#ffb38a;--T:#ffb38a;--S:#9b87b5;
--rule:rgba(143,122,168,.32);scrollbar-color:#8f7aa8 #1a0f1f}
:root[data-theme=light],:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html{scroll-padding-top:72px}
body{margin:0;background:var(--bg);color:var(--ink);font:16.5px/1.6 Inter,system-ui,-apple-system,"Segoe UI",sans-serif;overflow-x:clip;-webkit-font-smoothing:antialiased}
a{color:var(--rose);text-underline-offset:3px}
h1,h2{font-family:"Inter Tight",Inter,system-ui,sans-serif;font-weight:300;line-height:1.05;margin:0;letter-spacing:-.01em}
h1{font-size:clamp(38px,5.2vw,52px)}
h2{font-size:clamp(32px,3.8vw,44px);max-width:24ch;margin-bottom:16px}
h3{font-size:18.5px;line-height:1.3;margin:0 0 8px;font-weight:600}
p{margin:0 0 12px;max-width:68ch}
code{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:.88em;overflow-wrap:anywhere}
.band{padding-block:clamp(40px,5vw,76px);padding-left:max(5vw,16px,env(safe-area-inset-left,0px));padding-right:max(5vw,16px,env(safe-area-inset-right,0px))}
.wrap{max-width:1240px;margin:0 auto}
.alt{--bg:#22142a;background:var(--bg)}
.rose{--bg:#ff8fa3;--ink:#1a0f1f;--mut:#57283c;--box:rgba(26,15,31,.07);--edge:rgba(26,15,31,.62);--key:#1a0f1f;--keybox:rgba(26,15,31,.13);--rule:rgba(26,15,31,.25);background:var(--bg);color:var(--ink)}
.rose a{color:var(--ink)}
.lede{font-size:clamp(17px,1.5vw,19px);color:var(--mut)}
.hero{padding-top:clamp(28px,4vw,56px);padding-bottom:clamp(32px,4vw,56px)}
.hgrid{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,8fr);gap:clamp(24px,4vw,56px);align-items:center}
.hgrid h1{margin-bottom:16px}
.moves{list-style:none;padding:0;margin:22px 0;display:grid;gap:12px}
.moves li{position:relative;padding-left:20px;max-width:54ch}
.moves li::before{content:"";position:absolute;left:0;top:.6em;width:9px;height:9px;border-radius:50%;background:var(--rose)}
.note{font-size:14.5px;color:var(--mut)}
.shot{display:block;width:100%;padding:0;margin:0;border:1px solid rgba(143,122,168,.5);border-radius:12px;overflow:hidden;background:#130a17;cursor:zoom-in;box-shadow:0 24px 60px rgba(0,0,0,.45)}
.shot img{display:block;width:100%;height:auto}
.shot:focus-visible,.links a:focus-visible,button:focus-visible{outline:3px solid var(--rose);outline-offset:3px}
.links{display:flex;gap:4px;padding:8px max(5vw,16px);background:#1a0f1f;border-block:1px solid var(--rule);white-space:nowrap}
.links a{flex:none;display:inline-flex;align-items:center;min-height:44px;padding:0 12px;border-radius:8px;color:var(--ink);text-decoration:none;font-size:14.5px}
.links a:hover{background:rgba(255,143,163,.14)}
@media(min-width:900px){.links{position:sticky;top:0;z-index:5}}
.walk{display:grid;gap:clamp(40px,5vw,72px);margin-top:36px}
.step{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2.3fr);gap:clamp(18px,3vw,44px);align-items:start}
.step p{color:var(--mut)}
.types{display:flex;flex-wrap:wrap;gap:10px 18px;margin:8px 0 0;padding:0;list-style:none}
.types li{display:flex;align-items:center;gap:8px;font-size:15px}
.ty{display:inline-grid;place-items:center;width:22px;height:22px;border-radius:6px;font:700 12px Inter,sans-serif;color:#1a0f1f}
.fig{margin:32px 0 0}
.scroll{overflow-x:auto}
.fig .scroll{padding-bottom:6px}
figcaption{margin-top:12px;color:var(--mut);font-size:15px;max-width:76ch}
.dg{display:block;width:100%;height:auto;min-width:var(--mw);color:var(--ink);font-family:Inter,system-ui,sans-serif}
.dg text{font-size:12.5px;fill:currentColor}
.dg .h{font-weight:600}
.dg .s{fill:var(--mut);font-size:11.5px}
.dg .sk{fill:var(--key);font-size:11.5px;font-weight:600}
.dg .k{fill:var(--key);font-weight:600}
.dg .hit{fill:var(--key);font-weight:600}
.dg .mono{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:11.5px}
.dg .tl{fill:#1a0f1f;font-weight:700;font-size:10.5px}
.dg .b{fill:var(--box);stroke:var(--edge);stroke-width:1.2}
.dg .bk{fill:var(--keybox);stroke:var(--key);stroke-width:1.8}
.dg .b2{fill:var(--keybox);stroke:var(--key);stroke-width:1.3;stroke-dasharray:5 4}
.dg .bd{fill:none;stroke:var(--edge);stroke-width:1.2;stroke-dasharray:5 4}
.dg .bf{fill:var(--box);stroke:none}
.dg .pf{fill:none;stroke:var(--edge);stroke-opacity:.4;stroke-width:1}
.dg .hl{fill:var(--keybox);stroke:var(--key);stroke-opacity:.6;stroke-width:1.2;stroke-dasharray:4 4}
.dg .fr{fill:none;stroke:var(--edge);stroke-opacity:.6;stroke-width:1.1;stroke-dasharray:3 4}
.dg .ln{fill:none;stroke:currentColor;stroke-width:1.4}
.dg .lk{fill:none;stroke:var(--key);stroke-width:1.9}
.dg .lf{fill:none;stroke:currentColor;stroke-width:1.2;stroke-opacity:.45}
.dg .ld{stroke-dasharray:5 4}
.dg .lo{stroke-dasharray:1.5 4.5;stroke-linecap:round;stroke-width:2.2}
.dg .lb{fill:var(--bg)}
.dg .mf{fill:currentColor}
.dg .mk{fill:var(--key)}
.dg .dt{fill:currentColor}
.dg .dtk{fill:var(--key)}
.dg .dtf{fill:currentColor;fill-opacity:.35}
.dg .da{fill:var(--key)}
.dg .ring{fill:none;stroke:currentColor;stroke-width:1.6}
.dg .pc{fill:var(--keybox);stroke:var(--edge);stroke-width:1}
.dg .nw{fill:var(--key);stroke:var(--key)}
.dg .nwt{fill:var(--bg);font-weight:600;font-size:11.5px}
.dg .x{fill:none;stroke:var(--key);stroke-width:2.4;stroke-linecap:round}
.dg .tD{fill:var(--D)}.dg .tC{fill:var(--C)}.dg .tF{fill:var(--F)}.dg .tA{fill:var(--A)}.dg .tQ{fill:var(--Q)}.dg .tT{fill:var(--T)}.dg .tS{fill:var(--S)}
.mx{width:100%;border-collapse:collapse;margin-top:24px;font-size:15.5px}
.mx th,.mx td{padding:13px 14px;text-align:left;vertical-align:top;border-bottom:1px solid var(--rule)}
.mx thead th{color:var(--mut);font-weight:600;font-size:14.5px}
.mx tbody th{font-weight:600;white-space:nowrap}
.pill{display:inline-block;margin-right:6px;padding:0 8px;border-radius:9px;font-size:12.5px;font-weight:600;line-height:20px;background:var(--rose);color:#1a0f1f}
.pill.i{background:none;color:var(--rose);box-shadow:inset 0 0 0 1.5px var(--rose)}
.legend{margin-top:12px;color:var(--mut);font-size:15px}
.rules{margin:18px 0 0;padding-left:20px;display:grid;gap:8px;max-width:76ch}
.code{margin-top:24px;border-radius:12px;background:#130a17;border:1px solid var(--rule);overflow:hidden}
.codebar{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:6px 8px 6px 14px;border-bottom:1px solid var(--rule);color:var(--mut);font-size:14px}
.codebar button{min-height:44px;padding:0 16px;border-radius:9px;border:1px solid rgba(255,143,163,.5);background:none;color:var(--rose);font:600 14.5px Inter,sans-serif;cursor:pointer}
pre{margin:0;padding:14px 16px;overflow-x:auto;font:13px/1.6 "JetBrains Mono",ui-monospace,monospace;color:#eadff0}
.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:clamp(20px,4vw,48px)}
.targets{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin-top:24px}
.targets div{padding:16px 18px;border-radius:12px;background:rgba(143,122,168,.14)}
.targets b{display:block;font-family:"Inter Tight",Inter,sans-serif;font-weight:300;font-size:34px;line-height:1.1;color:var(--rose)}
.targets span{color:var(--mut);font-size:15px}
.road{list-style:none;margin:28px 0 0;padding:0}
.road li{display:grid;grid-template-columns:76px minmax(0,1fr);gap:18px;padding:20px 0;border-top:1px solid var(--rule)}
.road .m{font-family:"Inter Tight",Inter,sans-serif;font-weight:300;font-size:36px;line-height:1;color:var(--rose)}
.road p{margin:0 0 6px}
.exit{color:var(--mut);font-size:15px}
.list{margin:0;padding-left:20px;display:grid;gap:8px}
.cv{content-visibility:auto;contain-intrinsic-size:auto 1300px}
footer{padding:28px max(5vw,16px) 40px;color:var(--mut);font-size:14.5px;border-top:1px solid var(--rule)}
footer p{max-width:none}
#lb{width:100vw;height:100vh;max-width:none;max-height:none;margin:0;padding:64px 16px 24px;border:0;background:rgba(14,7,17,.97);color:var(--ink);overflow:auto}
#lb::backdrop{background:rgba(0,0,0,.6)}
#lbi{display:block;width:1440px;max-width:none;height:auto;margin:0 auto;border-radius:10px}
#lbc{max-width:1440px;margin:12px auto 0;color:var(--mut);font-size:14.5px}
#lbx{position:fixed;top:10px;right:16px;min-height:44px;padding:0 18px;border-radius:10px;border:1px solid rgba(248,242,250,.3);background:#2a1a33;color:var(--ink);font:600 15px Inter,sans-serif;cursor:pointer}
@media(max-width:900px){.hgrid,.step,.two{grid-template-columns:minmax(0,1fr)}}
@media(max-width:600px){table{font-size:13px}.stack thead{display:none}.stack tr{display:grid;padding-block:10px;border-bottom:1px solid var(--rule)}.stack th,.stack td{border:0}.stack tbody th{padding:4px 0}.stack td{display:flow-root;padding:3px 0;padding-inline-start:8em;text-align:start}.stack td::before{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal;color:var(--mut)}.stack td:empty{display:none}}
'''

STACK_JS = ("<script>new MutationObserver(()=>{for(const c of document.querySelectorAll('.stack td:not([data-l])'))"
            "{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0]"
            ".cells[i]?.textContent||''}}).observe(document,{childList:true,subtree:true})</script>")

MAIN_JS = r'''<script>
{
  const lb = document.getElementById('lb'), im = document.getElementById('lbi'), cap = document.getElementById('lbc');
  document.addEventListener('click', ev => {
    const b = ev.target.closest('.shot');
    if (!b) return;
    const i = b.querySelector('img');
    im.src = i.currentSrc || i.src; im.alt = i.alt; cap.textContent = i.alt;
    im.style.width = (i.naturalWidth > 1600 ? i.naturalWidth / 2 : i.naturalWidth) + 'px';
    if (lb.showModal) lb.showModal(); else lb.setAttribute('open', '');
  });
  lb.addEventListener('click', ev => { if (ev.target === lb || ev.target.id === 'lbx') lb.close(); });
  for (const btn of document.querySelectorAll('.codebar button')) {
    btn.addEventListener('click', async () => {
      const pre = btn.closest('.code').querySelector('pre');
      try { await navigator.clipboard.writeText(pre.textContent); btn.textContent = 'Copied'; }
      catch (err) { btn.textContent = 'Select the text to copy'; }
      setTimeout(() => { btn.textContent = 'Copy'; }, 2200);
    });
  }
}
</script>'''


def codeblock(name, text):
    return (f'<div class="code"><div class="codebar"><span>{e(name)}</span><button type="button">Copy</button></div>'
            f'<pre>{e(text)}</pre></div>')


def band(id_, title, body, cls=''):
    return f'<section class="band {cls}" id="{id_}"><div class="wrap"><h2>{title}</h2>{body}</div></section>'


def build():
    walk = ''.join(
        f'<article class="step"><div><h3>{e(h)}</h3><p>{e(p)}</p></div>'
        f'{shot(n, w=496 if n == "drag-close" else 1440, h=410 if n == "drag-close" else 900)}</article>'
        for n, h, p in STEPS)
    types = ''.join(f'<li><span class="ty" style="background:var(--{k})">{k}</span>{v}</li>' for k, v in TYPES)
    matrix = '''<div class="scroll"><table class="mx stack">
<thead><tr><th>Drag</th><th>Onto empty canvas</th><th>Onto a chat</th><th>Onto the Library</th></tr></thead>
<tbody>
<tr><th>Component</th><td>New chat seeded with it</td><td><span class="pill i">instant</span>Pending attach</td><td>Promote to a note</td></tr>
<tr><th>Topic group</th><td>New chat seeded with the group</td><td><span class="pill i">instant</span>Attach all of it</td><td>One note per group</td></tr>
<tr><th>Chat</th><td><span class="pill">picker</span>Distill into a new chat; Alt-drag makes a full branch</td><td><span class="pill">picker</span>Merge, with an optional brief</td><td>Distill to notes</td></tr>
<tr><th>Several items</th><td>New chat from the deduplicated union</td><td>Attach the union</td><td>Consolidate to notes</td></tr>
<tr><th>Library note</th><td>New chat seeded with it</td><td><span class="pill i">instant</span>Pending attach</td><td>Reorder</td></tr>
<tr><th>Text you select</th><td>Manual component, new chat</td><td>Manual component, attached</td><td>Manual component, as a note</td></tr>
</tbody></table></div>
<p class="legend"><span class="pill i">instant</span>commits right away with an undo toast. <span class="pill">picker</span>opens the picker and gets an exact count from <code>count_tokens</code>. Read-only imported chats, and the chat being dragged, are not drop targets.</p>'''
    road = ''.join(f'<li><span class="m">{m}</span><div><h3>{e(t)}</h3><p>{e(s)}</p>'
                   + (f'<p class="exit">Done when: {e(x)}</p>' if x else '') + '</div></li>' for m, t, s, x in ROAD)
    targets = ''.join(f'<div><b>{e(v)}</b><span>{e(t)}</span></div>' for v, t in TARGETS)
    nav = ''.join(f'<a href="#{i}">{t}</a>' for i, t in NAV)

    body = f'''
<header class="band hero"><div class="wrap hgrid">
<div>
<h1>How Context Graph works</h1>
<p class="lede">Every chat is a node on a canvas. Click one to see its context as typed components grouped by topic. Drag chats or components onto empty canvas to start a chat, or onto another chat to add them as context.</p>
<ul class="moves">
<li><b>Click</b> a chat to see its decisions, facts and open questions, each linked to the message it came from.</li>
<li><b>Drag</b> onto the canvas for a new chat, or onto a chat to attach. Every drop shows its token cost first.</li>
<li><b>Never edit</b> what was sent. Removing context starts a new chat, so caching and history stay intact.</li>
</ul>
<p class="note">Screens are mockups with sample data; the app isn’t built yet. Click any screen to open it full size.</p>
</div>
<div>{shot('drag', hero=True)}</div>
</div></header>
<nav class="links scroll" aria-label="Sections">{nav}</nav>
<main>
{band('walkthrough', 'A walkthrough in screens', f'<p class="lede">Sample workspace: robotics chats about sensor fusion, motion planning and fleet telemetry.</p><div class="walk">{walk}</div>')}
{band('concepts', 'Five records do the work', '<p class="lede">Chats are append-only logs. Components are what a chat knows, each with versions and evidence. Groups aren’t stored: they’re the components in one chat that share a topic.</p><ul class="types" aria-label="Component types">' + types + '</ul>' + d_concepts(), 'alt cv')}
{band('rule', 'Nothing that was sent is ever edited', '<p class="lede">Each request repeats the previous one byte for byte and adds to the end. The prompt cache rewards exactly that, replayed thinking blocks stay valid, and the log records what the model saw. Removing sent context, editing a sent message or reordering would break it, so those make a new chat instead.</p>' + d_rule(), 'rose cv')}
{band('requests', 'What one request contains', '<p class="lede">render() turns a chat’s events into a Messages API request deterministically: no timestamps, no random ids, sorted keys.</p>' + d_anatomy() + '<ul class="rules"><li>The preamble is the components attached before the first message, in one block with its own breakpoint.</li><li>Later attachments are joined into one block in front of your next message, because a breakpoint looks back at most 20 block positions for an earlier entry.</li><li>Component text never goes in a system message: system carries operator authority, and components can quote pasted content.</li></ul>' + codeblock('How one component is serialized', COMPONENT_XML) + d_cache(), 'cv')}
{band('operations', 'Six ways context moves between chats', '<p class="lede">Merges append to the tail of a chat or seed a new one. A rebase is the only way to drop context a chat has already sent.</p>' + d_ops(), 'alt cv')}
{band('extraction', 'How a chat becomes components', '<p class="lede">Extraction runs after a turn once the chat has been idle for 30 seconds or loses focus, and whenever you ask. It defaults to <code>claude-opus-5-5</code> at low effort; <code>claude-haiku-5-5</code> is the cost lever, adopted only if it holds up on the evaluation.</p>' + d_extract() + d_validate() + d_complife() + d_supersede(), 'cv')}
{band('data', 'Data model', '<p class="lede">One SQLite file in WAL mode, with FTS5 for search. Embeddings are float32 blobs searched by brute force: 20,000 components × 384 dimensions is about 31 MB.</p>' + d_er() + d_edges(), 'alt cv')}
{band('drops', 'What each drop does', '<p class="lede">Rows are what you drag, columns are where you drop it.</p>' + matrix + d_seq(), 'cv')}
{band('orientation', 'Keeping many branches manageable', '<p class="lede">The canvas is where you act. What cuts the clutter is below, together with the Open loops and Triage screens in the walkthrough.</p>' + d_chatlife() + d_lod() + d_views() + d_sim(), 'alt cv')}
{band('library', 'From chats to notes', '<p class="lede">Promote a component, group, chat or cluster. Synthesis writes one note per topic, consolidates duplicates and cites the component versions it used. Each note exports as a Markdown file that works in Obsidian-style vaults.</p>' + d_prov() + codeblock('time-sync-ptp.md', NOTE_MD), 'cv')}
{band('import', 'Bringing in your old chats', '<p class="lede">claude.ai and ChatGPT have no API for reading or writing conversations, so history arrives through their data exports.</p>' + d_import(), 'alt cv')}
{band('architecture', 'Everything runs on one machine', '<p class="lede">Python 3.12, FastAPI, SQLite and NumPy behind a React and TypeScript canvas built on <code>@xyflow/react</code> and elkjs. The repo pins <code>anthropic==1.6.0</code>; whether that version has <code>messages.parse</code>, <code>count_tokens</code> and <code>fallbacks</code> is to be checked before M1.</p>' + d_arch(), 'cv')}
{band('evaluation', 'How we’ll know distillation works', '<p class="lede">The eval set is 30 of your own chats, hand-labeled for decisions, constraints, open questions and resolutions. Model, effort, thresholds and the embedding model are chosen from its numbers. Targets below are initial and will be calibrated.</p>' + d_eval() + f'<div class="targets">{targets}</div>', 'alt cv')}
{band('roadmap', 'Roadmap', f'<ol class="road">{road}</ol>', 'cv')}
{band('decisions', 'Decided, and still open', '''<div class="two"><div><h3>Decided on 2026-12-12</h3><ul class="list"><li>One machine for now: local SQLite, no sync.</li><li>Claude only in v1, behind an adapter interface.</li><li>No automatic collapse after a merge or rebase. Sources stay where they are, with a badge.</li></ul></div>
<div><h3>Still open</h3><ul class="list"><li>A sample claude.ai export, to settle whether it includes branch structure.</li><li>Unverified until checked: the React Flow APIs the canvas relies on (<code>getIntersectingNodes</code>, <code>screenToFlowPosition</code>, <code>onlyRenderVisibleElements</code>), structured outputs inside Message Batches, and the ChatGPT export shape.</li><li>Starting thresholds (0.75, 0.90) and the embedding model, pending the eval.</li></ul></div></div>''', 'alt cv')}
</main>
<footer><p>Built from <code>docs/spec-context-graph.md</code> in pull request #1 on davidmakoto/cc8. Mockups are static HTML rendered with Playwright; the workspace, chats and numbers in them are sample data.</p></footer>
<dialog id="lb" aria-label="Full-size screenshot"><button id="lbx" type="button">Close</button><img id="lbi" alt=""><p id="lbc"></p></dialog>
'''
    page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>How Context Graph works</title>
<meta name="claude:search" content="An illustrated explainer for Context Graph, a planned chat client that shows each conversation as a node on a canvas, splits its context into typed components grouped by topic, and lets you drag components between chats. It walks through eleven mockup screens and about twenty line diagrams of the request layout, prompt caching, extraction, data model, drag-and-drop rules and roadmap. Dark plum page; reads like an engineering design doc or a product walkthrough.">
<meta name="color-scheme" content="dark">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@300&family=Inter:wght@400;600;700&family=JetBrains+Mono:wght@400&display=swap" rel="stylesheet">
<style>{CSS}</style>
{STACK_JS}
</head>
<body>{body}{MAIN_JS}
</body>
</html>
'''
    (HERE / 'index.html').write_text(page, encoding='utf-8')
    print('wrote', HERE / 'index.html', len(page), 'bytes')


if __name__ == '__main__':
    build()
