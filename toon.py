"""Chirpleaf drawing kit: papercut shapes, the Chirpleaf robin rig, and animated props (all original vector art)."""
import math, random
import cairocffi as cairo
pi, sin, cos = math.pi, math.sin, math.cos
FONT = "CL Fredoka"
def rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
def clamp(x, a=0., b=1.): return a if x < a else b if x > b else x
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def pop(x):                      # springy 0 -> 1
    if x <= 0: return 0.
    if x >= 1: return 1.
    return 1 + 2 ** (-9 * x) * sin((x * 9 - .75) * 2 * pi / 3) * 1.0
def lerp(a, b, k): return a + (b - a) * k
def hop(x, h=1.): x = clamp(x); return -4 * h * x * (1 - x)
def shade(col, k): return tuple(clamp(v * k) for v in (rgb(col) if isinstance(col, str) else col))
def setc(c, col, a=1.):
    r = rgb(col) if isinstance(col, str) else col; c.set_source_rgba(*r[:3], a)
class at:                        # with at(c, x, y, s, rot, sx, sy)
    def __init__(s, c, x=0, y=0, k=1, rot=0, sx=1, sy=1): s.a = (c, x, y, k, rot, sx, sy)
    def __enter__(s):
        c, x, y, k, rot, sx, sy = s.a; c.save(); c.translate(x, y)
        if rot: c.rotate(rot)
        f = lambda v: v if abs(v) > 1e-3 else 1e-3
        c.scale(f(k * sx), f(k * sy)); return c
    def __exit__(s, *e): s.a[0].restore()
def ell(c, x, y, rx, ry, col=None, a=1., rot=0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(max(rx, .01), max(ry, .01)); c.new_sub_path(); c.arc(0, 0, 1, 0, 2 * pi); c.restore()
    if col is not None: setc(c, col, a); c.fill()
def poly(c, pts, col=None, a=1.):
    c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path()
    if col is not None: setc(c, col, a); c.fill()
def blob(c, pts, col=None, a=1., closed=True, k=.5):
    n = len(pts); g = (lambda i: pts[i % n]) if closed else (lambda i: pts[max(0, min(n - 1, i))])
    c.move_to(*pts[0])
    for i in range(n if closed else n - 1):
        p0, p1, p2, p3 = g(i - 1), g(i), g(i + 1), g(i + 2)
        c.curve_to(p1[0] + (p2[0] - p0[0]) * k / 3, p1[1] + (p2[1] - p0[1]) * k / 3, p2[0] - (p3[0] - p1[0]) * k / 3, p2[1] - (p3[1] - p1[1]) * k / 3, *p2)
    if closed: c.close_path()
    if col is not None: setc(c, col, a); c.fill()
def rr(c, x, y, w, h, r, col=None, a=1.):
    r = min(r, w / 2, h / 2); c.new_sub_path()
    c.arc(x + w - r, y + r, r, -pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, pi / 2); c.arc(x + r, y + h - r, r, pi / 2, pi); c.arc(x + r, y + r, r, pi, 1.5 * pi); c.close_path()
    if col is not None: setc(c, col, a); c.fill()
def stroke(c, pts, w, col, a=1., curve=True):
    if curve and len(pts) > 2: blob(c, pts, closed=False, k=1)
    else: c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_width(w); setc(c, col, a); c.stroke()
def leaf(c, x, y, L, w, ang, col, vein=True):
    c.save(); c.translate(x, y); c.rotate(ang); c.move_to(0, 0); c.curve_to(L * .3, -w, L * .75, -w, L, 0); c.curve_to(L * .75, w, L * .3, w, 0, 0); setc(c, col); c.fill()
    if vein: stroke(c, [(L * .08, 0), (L * .8, 0)], max(1.5, w * .09), shade(col, .8), .7)
    c.restore()
def paper(c, box, draw, off=7, a=.2):      # draw() with a soft papercut shadow
    c.save(); c.rectangle(*box); c.clip(); c.push_group(); draw(); g = c.pop_group()
    for k, q in ((1.5, .4), (1, .6)): c.save(); c.translate(off * .6 * k, off * k); c.set_source_rgba(.05, .15, .15, a * q); c.mask(g); c.restore()
    c.set_source(g); c.paint(); c.restore()
def text(c, s, x, y, size, col, align='c', a=1., outline=None, ow=0, font=FONT):
    c.select_font_face(font); c.set_font_size(size); e = c.text_extents(s); X = x - (e[4] / 2 if align == 'c' else 0)
    if outline:
        c.move_to(X, y); c.text_path(s); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_width(ow * 2); setc(c, outline, a); c.stroke()
    c.move_to(X, y); setc(c, col, a); c.show_text(s); return e[4]
def star(c, x, y, r, col, rot=0, a=1., n=5, inner=.5):
    poly(c, [(x + cos(rot - pi / 2 + i * pi / n) * r * (1 if i % 2 == 0 else inner), y + sin(rot - pi / 2 + i * pi / n) * r * (1 if i % 2 == 0 else inner)) for i in range(2 * n)], col, a)
def sparkle(c, x, y, r, col='#FFF6C9', a=1.): star(c, x, y, r, col, 0, a, 4, .28)
def note(c, x, y, s, col, rot=0, a=1.):
    with at(c, x, y, s, rot): ell(c, 0, 0, 13, 10, col, a, -.4); stroke(c, [(11, -3), (11, -52)], 6, col, a, False); stroke(c, [(11, -52), (28, -42), (30, -26)], 7, col, a)
def heart(c, x, y, s, col, a=1.):
    with at(c, x, y, s): c.move_to(0, 12); c.curve_to(-34, -10, -16, -34, 0, -14); c.curve_to(16, -34, 34, -10, 0, 12); setc(c, col, a); c.fill()
def shadow(c, x, y, rx, a=.16): ell(c, x, y, rx, rx * .16, '#0B3A2E', a)
def isblink(t, seed=0): return ((t * .31 + seed * .37) % 1) < .045
def eye(c, x, y, r, t, seed=0, look=(0, 0), mode='open', col='#2B2420'):
    if mode == 'happy': c.new_sub_path(); c.arc(x, y + r * .5, r * .95, pi * 1.12, pi * 1.88); c.set_line_width(r * .5); c.set_line_cap(cairo.LINE_CAP_ROUND); setc(c, col); c.stroke(); return
    if mode == 'closed' or isblink(t, seed): c.new_sub_path(); c.arc(x, y - r * .4, r * .95, pi * .12, pi * .88); c.set_line_width(r * .45); c.set_line_cap(cairo.LINE_CAP_ROUND); setc(c, col); c.stroke(); return
    ell(c, x, y, r, r * 1.12, col); ell(c, x + r * (.3 + .2 * look[0]), y - r * (.38 - .2 * look[1]), r * .36, r * .36, '#FFFFFF'); ell(c, x - r * .3, y + r * .42, r * .17, r * .17, '#FFFFFF', .8)
def face(c, x, y, s, t, seed=0, mouth=0., mode='open', gap=30, cheeks='#FF7F7F', look=(0, 0), col='#2B2420'):
    with at(c, x, y, s):
        eye(c, -gap, 0, 10, t, seed, look, mode, col); eye(c, gap, 0, 10, t, seed, look, mode, col)
        ell(c, -gap - 14, 18, 11, 7, cheeks, .55); ell(c, gap + 14, 18, 11, 7, cheeks, .55)
        if mouth > .08: ell(c, 0, 20, 11 + 3 * mouth, 4 + 13 * mouth, '#8C2F39'); ell(c, 0, 20 + 8 * mouth, 7, 5 * mouth, '#FF8A8A')
        else: c.new_sub_path(); c.arc(0, 12, 12, pi * .15, pi * .85); c.set_line_width(4.5); c.set_line_cap(cairo.LINE_CAP_ROUND); setc(c, col); c.stroke()

# ---------------------------------------------------------------- Chirpleaf the robin (stands on y=0, about 330 tall)
def robin(c, x, y, s, t, mouth=0., wl=.35, wr=.35, step=0., lean=0., sq=0., eyes='open', flip=1, look=(0, 0), hat=None, hand=None, lift=0.):
    """wl / wr: wing angle, 0 = down by the side, 1.57 = straight out, 2.7 = up. step: walk phase. sq: squash. lift: feet off the ground"""
    shadow(c, x, y + 4, 95 * s * (1 - min(.45, lift / 400)), .18)
    B, BD, CH, BE, W = '#F29B72', '#E07F55', '#EF7B4C', '#FCE6C6', '#D66F48'
    with at(c, x, y - lift, s, 0, flip):
        for k, d in ((-1, 0), (1, pi)):                                                   # legs
            f = max(0, sin(step + d)) * 26; stroke(c, [(k * 30, -62), (k * 33, -8 - f)], 10, '#D98A2B')
            for q in (-16, 0, 16): stroke(c, [(k * 33, -8 - f), (k * 33 + q + 5, 0 - f)], 8, '#D98A2B')
        with at(c, 0, -52, 1, lean, 1 + sq * .5, 1 - sq):
            for i, q in enumerate((.42, .2, 0)): leaf(c, -78, -52, 92, 17, pi - q - .1 + .06 * sin(t * 5), shade(W, .82 + .09 * i), False)     # tail
            def wing(side, ang):
                with at(c, side * 98, -128, 1, 0, side):
                    c.rotate(pi / 2 - ang)
                    blob(c, [(-14, -26), (50, -34), (112, -16), (132, 6), (104, 26), (50, 34), (-10, 26)], W)
                    for i in range(3): blob(c, [(58 + i * 22, 6 + 4 * i), (96 + i * 16, -2 + 5 * i), (112 + i * 9, 12 + 5 * i), (84 + i * 12, 26)], shade(W, 1.13 - .08 * i))
                    ell(c, 18, -4, 30, 20, shade(W, 1.12))
                    if hand and side == hand[0]: c.save(); c.translate(126, 6); hand[1](c); c.restore()
            if wl < 1.3: wing(-1, wl)
            if wr < 1.3: wing(1, wr)
            blob(c, [(0, -262), (74, -240), (112, -170), (116, -88), (78, -18), (0, 4), (-78, -18), (-116, -88), (-112, -170), (-74, -240)], B)           # body
            c.save(); blob(c, [(0, -262), (74, -240), (112, -170), (116, -88), (78, -18), (0, 4), (-78, -18), (-116, -88), (-112, -170), (-74, -240)]); c.clip()
            ell(c, 128, -40, 76, 150, BD, .35); ell(c, 0, -78, 92, 76, CH); ell(c, 0, -34, 74, 66, BE)
            for i in range(5): c.new_sub_path(); c.arc(-32 + i % 3 * 32 + (16 if i > 2 else 0), -40 + (22 if i > 2 else 0), 8, .2 * pi, .8 * pi); c.set_line_width(4); setc(c, '#EBC79A'); c.stroke()
            c.restore()
            sw = .16 * sin(t * 3.1) + .35 * lean                                              # sprout
            with at(c, 4, -256, 1, sw): stroke(c, [(0, 6), (-3, -22), (4, -44)], 8, '#5C9E31'); leaf(c, 3, -42, 74, 23, -.55 + .1 * sin(t * 4), '#7CC142'); leaf(c, 3, -40, 62, 20, pi + .5 - .1 * sin(t * 4), '#96D35C')
            ell(c, -62, -150, 21, 14, '#FF7070', .5); ell(c, 78, -150, 21, 14, '#FF7070', .5)
            eye(c, -34, -182, 17, t, 1, look, eyes); eye(c, 52, -182, 17, t, 1, look, eyes)
            m = clamp(mouth); poly(c, [(-16, -158), (9, -170), (36, -158), (10, -140 + 26 * m)], '#8C2F39') if m > .05 else None
            if m > .15: ell(c, 10, -146 + 14 * m, 9, 6 * m, '#FF8A8A')
            blob(c, [(-20, -160), (9, -178), (42, -160), (14, -146 - 4 * m)], '#FBB62F')
            if m > .05: blob(c, [(-12, -152 + 10 * m), (10, -148 + 24 * m), (32, -152 + 10 * m), (10, -132 + 26 * m)], '#F09A1C')
            else: stroke(c, [(-12, -157), (10, -151), (34, -157)], 3.5, '#D98A1B')
            if wl >= 1.3: wing(-1, wl)
            if wr >= 1.3: wing(1, wr)
            if hat: hat(c, 4, -252)

def crown(c, x, y, s=1.):
    with at(c, x, y, s):
        poly(c, [(-52, 0), (-62, -56), (-30, -28), (0, -72), (30, -28), (62, -56), (52, 0)], '#FFC933'); rr(c, -54, -12, 108, 18, 8, '#F2A51E')
        for q, k in ((-62, -58), (0, -74), (62, -58)): ell(c, q, k, 9, 9, '#FF6B6B')
        for q in (-30, 0, 30): ell(c, q, -3, 6, 6, '#5CC8F2')

# ---------------------------------------------------------------- props.  signature: f(c, p, t, W, R)
# p: seconds since the line began, t: song time, W(word, default): when that word is sung (same clock as p), R: robin-head position in prop units
G = 165      # prop ground line
def A_apple(c, p, t, W, R):
    q = p + .12; y = -430 * (1 - min(1, (q / .42) ** 2)) if q < .42 else hop((q - .42) / .36, 60) if q < .78 else hop((q - .78) / .24, 18)
    sq = .16 * max(0, 1 - abs(q - .44) / .1) + .05 * sin(t * 6)
    shadow(c, 0, G, 120)
    with at(c, 0, G + y, 1.12, .05 * sin(t * 3), 1 + sq, 1 - sq):
        blob(c, [(0, -214), (62, -236), (124, -188), (124, -96), (74, -8), (0, -12), (-74, -8), (-124, -96), (-124, -188), (-62, -236)], '#E8413C')
        c.save(); blob(c, [(0, -214), (62, -236), (124, -188), (124, -96), (74, -8), (0, -12), (-74, -8), (-124, -96), (-124, -188), (-62, -236)]); c.clip(); ell(c, 120, -60, 70, 150, '#B92A33', .45); c.restore()
        ell(c, -72, -178, 20, 32, '#FFFFFF', .75, .5); stroke(c, [(0, -208), (4, -240), (18, -262)], 13, '#7A4A2B'); leaf(c, 8, -238, 80, 24, -.35 + .1 * sin(t * 5), '#6DBB3C'); face(c, 0, -112, 1.35, t, 2, gap=34)
    k = p - W('shiny', .9)
    if 0 < k < 1.6:
        for i in range(6): a = i * pi / 3 + k; r = 190 + 40 * k; sparkle(c, cos(a) * r, 10 + sin(a) * r * .8, 34 * sin(clamp(k / 1.6) * pi) * (1 + .3 * sin(t * 9 + i)))
def butterfly(c, t, s=1., c1='#8E6BE8', c2='#FFB84D'):
    f = .35 + .65 * abs(sin(t * 8))
    for d in (-1, 1):
        with at(c, 0, 0, s, 0, d * f): blob(c, [(4, -10), (60, -104), (138, -98), (132, -20), (60, 6)], c1); blob(c, [(4, 2), (74, 10), (108, 58), (70, 98), (20, 60)], shade(c1, 1.18)); ell(c, 92, -62, 24, 24, c2); ell(c, 66, 50, 16, 16, '#FFE08A')
    rr(c, -11 * s, -58 * s, 22 * s, 122 * s, 11 * s, '#4A3558'); ell(c, 0, -66 * s, 22 * s, 21 * s, '#4A3558')
    for d in (-1, 1): stroke(c, [(6 * d * s, -82 * s), (20 * d * s, -112 * s), (36 * d * s, -118 * s)], 5 * s, '#4A3558'); ell(c, 8 * d * s, -68 * s, 5 * s, 6 * s, '#FFFFFF')
def B_butterfly(c, p, t, W, R):
    k = smooth((p - W('over', 1.6) + .3) / .9); x = lerp(120 * sin(p * 2.2), R[0] + 20 * sin(t * 2), k); y = lerp(-30 + 70 * sin(p * 4.1), R[1] - 105 + 12 * sin(t * 4), k)
    with at(c, x, y, lerp(1.25, .8, k), .2 * sin(p * 3)): butterfly(c, t)
def C_carrot(c, p, t, W, R):
    up = pop((p - .05) / .7); n = int(clamp((p - W('crunchy', 1.7)) / .28, 0, 3)); ell(c, 0, G + 6, 150, 30, '#7A4B2E')
    with at(c, 0, lerp(150, -60, up) + 8 * sin(t * 5), 1.15, .12 * sin(t * 4) + (1 - up) * .4):
        for a in (-2.1, -1.8, -1.35, -1.0): leaf(c, 0, -100, 112, 17, a + .08 * sin(t * 6 + a), '#5FB346')
        c.push_group(); blob(c, [(-66, -88), (0, -112), (66, -88), (52, 20), (4, 178), (-46, 20)], '#FF8A34'); c.save(); blob(c, [(-66, -88), (0, -112), (66, -88), (52, 20), (4, 178), (-46, 20)]); c.clip(); ell(c, 70, 20, 40, 150, '#E06B1C', .5); c.restore()
        for yy, d in ((-30, -1), (30, 1), (76, -1)): stroke(c, [(d * 44, yy), (d * 14, yy + 5)], 6, '#E06B1C')
        c.set_operator(cairo.OPERATOR_CLEAR)
        for i in range(n): ell(c, 34 - 22 * i, 160 - 40 * i, 44, 40, '#000000')
        c.set_operator(cairo.OPERATOR_OVER); c.pop_group_to_source(); c.paint(); face(c, 0, -48, 1.05, t, 3, gap=24, mode='happy' if n else 'open')
    k = p - W('crunchy', 1.7)
    if 0 < k < 1.3:
        for i in range(9): a = i * .7; ell(c, cos(a) * 190 * k + 20, 90 + sin(a) * 90 * k + 190 * k * k, 9, 7, '#FFA45C', 1 - k / 1.3)
    k = p - W('sweet', 2.6)
    if k > 0: [heart(c, -110 + 110 * i, -150 - 70 * k - 20 * (i % 2), 1.3 * pop(k * 2 - .2 * i), '#FF7F9A', clamp(1.6 - k)) for i in range(3)]
def D_duck(c, p, t, W, R, sc=1.1):
    st = t * 8; two = p - W('two', 2.); x = 90 * sin(p * 1.5) if two < 0 else 0; shadow(c, x, G, 120)
    with at(c, x, G, sc, .07 * sin(st)):
        for i, (q, d) in enumerate(((-26, 0), (34, pi))):
            f = max(0, sin(st + d)) * 26 if two < 0 else 30 * abs(sin(clamp(two / .5 - i) * pi)); k = 1 + (.35 * sin(clamp(two / .5 - i) * pi) if two > 0 else 0)
            stroke(c, [(q, -50), (q, -12 - f)], 12, '#F28C28');
            with at(c, q + 8, -4 - f, k): blob(c, [(-26, 0), (0, -16), (40, -4), (34, 8), (-22, 8)], '#FF9A33')
        blob(c, [(-140, -140), (-96, -122), (-30, -150), (60, -140), (106, -90), (70, -36), (-20, -26), (-96, -60)], '#FFFFFF'); blob(c, [(-70, -112), (10, -122), (44, -84), (0, -56), (-66, -70)], '#DDEBF2')
        blob(c, [(34, -120), (30, -200), (70, -252), (126, -232), (128, -170), (100, -110)], '#FFFFFF'); blob(c, [(112, -206), (180, -196), (184, -178), (116, -172)], '#FFB02E'); stroke(c, [(118, -188), (178, -186)], 4, '#E08A12')
        eye(c, 92, -210, 11, t, 4); ell(c, 78, -182, 13, 8, '#FF9A9A', .5)
    if two > 0:
        for i, q in enumerate((-26, 34)): k = pop((two - .5 * i) * 2.4); text(c, str(i + 1), x + q * sc + 8, G + 66, 62 * k, '#FFFFFF', outline='#E8413C', ow=9) if k > .05 else None
def E_egg(c, p, t, W, R):
    k = smooth((p - W('smooth', 1.5)) / 1.5); x = 0; ro = .16 * sin(t * 4) * (1 - sin(k * pi)) + 2 * pi * k; x = 70 * sin(k * 2 * pi); shadow(c, x, G, 105)
    with at(c, x, G - 125 * pop(p / .5), 1.12 * pop(p / .5), ro):
        P = [(0, -146), (72, -92), (100, 14), (66, 96), (0, 116), (-66, 96), (-100, 14), (-72, -92)]; blob(c, P, '#FFF3DF'); c.save(); blob(c, P); c.clip(); ell(c, 92, 40, 66, 130, '#EBCFA8', .6)
        for i, (a, b) in enumerate(((-60, -50), (50, -84), (68, 0), (-74, 50), (-20, -108), (36, 88))): ell(c, a, b, 11, 9, ('#7CC7E8', '#FFB3C7', '#FFD166')[i % 3])
        c.restore(); ell(c, -42, -82, 14, 26, '#FFFFFF', .9, .5); face(c, 0, -4, 1.25, t, 5)
def frog(c, t, leap=0., mouth=0.):
    for d in (-1, 1):
        with at(c, 0, 0, 1, 0, d): blob(c, [(60, -70), (118, -70 + 40 * leap), (112 - 20 * leap, -12 + 70 * leap), (60, -20)], '#4FA83D'); blob(c, [(76, -14 + 78 * leap), (150, -10 + 92 * leap), (146, 4 + 92 * leap), (70, 4 + 78 * leap)], '#66C24E')
    blob(c, [(0, -176), (88, -146), (110, -76), (74, -8), (0, 0), (-74, -8), (-110, -76), (-88, -146)], '#66C24E'); ell(c, 0, -48, 72, 46, '#D8F0A8')
    for d in (-1, 1): ell(c, d * 54, -176, 38, 38, '#66C24E'); ell(c, d * 54, -178, 26, 27, '#FFFFFF'); eye(c, d * 52, -176, 15, t, 6); ell(c, d * 78, -112, 17, 10, '#FF8A8A', .55); stroke(c, [(d * 48, -40), (d * 56, -4)], 20, '#4FA83D')
    if mouth > .1: ell(c, 0, -112, 34, 8 + 20 * mouth, '#8C2F39')
    else: c.new_sub_path(); c.arc(0, -138, 40, .2 * pi, .8 * pi); c.set_line_width(6); c.set_line_cap(cairo.LINE_CAP_ROUND); setc(c, '#2E6B26'); c.stroke()
def F_frog(c, p, t, W, R):
    j = W('jumps', 1.5); q = p - j; h = 0
    if q > 0: n = q / .62; h = -hop(n % 1, 230 if n < 3 else 0) if n < 3 else 0
    blob(c, [(-190, G + 4), (0, G - 22), (190, G + 4), (0, G + 34)], '#3F9A55'); shadow(c, 0, G, 100 - h * .2)
    sq = .1 * sin(t * 7) if h < 4 else -.12
    with at(c, 0, G - h, 1.08, 0, 1 + sq * .6, 1 - sq * .6): frog(c, t, clamp(h / 120), .7 if h > 60 else 0)
def G_grapes(c, p, t, W, R):
    a = W('count', 1.7); b = max(a + 1.2, W('all', 2.8) + .25); P = [(-78, -60), (0, -66), (78, -60), (-40, 22), (40, 22)]
    with at(c, 0, 10, 1.22 * pop(p / .5), .05 * sin(t * 3)):
        stroke(c, [(0, -110), (6, -160), (30, -184)], 14, '#7A5A2B'); leaf(c, 6, -140, 104, 40, pi + .3, '#6DBB3C'); ell(c, 0, 98, 46, 46, '#6C3FA0')
        for i, (x, y) in enumerate(P):
            k = clamp((p - a - i * (b - a) / 5) * 5); s = 1 + .22 * sin(k * pi); ell(c, x, y, 48 * s, 48 * s, '#8E57C9' if k < .5 else '#B07BEA'); ell(c, x - 16, y - 18, 11, 14, '#FFFFFF', .55, .5)
            if k > .4: text(c, str(i + 1), x + 2, y + 19, 58 * s, '#FFFFFF')
            elif i in (0, 2): pass
        face(c, 0, 88, .8, t, 7, gap=20)
def hen(c, t, peck=0., flap=0.):
    for q in (-20, 22): stroke(c, [(q, -44), (q, -6)], 9, '#F28C28'); stroke(c, [(q - 14, 0), (q, -8), (q + 18, 0)], 8, '#F28C28')
    for i in range(4): leaf(c, -78, -100, 96, 22, pi + .75 - i * .34 + .05 * sin(t * 5), ('#C8553D', '#E07A5F', '#F2A65A', '#C8553D')[i], False)
    blob(c, [(-104, -120), (-30, -104), (40, -150), (100, -110), (84, -52), (20, -28), (-60, -44)], '#E9956B')
    with at(c, 62, -110, 1, peck * 1.25):
        for i, q in enumerate((-14, 8, 30)): ell(c, q, -132 + abs(i - 1) * 9, 16, 21, '#E8413C')
        blob(c, [(-40, 10), (-34, -80), (0, -122), (48, -108), (54, -52), (34, 14)], '#F0A67F'); blob(c, [(48, -86), (92, -72), (50, -58)], '#FFB02E'); ell(c, 52, -42, 11, 18, '#E8413C'); eye(c, 22, -82, 10, t, 8); ell(c, 8, -58, 12, 7, '#FF7F7F', .5)
    with at(c, -20, -106, 1, -.2 - flap * 1.1): blob(c, [(0, -10), (-70, -14), (-96, 14), (-50, 40), (0, 30)], '#C9764F')
def H_hen(c, p, t, W, R):
    g = W('garden', 1.8); k = max(0, sin((p - .6) * 7)) if p < g else 0; fl = abs(sin((p - g) * 14)) if g < p < g + 1.3 else 0; h = 30 * fl; shadow(c, 0, G, 120)
    for i in range(6): ell(c, 90 + i * 22, G - 2 + (i % 3) * 8, 5, 3, '#F6D365')
    with at(c, -10, G - h, 1.22 * pop(p / .45)): hen(c, t, k, fl)
def I_icecream(c, p, t, W, R):
    S = (('#FF9EBB', 0), ('#FFF0C9', .32), ('#8FD9C4', .64));
    with at(c, 0, 0, 1.15, .06 * sin(t * 3)):
        poly(c, [(-70, 10), (70, 10), (0, 176)], '#E0A050'); c.save(); poly(c, [(-70, 10), (70, 10), (0, 176)]); c.clip()
        for i in range(-4, 5): stroke(c, [(i * 28 - 60, 0), (i * 28 + 60, 180)], 4, '#C07F34', .8, False); stroke(c, [(i * 28 + 60, 0), (i * 28 - 60, 180)], 4, '#C07F34', .8, False)
        c.restore()
        for i, (col, d) in enumerate(S):
            k = clamp((p - d) / .3); y = lerp(-420, 0, k * k) - 14 - i * 74; s = 1 + .12 * sin(clamp((p - d - .3) / .3) * pi)
            if k > 0: ell(c, 0, y, (78 - i * 9) * s, (62 - i * 5) / s, col); [ell(c, -48 + 32 * q, y + 40, 17, 14, col) for q in range(4)] if i == 0 else None; ell(c, -28, y - 22, 13, 9, '#FFFFFF', .7, -.5)
        if p > 1.: ell(c, 0, -232 + 8 * sin(t * 4), 19, 19, '#E8413C')
        if p > .4: face(c, 0, -18, 1.02, t, 9, mode='happy' if p > W('yum', 2.6) else 'open')
    k = p - W('cold', 1.8)
    if k > 0:
        for i in range(5): a = i * 1.26 + k * .6; star(c, cos(a) * 200, -30 + sin(a) * 180, 18, '#FFFFFF', k, clamp(2 - k), 6, .35)
def J_jam(c, p, t, W, R):
    shadow(c, 0, G, 110)
    with at(c, 0, G, 1.18 * pop(p / .45), .04 * sin(t * 5)):
        rr(c, -92, -196, 184, 196, 40, '#FFFFFF', .55); rr(c, -80, -164, 160, 152, 30, '#D7263D'); [ell(c, q, z, 12, 10, '#F2545B') for q, z in ((-50, -140), (52, -130), (40, -36), (-58, -40))]
        rr(c, -62, -122, 124, 84, 18, '#FFF6E0'); face(c, 0, -88, 1., t, 10, gap=26); ell(c, -66, -150, 8, 26, '#FFFFFF', .6)
        k = smooth((p - .5) * 2.5)
        with at(c, 60 * k, -204 - 74 * k, 1, .5 * k): rr(c, -88, -26, 176, 34, 12, '#F2B632'); [rr(c, -76 + 30 * i, -26, 6, 34, 3, '#D9981C') for i in range(6)]
def jam_hand(c): blob(c, [(-16, -18), (12, -22), (26, 0), (10, 22), (-14, 16)], '#D7263D'); ell(c, 2, -6, 5, 5, '#FF8A8A')
def K_kite(c, p, t, W, R):
    k = smooth(p / max(1.4, W('way', 1.7) + .6)); x = lerp(-60, 60, k) + 40 * sin(t * 1.7); y = lerp(120, -110, k) + 22 * sin(t * 2.6); a = .25 + .15 * sin(t * 2)
    stroke(c, [(R[0] + 190, R[1] + 110), (lerp(R[0] + 190, x, .5), max(y, R[1]) + 110), (x - 20, y + 80)], 4, '#FFFFFF')
    with at(c, x, y, 1.15, a):
        Q = [(0, -150), (104, -20), (0, 140), (-104, -20)]
        for i, col in enumerate(('#FF6B6B', '#FFD166', '#4DB6E8', '#7CC142')): poly(c, [(0, -20), Q[i], Q[(i + 1) % 4]], col)
        face(c, 0, -22, 1., t, 11, mode='happy'); T = [(0, 140 + i * 36) for i in range(5)]; T = [(xx + 16 * sin(t * 6 - i), yy) for i, (xx, yy) in enumerate(T)]; stroke(c, T, 5, '#FFFFFF')
        for i in (1, 2, 3): xx, yy = T[i]; poly(c, [(xx, yy), (xx - 26, yy - 14), (xx - 26, yy + 14)], ('#FF6B6B', '#FFD166', '#4DB6E8')[i - 1]); poly(c, [(xx, yy), (xx + 26, yy - 14), (xx + 26, yy + 14)], ('#FF6B6B', '#FFD166', '#4DB6E8')[i - 1])
def L_ladybug(c, p, t, W, R):
    l = W('learning', 1.9); k = smooth((p - l) / .4); u = smooth((p - l - .2) / 1.4); x = 60 * sin(p * 1.4) * (1 - k) + 50 * sin(t * 3) * u; y = -170 * u + 26 * sin(t * 5) * u
    blob(c, [(-220, G + 10), (-60, G - 26), (150, G - 20), (240, G + 14), (100, G + 42), (-120, G + 40)], '#5FB346'); shadow(c, x, G, 90 * (1 - .4 * u))
    with at(c, x, G - 84 + y, 1.15, .1 * sin(t * 6)):
        if k > 0: [ell(c, d * 118, -14 + 10 * sin(t * 40), 74 * k, 30, '#FFFFFF', .7, d * -.4) for d in (-1, 1)]
        for i in range(3): [stroke(c, [(d * 60, -20 + 34 * i), (d * 108, -6 + 36 * i + 6 * sin(t * 12 + i))], 9, '#2B2420') for d in (-1, 1)] if u < .1 else None
        ell(c, 0, -84, 58, 46, '#2B2420'); [stroke(c, [(d * 16, -120), (d * 30, -156), (d * 50, -158)], 6, '#2B2420') for d in (-1, 1)]; [ell(c, d * 22, -92, 15, 17, '#FFFFFF') for d in (-1, 1)]; [ell(c, d * 22 + 2, -90, 8, 10, '#2B2420') for d in (-1, 1)]; c.new_sub_path(); c.arc(0, -74, 14, .15 * pi, .85 * pi); c.set_line_width(5); setc(c, '#FFFFFF'); c.stroke()
        for d in (-1, 1):
            with at(c, 0, -54, 1, d * -.55 * k, d): blob(c, [(0, 0), (70, 8), (106, 66), (84, 128), (0, 142)], '#E8413C'); [ell(c, a, b, r, r, '#2B2420') for a, b, r in ((40, 40, 15), (72, 78, 13), (30, 100, 15))]
def moon(c, t, s=1.):
    with at(c, 0, 0, s):
        for i in range(3): ell(c, 0, 0, 190 + 26 * i + 5 * sin(t * 2), 190 + 26 * i + 5 * sin(t * 2), '#FFF1B8', .10)
        ell(c, 0, 0, 158, 158, '#FFE48A'); [ell(c, a, b, r, r, '#F5CF62', .8) for a, b, r in ((-86, -66, 25), (88, -80, 18), (98, 52, 26), (-70, 94, 19))]; face(c, 0, -4, 1.9, t, 12, gap=32)
def M_moon(c, p, t, W, R):
    with at(c, 0, lerp(330, -20, smooth(p / 1.)), 1 + .14 * smooth((p - W('big', 1.6)) * 3) + .02 * sin(t * 3)): moon(c, t, 1.05)
def N_nest(c, p, t, W, R):
    b = 5 * sin(t * 2.2); stroke(c, [(-260, 120), (0, 104), (270, 132)], 34, '#6B4630'); leaf(c, 190, 118, 80, 24, -.6, '#4E9A4A'); leaf(c, -210, 112, 70, 22, -2.4, '#4E9A4A')
    with at(c, 0, 60, 1.2 * pop(p / .5)):
        for i, (x, col) in enumerate(((-70, '#FFD166'), (0, '#FFB3A0'), (70, '#9ED8F0'))): ell(c, x, -52 + b * (1 if i % 2 else -1), 48, 50, col); eye(c, x - 16, -62 + b, 7, t, 0, mode='closed'); eye(c, x + 16, -62 + b, 7, t, 0, mode='closed'); poly(c, [(x - 9, -50 + b), (x + 9, -50 + b), (x, -38 + b)], '#F28C28')
        blob(c, [(-140, -30), (0, -14), (140, -30), (104, 58), (0, 78), (-104, 58)], '#A9743F'); [stroke(c, [(-126 + 20 * i, -20 + 6 * (i % 3)), (-60 + 17 * i, 50 - 8 * (i % 4))], 5, ('#C99255', '#8A5A2C')[i % 2]) for i in range(9)]
    for i in range(3): k = (t * .45 + i / 3) % 1; text(c, 'z', 90 + 70 * k + 14 * sin(k * 9), -70 - 170 * k, 34 + 44 * k, '#FFFFFF', a=sin(k * pi))
def O_owl(c, p, t, W, R):
    h = [W('hoo', 2.4), W('hoo', 2.4) + .55]; on = max([sin(clamp((p - q) / .45) * pi) for q in h]); stroke(c, [(-250, 150), (0, 158), (260, 146)], 32, '#6B4630')
    for q in h:
        k = p - q
        if 0 < k < 1.: [(c.new_sub_path(), c.arc(0, -10, 130 + 150 * k + 34 * j, 0, 2 * pi), c.set_line_width(9), setc(c, '#FFE48A', (1 - k) * .5), c.stroke()) for j in range(2)]
    with at(c, 0, 146, 1.16 * pop(p / .45), .08 * sin(t * 3), 1 + .08 * on, 1 - .04 * on):
        for d in (-1, 1): blob(c, [(d * 84, -190), (d * (150 + 40 * on), -130), (d * (134 + 34 * on), -50), (d * 80, -40)], '#7B5138'); poly(c, [(d * 40, -262), (d * 100, -300), (d * 96, -222)], '#8F6145')
        blob(c, [(0, -272), (98, -240), (118, -130), (84, -20), (0, 0), (-84, -20), (-118, -130), (-98, -240)], '#8F6145'); ell(c, 0, -80, 76, 74, '#F2DDBB'); [stroke(c, [(q - 12, z), (q, z + 9), (q + 12, z)], 5, '#C9A070') for q, z in ((-34, -96), (0, -96), (34, -96), (-18, -66), (18, -66))]
        for d in (-1, 1): ell(c, d * 46, -190, 48, 48, '#FFF6E0'); ell(c, d * 46, -190, 30, 30, '#FFC933'); eye(c, d * 46, -190, 20, t, 13)
        poly(c, [(-15, -168), (15, -168), (0, -138 + 12 * on)], '#F28C28'); [ell(c, q, 0, 17, 10, '#F28C28') for q in (-34, 34)]
def pumpkin(c, t, seed=0):
    for x, rx, col in ((-82, 58, '#EE7A22'), (82, 58, '#E06E18'), (-42, 62, '#F98B33'), (42, 62, '#F28228'), (0, 58, '#FF9A40')): ell(c, x, -84, rx, 84, col)
    stroke(c, [(0, -160), (4, -186), (22, -204)], 17, '#5C8A3A'); leaf(c, 6, -170, 74, 22, .1, '#6DBB3C'); face(c, 0, -92, 1.35, t, seed)
def P_pumpkin(c, p, t, W, R):
    w = W('two', 2.5)
    for x, d, s in ((-118 if p > w - .35 else lerp(-118, 0, smooth((w - .35 - p) * 4)), 0, 1.), (140, w - .3, .82)):
        q = p - d
        if q > 0: y = -460 * (1 - min(1, (q / .35) ** 2)) if q < .35 else hop((q - .35) / .3, 40); shadow(c, x, G, 130 * s);
        if q > 0:
            with at(c, x, G + y, s, 0, 1 + .1 * max(0, 1 - abs(q - .38) / .1)): pumpkin(c, t, x)
    if p > w: k = pop((p - w) * 2.5); text(c, '2', 20, -110, 170 * k, '#FFFFFF', outline='#E8413C', ow=14)
def Q_queen(c, p, t, W, R):
    cr = W('crown', 2.4) - .35; k = clamp((p - cr) / .35)
    with at(c, 0, 26 + 16 * sin(t * 4), 1.12 * pop(p / .5), .06 * sin(t * 3)):
        for d in (-1, 1): ell(c, d * 104, -70, 84, 42 + 14 * sin(t * 36), '#FFFFFF', .72, d * -.5)
        poly(c, [(-16, 140), (16, 140), (0, 172)], '#4A3524'); B = [(0, -34), (84, 0), (92, 74), (44, 138), (0, 150), (-44, 138), (-92, 74), (-84, 0)]; blob(c, B, '#FFC933'); c.save(); blob(c, B); c.clip(); [rr(c, -110, q, 220, 26, 6, '#4A3524') for q in (22, 74, 122)]; c.restore()
        poly(c, [(-88, 0), (88, 0), (120, 40), (60, 30), (0, 52), (-60, 30), (-120, 40)], '#D7263D'); ell(c, 0, -84, 88, 80, '#FFD75A'); [stroke(c, [(d * 40, -146), (d * 66, -182)], 7, '#4A3524') for d in (-1, 1)]; [ell(c, d * 68, -186, 11, 11, '#4A3524') for d in (-1, 1)]; face(c, 0, -86, 1.5, t, 14, mode='happy' if k >= 1 else 'open')
        if k > 0: crown(c, 0, lerp(-420, -146, k * k), 1.05)
    q = p - cr - .35
    if q > 0: [sparkle(c, cos(i * pi / 4 + q) * 190, -110 + sin(i * pi / 4 + q) * 130, 28 * abs(sin(t * 5 + i)), '#FFF1A8') for i in range(8)]
def drop(c, x, y, s, col='#49B4EC', t=0, f=True):
    with at(c, x, y, s): c.move_to(0, -62); c.curve_to(18, -26, 40, -8, 40, 18); c.curve_to(40, 66, -40, 66, -40, 18); c.curve_to(-40, -8, -18, -26, 0, -62); setc(c, col); c.fill(); ell(c, -17, 16, 7, 13, '#FFFFFF', .7, .3); face(c, 4, 14, .62, t, x, gap=18) if f else None
def cloudshape(c, x, y, s, col, a=1.):
    with at(c, x, y, s): [ell(c, q, z, r, r * .84, col, 1) for q, z, r in ((-84, 8, 52), (-34, -26, 66), (38, -20, 60), (92, 10, 48))]; rr(c, -130, 4, 266, 50, 25, col)
def R_rain(c, p, t, W, R):
    with at(c, 0, -120, 1.35 * pop(p / .5), 0, 1 + .02 * sin(t * 4)): cloudshape(c, 0, 0, 1, '#B9CBDD'); face(c, 0, 0, 1.1, t, 15)
    f = W('falling', 1.7)
    for i in range(7):
        k = ((t * .85 + i * .37) % 1); x = -190 + i * 63; y = -50 + 250 * k * k; drop(c, x, min(y, 170), (.62 if p > f - .3 else .4) * smooth(p * 2), t=t) if k < .93 else [ell(c, x + d * 26 * (k - .9) * 12, 178 - 10, 7, 7, '#49B4EC', .8) for d in (-1, 1)]
def sunny(c, t, s=1., mode='open'):
    with at(c, 0, 0, s):
        for i in range(3): ell(c, 0, 0, 200 + 34 * i, 200 + 34 * i, '#FFE27A', .13)
        for i in range(12):
            with at(c, 0, 0, 1, i * pi / 6 + t * .35): L = 208 + 16 * sin(t * 5 + i * 2); poly(c, [(-24, -140), (24, -140), (0, -L)], '#FFB52E' if i % 2 else '#FFCB3D')
        ell(c, 0, 0, 142, 142, '#FFD84A'); ell(c, -50, -70, 24, 15, '#FFFFFF', .5, -.6); face(c, 0, -6, 1.9, t, 16, gap=30, mode=mode)
def S_sun(c, p, t, W, R): w = W('warms', 1.8); sunny_y = lerp(320, -20, pop(p / .8)); c.save(); c.translate(0, sunny_y); sunny(c, t, 1.02 + .12 * smooth((p - w) * 2), 'happy' if p > w else 'open'); c.restore()
def turtle(c, t, sp=8.):
    for q, d in ((-70, 0), (-20, pi), (40, 0), (84, pi)): a = .5 * sin(t * sp + d); stroke(c, [(q, -40), (q + 26 * sin(a), -8)], 32, '#8CCB5E')
    stroke(c, [(-120, -46), (-156, -34)], 15, '#8CCB5E'); blob(c, [(96, -50), (124, -140), (176, -156), (212, -116), (190, -76), (130, -44)], '#A3DB74'); eye(c, 172, -122, 11, t, 17); ell(c, 156, -98, 12, 7, '#FF8A8A', .5); c.new_sub_path(); c.arc(184, -104, 13, .1 * pi, .7 * pi); c.set_line_width(4); setc(c, '#2B2420'); c.stroke()
    blob(c, [(-134, -44), (-104, -134), (0, -180), (100, -134), (128, -44), (0, -26)], '#2F8F5B'); [blob(c, [(x - r, y), (x, y - r), (x + r, y), (x, y + r)], '#5CBF7F') for x, y, r in ((0, -112, 34), (-70, -84, 24), (68, -84, 24), (-24, -60, 16), (30, -60, 16))]
def T_turtle(c, p, t, W, R):
    w = W('won', 2.); k = clamp(p / w); x = lerp(-250, 40, k) if p < w else 40 + 20 * sin(t * 4); fin = p >= w
    for d in (-1, 1): stroke(c, [(130, G - 6 if d > 0 else G - 60), (130, -190)], 12, '#FFFFFF')
    for i in range(7): [rr(c, 60 + i * 24, -210 + j * 24, 24, 24, 0, '#FFFFFF' if (i + j) % 2 else '#2B2420') for j in range(3)]
    if not fin: stroke(c, [(130, G - 110), (230, G - 104)], 12, '#E8413C')
    shadow(c, x, G, 130)
    with at(c, x, G - (28 * abs(sin(t * 6)) if fin else 0), .98, -.12 * sin(t * 6) if fin else 0): turtle(c, t, 16 if not fin else 6)
    if fin: confetti(c, p - w, 24)
def confetti(c, k, n=30, w=330):
    R = random.Random(5); C = ('#FF6B6B', '#FFD166', '#4DB6E8', '#7CC142', '#B07BEA')
    for i in range(n):
        x = R.uniform(-w, w); v = R.uniform(120, 240); y = -290 + v * k + 30 * k * k; a = clamp(2.6 - k)
        with at(c, x + 20 * sin(k * 5 + i), y, 1, k * 6 + i, 1, abs(cos(k * 7 + i)) + .15): rr(c, -11, -7, 22, 14, 3, C[i % 5], a)
def umbrella(c, t, k):
    stroke(c, [(0, -130), (0, 120)], 11, '#8A5A2C'); stroke(c, [(0, 120), (4, 152), (34, 150), (36, 128)], 13, '#8A5A2C'); w = lerp(34, 208, k); h = lerp(210, 132, k); C = ('#FF6B6B', '#FFD166', '#4DB6E8', '#7CC142')
    for i in range(4):
        a, b = -w + i * w / 2, -w + (i + 1) * w / 2; c.move_to(0, -150); c.curve_to(a * .75, -150, a, -150 + h * .5, a, -150 + h); c.curve_to(a + w * .12, -150 + h - 20 * k, b - w * .12, -150 + h - 20 * k, b, -150 + h); c.curve_to(b, -150 + h * .5, b * .75, -150, 0, -150); setc(c, C[i]); c.fill()
    ell(c, 0, -156, 10, 12, '#8A5A2C'); face(c, 0, -88, 1.05, t, 18, gap=30) if k > .8 else None
def U_umbrella(c, p, t, W, R):
    k = pop((p - W('open', 1.7)) / .6) if p > W('open', 1.7) else 0; q = smooth((p - W('wide', 2.4) + .2) * 2)
    with at(c, lerp(0, R[0] + 40, q), lerp(20, R[1] - 60, q), lerp(1.15, 1.1, q), .1 * sin(t * 3) + .35 * (1 - k)): umbrella(c, t, k)
def V_violin(c, p, t, W, R):
    with at(c, 0, 20, 1.12 * pop(p / .5), .5 + .06 * sin(t * 4)):
        B = [(0, -70), (66, -56), (74, -10), (50, 22), (90, 74), (70, 136), (0, 152), (-70, 136), (-90, 74), (-50, 22), (-74, -10), (-66, -56)]; blob(c, B, '#C0692F'); c.save(); blob(c, B); c.clip(); ell(c, 74, 60, 44, 150, '#95491C', .5); c.restore()
        rr(c, -14, -236, 28, 250, 10, '#4A2A1A'); ell(c, 0, -244, 22, 24, '#7A4322'); [ell(c, d * 27, -226 + 16 * i, 10, 6, '#4A2A1A') for d in (-1, 1) for i in (0, 1)]; [stroke(c, [(q, -220), (q, 92)], 2.2, '#FFF1D6', 1, False) for q in (-8, 0, 8)]; rr(c, -30, 86, 60, 13, 5, '#4A2A1A'); face(c, 0, 48, 1.15, t, 19, gap=40)
        with at(c, 60 * sin(t * 5.8), 4, 1, -1.35): stroke(c, [(0, -170), (0, 170)], 9, '#7A4322', 1, False); stroke(c, [(12, -160), (12, 160)], 4, '#FFFFFF', 1, False)
    m = p - W('music', 1.9)
    if m > -.2: [note(c, 90 + 150 * ((t * .5 + i / 5) % 1) * cos(-1.2 + i * .5), -60 - 190 * ((t * .5 + i / 5) % 1), 1.1, ('#FF6B6B', '#FFD166', '#4DB6E8', '#7CC142', '#B07BEA')[i], .2 * sin(t * 4 + i), sin(((t * .5 + i / 5) % 1) * pi)) for i in range(5)]
def W_whale(c, p, t, W, R):
    v = p - W('waves', 2.); a = .9 * abs(sin(v * 7)) if v > 0 else .1; y = lerp(260, 20, pop(p / .7)) + 12 * sin(t * 2.4)
    with at(c, 0, y, 1.2, .05 * sin(t * 2.4)):
        for i in range(5): k = (t * .9 + i / 5) % 1; ell(c, -30 + (i - 2) * 34 * k, -120 - 90 * sin(k * pi) , 11, 14, '#BDEBFF', sin(k * pi))
        stroke(c, [(120, 10), (176, -40), (182, -92)], 46, '#3C8FD0'); blob(c, [(182, -84), (128, -136), (150, -150), (184, -122), (220, -152), (240, -136)], '#3C8FD0')
        blob(c, [(-160, 8), (-140, -76), (-40, -114), (70, -80), (150, 0), (110, 78), (-20, 104), (-128, 80)], '#4DA8E8'); c.save(); blob(c, [(-160, 8), (-140, -76), (-40, -114), (70, -80), (150, 0), (110, 78), (-20, 104), (-128, 80)]); c.clip(); ell(c, -50, 104, 150, 72, '#E6F6FF'); [stroke(c, [(-150 + 30 * i, 62), (-140 + 30 * i, 120)], 4, '#BBDDEE') for i in range(7)]; c.restore()
        face(c, -84, -14, 1.35, t, 20, .7 if v > 0 else 0, gap=34)
        with at(c, 30, 40, 1, -a * 1.5): blob(c, [(-14, -14), (60, 6), (98, 44), (56, 52), (-6, 24)], '#3587C6')
def X_fox(c, p, t, W, R):
    g = smooth((p - W('tail', 2.) + .1) * 2.5); shadow(c, 0, G, 130)
    with at(c, -20, G, 1.14 * pop(p / .45)):
        with at(c, 70, -26, 1, .16 * sin(t * 5)):
            if g > 0: [blob(c, [(0, 0), (80, -30), (130, -110), (96, -196), (40, -140), (10, -60)], '#FFE27A', .16 * g) if i == 0 else ell(c, 80, -104, 76 + 26 * i + 6 * sin(t * 6), 112 + 24 * i, '#FFE27A', .17 * g) for i in range(4)]
            blob(c, [(0, 10), (84, -8), (142, -96), (100, -204), (50, -146), (14, -60)], '#F07C2E'); blob(c, [(142, -96), (100, -204), (50, -146), (84, -128), (100, -104)], '#FFF3E0'); [sparkle(c, 60 + 60 * cos(i * 1.5 + t), -120 + 80 * sin(i * 1.5 + t), 26 * g * abs(sin(t * 4 + i)), '#FFFBD6') for i in range(6)]
        blob(c, [(-64, 0), (-58, -90), (0, -132), (58, -90), (70, 0)], '#F07C2E'); ell(c, 0, -40, 38, 46, '#FFF3E0'); [ell(c, q, -4, 26, 14, '#5A3A2A') for q in (-32, 34)]
        for d in (-1, 1): poly(c, [(d * 24, -238), (d * 88, -290), (d * 92, -196)], '#F07C2E'); poly(c, [(d * 44, -240), (d * 78, -266), (d * 78, -214)], '#5A3A2A')
        blob(c, [(0, -254), (86, -222), (106, -168), (44, -118), (0, -100), (-44, -118), (-106, -168), (-86, -222)], '#F28A3C'); [blob(c, [(d * 100, -166), (d * 52, -176), (d * 6, -128), (0, -100), (d * 46, -118)], '#FFF3E0') for d in (-1, 1)]; [eye(c, d * 40, -190, 12, t, 21) for d in (-1, 1)]; ell(c, 0, -124, 15, 11, '#2B2420')
def Y_yoyo(c, p, t, W, R):
    a, b = W('to', 2.), W('fro', 2.7); k = abs(sin((p) * pi / max(.5, (b - a) if b - a > .3 else .6))); y = lerp(-110, 110, k); stroke(c, [(0, -330), (0, y)], 5, '#FFFFFF', 1, False)
    with at(c, 0, y, 1.1): ell(c, 0, 0, 98, 98, '#E8413C'); ell(c, 0, 0, 76, 76, '#FFD166')
    with at(c, 0, y, 1.1, p * 9): [ell(c, cos(i * pi / 3) * 87, sin(i * pi / 3) * 87, 9, 9, '#FFFFFF') for i in range(6)]
    face(c, 0, y - 6, 1.5, t, 22, .5 if k > .8 else 0)
    [stroke(c, [(d * 140, y - 40 + 30 * i), (d * 165, y - 40 + 30 * i)], 7, '#FFFFFF', .7 * (1 - abs(k * 2 - 1))) for d in (-1, 1) for i in range(3)]
def Z_zebra(c, p, t, W, R):
    w = W('way', 2.); q = p - w; h = abs(sin(q * 6)) * 70 if q > 0 else 12 * abs(sin(t * 7)); x = lerp(260, 0, smooth(p / .9)); shadow(c, x, G, 130)
    with at(c, x, G - h, 1.1, .05 * sin(t * 7), -1):
        for i, (z, d) in enumerate(((-74, 0), (-40, pi), (40, pi), (76, 0))): aa = (.35 * sin(t * 9 + d)) if q < 0 else (-.4 if i < 2 else .4) * clamp(h / 40); stroke(c, [(z, -90), (z + 60 * sin(aa), -14)], 27, '#FFFFFF' if i % 2 else '#E9EEF2'); stroke(c, [(z + 42 * sin(aa), -40), (z + 48 * sin(aa), -34)], 27, '#3A3A46'); stroke(c, [(z + 60 * sin(aa), -9), (z + 60 * sin(aa) + 4, -7)], 27, '#3A3A46')
        stroke(c, [(-108, -150), (-140, -120), (-136, -84)], 10, '#3A3A46'); B = [(-114, -130), (-60, -178), (40, -172), (100, -200), (128, -262), (172, -236), (148, -150), (104, -84), (0, -66), (-94, -80)]; blob(c, B, '#FFFFFF'); c.save(); blob(c, B); c.clip(); [stroke(c, [(-92 + 34 * i, -200), (-78 + 34 * i, -120), (-96 + 34 * i, -50)], 13, '#3A3A46') for i in range(6)]; [stroke(c, [(90, -236 + 34 * i), (160, -214 + 34 * i)], 11, '#3A3A46') for i in range(3)]; c.restore()
        [stroke(c, [(98 - 6 * i, -276 + 22 * i), (76 - 6 * i, -290 + 24 * i)], 17, '#3A3A46') for i in range(5)]; [leaf(c, 128 + 24 * k, -286, 46, 13, -1.9 + .3 * k, '#FFFFFF', False) for k in (0, 1)]
        blob(c, [(110, -290), (168, -296), (206, -250), (236, -214), (214, -186), (164, -196), (116, -226)], '#FFFFFF'); blob(c, [(206, -244), (240, -214), (214, -184), (190, -204)], '#5A5A66'); eye(c, 160, -258, 12, t, 23); ell(c, 158, -230, 13, 8, '#FF8A8A', .5); stroke(c, [(128, -286), (138, -262)], 10, '#3A3A46'); stroke(c, [(120, -262), (128, -238)], 10, '#3A3A46')
    if q > 0: confetti(c, q, 30)
PROPS = {k[0]: f for k, f in list(globals().items()) if len(k) > 2 and k[1] == '_' and k[0].isupper() and callable(f)}
