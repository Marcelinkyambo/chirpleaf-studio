"""Papercut garden backgrounds (static layers, painted once) and the light moving layer on top of each."""
import random, math
import numpy as np, cairocffi as cairo
from toon import *

def surf(W, H):
    a = np.zeros((H, W, 4), np.uint8); s = cairo.ImageSurface.create_for_data(memoryview(a).cast('B'), cairo.FORMAT_ARGB32, W, H, W * 4); return a, s, cairo.Context(s)
def grad(c, W, H, a, b, y1=1.):
    g = cairo.LinearGradient(0, 0, 0, H * y1); g.add_color_stop_rgb(0, *rgb(a)); g.add_color_stop_rgb(1, *rgb(b)); c.set_source(g); c.paint()
def hill(c, W, H, y, amp, col, seed, u):
    r = random.Random(seed); ph = r.uniform(0, 6); f = r.uniform(.8, 1.5)
    f_ = lambda x: y + amp * sin(ph + f * x / (900 * u)) + amp * .4 * sin(ph * 2 + 2.3 * f * x / (900 * u))
    def path(d): c.move_to(-20, H + 20); [c.line_to(x, f_(x) + d) for x in range(-20, W + 40, 16)]; c.line_to(W + 20, H + 20); c.close_path()
    for k in range(9, 0, -1): path(-2.2 * k * u); c.set_source_rgba(.04, .16, .14, .022); c.fill()
    path(0); setc(c, col); c.fill()
    c.save(); path(0); c.clip()
    for _ in range(int(W * (H - y) / (15000 * u * u))): x = r.uniform(0, W); yy = r.uniform(y - amp, H); stroke(c, [(x, yy), (x + r.uniform(-5, 5) * u, yy - r.uniform(8, 18) * u)], 3 * u, shade(col, r.choice((.9, 1.1))), .55, False)
    c.restore(); return f_
def tree(c, x, y, s, col='#5DAE4A', trunk='#8A5A35', fruit=None, seed=1):
    r = random.Random(seed)
    def d():
        with at(c, x, y, s):
            blob(c, [(-26, 6), (-18, -110), (-46, -190), (0, -170), (46, -196), (18, -110), (28, 6)], trunk)
            for i, (a, b, q) in enumerate(((-78, -210, 84), (78, -214, 82), (0, -180, 86), (-44, -290, 80), (50, -292, 80), (0, -340, 66))): ell(c, a, b, q, q * .92, shade(col, (.9, .94, 1., 1.04, 1.08, 1.14)[i]))
            if fruit: [ell(c, r.uniform(-120, 120), r.uniform(-340, -160), 15, 15, fruit) for _ in range(11)]
    paper(c, (x - 200 * s, y - 440 * s, 400 * s, 470 * s), d, 7 * s)
def pine(c, x, y, s, col): paper(c, (x - 140 * s, y - 380 * s, 280 * s, 400 * s), lambda: [rr(c, x - 12 * s, y - 50 * s, 24 * s, 56 * s, 4, '#8A5A35')] + [poly(c, [(x - (110 - 24 * i) * s, y - (40 + 80 * i) * s), (x + (110 - 24 * i) * s, y - (40 + 80 * i) * s), (x, y - (190 + 80 * i) * s)], shade(col, 1 + .07 * i)) for i in range(3)], 6 * s)
def bush(c, x, y, s, col, seed=0): paper(c, (x - 150 * s, y - 130 * s, 300 * s, 160 * s), lambda: [ell(c, x + a * s, y - b * s, q * s, q * .86 * s, shade(col, k)) for a, b, q, k in ((-78, 22, 56, .93), (74, 24, 58, .95), (0, 44, 72, 1.05))], 5 * s)
def flower(c, x, y, s, col, core='#FFD34E', n=6, rot=0, stem=60):
    if stem: stroke(c, [(x, y), (x + 3 * s, y + stem * s * .5), (x, y + stem * s)], 6 * s, '#4C9A45'); leaf(c, x, y + stem * s * .7, 32 * s, 9 * s, -.5, '#5FB34E', False)
    for i in range(n): ell(c, x + cos(rot + i * 2 * pi / n) * 19 * s, y + sin(rot + i * 2 * pi / n) * 19 * s, 15 * s, 12 * s, col, 1, rot + i * 2 * pi / n)
    ell(c, x, y, 13 * s, 13 * s, core)
def fence(c, x0, x1, y, s, col='#FFF6E3'):
    def d(): [rr(c, x0, y - q * s, x1 - x0, 15 * s, 5 * s, shade(col, .95)) for q in (96, 48)]; [(rr(c, x, y - 128 * s, 28 * s, 140 * s, 5 * s, col), poly(c, [(x, y - 124 * s), (x + 28 * s, y - 124 * s), (x + 14 * s, y - 146 * s)], col)) for x in np.arange(x0, x1 - 20 * s, 62 * s)]
    paper(c, (x0 - 9, y - 160 * s, x1 - x0 + 30, 200 * s), d, 5 * s)
def bunting(c, W, u, y=60):
    C = ('#FF6B6B', '#FFD166', '#4DB6E8', '#7CC142', '#B07BEA'); n = int(W / (92 * u)); f = lambda x: y * u + 58 * u * sin(pi * ((x / W * 2) % 1))
    stroke(c, [(W * i / 60, f(W * i / 60)) for i in range(61)], 5 * u, '#FFFFFF')
    for i in range(n): x = (i + .5) * W / n; poly(c, [(x - 32 * u, f(x)), (x + 32 * u, f(x)), (x, f(x) + 62 * u)], C[i % 5])
def night_sky(c, W, H, u, seed=3):
    r = random.Random(seed); [ell(c, r.uniform(0, W), r.uniform(0, H * .6), q, q, '#FFF6CF', r.uniform(.4, .95)) for q in [r.uniform(1.5, 4) * u for _ in range(120)]]

def paint(name, W, H):
    """returns the static background as a uint8 BGRA array"""
    a, s, c = surf(W, H); u = min(W, H) / 1080; P = H > W; g = H * (.60 if P else .715); r = random.Random(name)
    day = lambda x='#7FD0EE', y='#E3F7F1': grad(c, W, H, x, y, .8)
    def flowers(n, cols=('#FF8FA8', '#FFFFFF', '#FFC94D', '#C79BF2'), y0=.1): [flower(c, r.uniform(0, W), g + (H - g) * r.uniform(y0, .95), u * r.uniform(.5, .85), r.choice(cols), stem=34) for _ in range(n)]
    def base(c1='#A8DDB0', c2='#86CC84', c3='#6BBB62', amp=26): hill(c, W, H, g - 130 * u, 46 * u, c1, name + 'a', u); hill(c, W, H, g - 40 * u, amp * u, c2, name + 'b', u); hill(c, W, H, g + 60 * u, 14 * u, c3, name + 'c', u)
    if name == 'party': day('#8ED8F0', '#FDF3D6'); base(); tree(c, W * .04, g + 40 * u, 1.05 * u, seed=2); tree(c, W * .97, g + 40 * u, 1.1 * u, '#6BB94F', seed=5); [bush(c, W * q, g + 30 * u, .8 * u, '#5CAF58') for q in (.22, .5, .8)]; flowers(26); bunting(c, W, u)
    elif name == 'orchard': day('#8AD6F2', '#FFF4DA'); base(); [tree(c, W * q, g + d * u, k * u, fruit='#E8413C', seed=i) for i, (q, d, k) in enumerate(((.02, 10, .9), (.33, -40, .62), (.86, -20, .8), (1.0, 60, 1.15)))]; flowers(14)
    elif name == 'meadow': day('#86D3F2', '#F4FBE4'); base('#B5E3B4', '#92D28A', '#74C168'); [bush(c, W * q, g - 20 * u, .7 * u, '#6DBB62') for q in (.05, .45, .95)]; flowers(46)
    elif name == 'veg':
        day('#93DAF0', '#FFF6DE'); base('#B2DFB0', '#97CF85', '#A9744A', 12); fence(c, -20, W + 20, g + 22 * u, .82 * u)
        for i in range(5): y = g + (92 + 74 * i) * u; stroke(c, [(0, y), (W * .5, y + 9 * u), (W, y)], 25 * u, '#95633C'); [leaf(c, x + 20 * u, y - 6 * u, 36 * u, 9 * u, q, '#6DBB3C', False) for x in np.arange(30 * u * (i % 2), W, 150 * u) for q in (-2.1, -1.57, -1.)]
    elif name == 'pond':
        day('#8CD7EE', '#EAF9EC'); base('#A9DFB6', '#83CB86', '#69BB68'); ell(c, W * .66, g + 150 * u, W * (.62 if P else .40), 150 * u, '#4FA9C9'); ell(c, W * .66, g + 158 * u, W * (.60 if P else .385), 138 * u, '#76CDE6')
        for i in range(9): x, y = W * .66 + r.uniform(-.3, .3) * W, g + r.uniform(70, 240) * u; stroke(c, [(x - 40 * u, y), (x, y - 5 * u), (x + 40 * u, y)], 5 * u, '#BDEBF5', .8)
        for q in (.94, .965, .99, .30, .325): x = W * q; stroke(c, [(x, g + 190 * u), (x + 8 * u, g - 60 * u)], 8 * u, '#4C9A45'); rr(c, x, g - 120 * u, 20 * u, 74 * u, 10 * u, '#8A5A35')
        flowers(9)
    elif name == 'barn':
        day('#9ADCF2', '#FFF1D2'); base('#BFE2A6', '#A2D37E', '#86C566'); x, y, k = W * .88, g + 20 * u, 1.0 * u
        paper(c, (x - 260 * k, y - 480 * k, 520 * k, 520 * k), lambda: [rr(c, x - 190 * k, y - 270 * k, 380 * k, 280 * k, 4, '#D9534A'), poly(c, [(x - 220 * k, y - 262 * k), (x - 130 * k, y - 400 * k), (x, y - 452 * k), (x + 130 * k, y - 400 * k), (x + 220 * k, y - 262 * k)], '#B93E39'), rr(c, x - 84 * k, y - 180 * k, 168 * k, 190 * k, 6, '#FFF6E3'), stroke(c, [(x - 74 * k, y - 170 * k), (x + 74 * k, y)], 12 * k, '#D9534A', 1, False), stroke(c, [(x + 74 * k, y - 170 * k), (x - 74 * k, y)], 12 * k, '#D9534A', 1, False), ell(c, x, y - 330 * k, 38 * k, 38 * k, '#FFF6E3')], 8 * k)
        fence(c, -20, W * .3, g + 22 * u, .8 * u); [ell(c, W * q, g + (90 + d) * u, 64 * u, 30 * u, '#F2CF63') for q, d in ((.42, 0), (.95, 120))]; flowers(12)
    elif name == 'wall':
        day('#94D9F1', '#FFF4DC'); base(); y0 = g - 150 * u; rr(c, -20, y0, W + 40, 200 * u, 0, '#E2A07C')
        for j in range(5): [rr(c, x, y0 + (6 + 39 * j) * u, 88 * u, 32 * u, 6 * u, r.choice(('#D98A63', '#CF7F59', '#E39A75'))) for x in np.arange(-50 * u * (j % 2) - 10, W, 97 * u)]
        rr(c, -20, y0 - 22 * u, W + 40, 28 * u, 8 * u, '#F4D9C2'); [bush(c, W * q, g + 62 * u, .72 * u, '#5CAF58') for q in (.03, .97)]; [flower(c, x, y0 - 40 * u, .8 * u, r.choice(('#FF8FA8', '#FFFFFF', '#C79BF2')), stem=30) for x in np.arange(60 * u, W, 210 * u)]; flowers(12, y0=.4)
    elif name == 'picnic':
        day('#8AD6F2', '#FFF4DA'); base('#B0E0AE', '#8FD08A', '#70BF66'); tree(c, W * .985, g + 30 * u, 1.1 * u, seed=4); bush(c, W * .06, g, .9 * u, '#5CAF58'); x, y, w, h = W * .65, g + 80 * u, W * (.40 if P else .27), 180 * u
        c.save(); poly(c, [(x - w * .8, y), (x + w * .8, y), (x + w, y + h), (x - w, y + h)], '#FFFFFF'); poly(c, [(x - w * .8, y), (x + w * .8, y), (x + w, y + h), (x - w, y + h)]); c.clip(); [rr(c, x - w + 2 * w * i / 9, y, 2 * w / 18, h, 0, '#FF6B6B', .55) for i in range(9)]; [rr(c, x - w, y + h * j / 4, 2 * w, h / 8, 0, '#FF6B6B', .55) for j in range(4)]; c.restore(); flowers(12)
    elif name == 'hill': day('#6FC6EF', '#EAF8F6'); hill(c, W, H, g - 60 * u, 76 * u, '#A5DDAA', 'h1', u); hill(c, W, H, g + 40 * u, 30 * u, '#7CC873', 'h2', u); [pine(c, W * q, g - d * u, .5 * u, '#6DBB72') for q, d in ((.08, 60), (.14, 40), (.9, 50))]; flowers(18)
    elif name == 'night': grad(c, W, H, '#1F2F66', '#5F7CB8', .8); night_sky(c, W, H, u); base('#3F6A7D', '#33596B', '#2A4B5C'); [pine(c, W * q, g + d * u, k * u, '#2C5C5C') for q, d, k in ((.02, 10, .9), (.10, -20, .6), (.93, -10, .75), (1.0, 30, 1.0))]; [flower(c, r.uniform(0, W), g + (H - g) * r.uniform(.2, .9), .6 * u, '#9FB8E8', '#FFE9A8', stem=30) for _ in range(12)]
    elif name == 'patch':
        day('#F7C98B', '#FFF2D8'); base('#E3C77A', '#C9B060', '#A9914B')
        for i in range(13): x, y, k = r.uniform(0, W), g + r.uniform(-10, 40) * u if i < 8 else H - r.uniform(20, 120) * u, r.uniform(.16, .3) * u * (1 if i < 8 else 1.4); [ell(c, x + a * k, y - 84 * k, q * k, 84 * k, col) for a, q, col in ((-82, 58, '#EE7A22'), (82, 58, '#E06E18'), (0, 74, '#FF9A40'))]; stroke(c, [(x, y - 160 * k), (x + 10 * k, y - 200 * k)], 17 * k, '#5C8A3A')
        tree(c, W * .01, g, .9 * u, '#E58A3A', seed=7); tree(c, W * .99, g + 10 * u, u, '#D9713A', seed=8)
    elif name == 'royal':
        day('#C9B6F2', '#FFF0F2'); hill(c, W, H, g - 120 * u, 40 * u, '#C3DDB8', 'r1', u); x, y, k = W * .92, g - 60 * u, .8 * u
        paper(c, (x - 260 * k, y - 520 * k, 520 * k, 560 * k), lambda: [rr(c, x - 150 * k, y - 220 * k, 300 * k, 230 * k, 0, '#F7E4F1')] + [(rr(c, x + q * k - 46 * k, y - h * k, 92 * k, h * k, 0, '#FFF2FA'), poly(c, [(x + q * k - 62 * k, y - h * k), (x + q * k + 62 * k, y - h * k), (x + q * k, y - (h + 130) * k)], '#B07BEA'), rr(c, x + q * k - 14 * k, y - (h - 50) * k, 28 * k, 48 * k, 14 * k, '#8E6BE8')) for q, h in ((-150, 290), (150, 290), (0, 360))], 7 * k)
        hill(c, W, H, g - 30 * u, 24 * u, '#94D08E', 'r2', u); hill(c, W, H, g + 60 * u, 14 * u, '#77C16D', 'r3', u); flowers(44, ('#FF8FA8', '#FFFFFF', '#C79BF2', '#FFC94D'))
    elif name == 'rain': grad(c, W, H, '#8FA9C4', '#DCEAF0', .85); base('#93C2A6', '#78B289', '#62A272'); tree(c, W * .985, g + 20 * u, u, '#4F9A5C', seed=9); [ell(c, W * q, g + d * u, k * u, k * .24 * u, '#A9CFE4') for q, d, k in ((.62, 190, 190), (.2, 235, 150), (.9, 150, 110))]; flowers(9)
    elif name == 'sunny': day('#6ECBF3', '#FFF0BE'); base('#C2E8A6', '#A2DA83', '#84CC66'); [bush(c, W * q, g + 10 * u, .8 * u, '#6DBB52') for q in (.03, .97)]; [flower(c, W * q, g + d * u, 1.15 * u, '#FFC533', '#8A5A2C', 11, stem=80) for q, d in ((.36, 40), (.45, 60), (.86, 40), (.93, 70), (.08, 110))]
    elif name == 'track': day('#87D5F1', '#FFF6DE'); base('#B0E0AE', '#8FD08A', '#6FBE64'); y = g + 4 * u; rr(c, -20, y, W + 40, 190 * u, 0, '#E9A26B'); [rr(c, -20, y + q * u, W + 40, 6 * u, 0, '#FFFFFF', .85) for q in (6, 92, 180)]; bunting(c, W, u, 40); [bush(c, W * q, g - 10 * u, .7 * u, '#5CAF58') for q in (.02, .3, .98)]
    elif name == 'stage':
        grad(c, W, H, '#7A3E86', '#E88BA5'); rr(c, -20, g + 10 * u, W + 40, H, 0, '#C98850'); [stroke(c, [(0, g + (10 + 58 * i) * u), (W, g + (10 + 58 * i) * u)], 4 * u, '#A96C3A', .7, False) for i in range(9)]; rr(c, -20, g, W + 40, 22 * u, 0, '#E5AC72')
        for i in range(3): ell(c, W * (.25 + .25 * i), g - 200 * u, 290 * u, 400 * u, '#FFF3C4', .07)
        for d in (0, 1):
            for i in range(5): x = (i * 44 * u) if d == 0 else W - (i * 44 * u); ell(c, x, H * .32, 36 * u, H * .56, ('#D7263D', '#B81D33')[i % 2])
        for i in range(int(W / (120 * u)) + 1): ell(c, i * 120 * u, 0, 72 * u, 92 * u, ('#D7263D', '#C2213A')[i % 2])
    elif name == 'sea':
        grad(c, W, H, '#8ADCF4', '#FFF6E0', .7); ell(c, W * .16, H * .13, 60 * u, 60 * u, '#FFE27A')
        for i, col in enumerate(('#7FCBEA', '#5DB6E0', '#459FD3', '#3489C2')): y = g + (-110 + 96 * i) * u; [ell(c, x, y + 36 * u, 74 * u, 40 * u, col) for x in np.arange(-40 * u * (i % 2), W + 90 * u, 118 * u)]; rr(c, -20, y + 34 * u, W + 40, H, 0, col)
    elif name == 'woods': day('#F9D9A0', '#FFF4E0'); [pine(c, W * q, g - 40 * u, .8 * u, '#C9A35A') for q in (.12, .24, .4, .55, .72, .84)]; base('#E8C77C', '#D6A95A', '#C28F45'); [tree(c, W * q, g + d * u, k * u, col, seed=i) for i, (q, d, k, col) in enumerate(((.0, 30, 1.1, '#E0733A'), (.95, 0, .9, '#D9563A'), (.31, -30, .6, '#EFA23C')))]; [leaf(c, r.uniform(0, W), g + (H - g) * r.uniform(.15, .95), 30 * u, 11 * u, r.uniform(0, 6), r.choice(('#E0733A', '#EFA23C', '#D9563A'))) for _ in range(50)]
    elif name == 'play': day('#8FDAF3', '#FDF1E2'); base('#BCE5C0', '#97D59B', '#7BC97F'); bush(c, W * .03, g, .9 * u, '#5CAF58'); [(c.new_sub_path(), c.arc(W * .9, g + 10 * u, (190 - 26 * i) * u, pi, 2 * pi), c.set_line_width(26 * u), setc(c, col), c.stroke()) for i, col in enumerate(('#FF6B6B', '#FFB347', '#FFD94D', '#7CC142', '#4DB6E8'))]; flowers(20)
    elif name == 'savanna':
        day('#FFC978', '#FFF1CF'); ell(c, W * .3, g - 190 * u, 120 * u, 120 * u, '#FFE27A'); hill(c, W, H, g - 90 * u, 34 * u, '#F0CB76', 's1', u);
        for q, k in ((.93, 1.), (.06, .8)): x, y = W * q, g + 20 * u; paper(c, (x - 260 * u, y - 420 * u, 520 * u, 440 * u), lambda: [stroke(c, [(x, y), (x + 10 * u * k, y - 160 * u * k), (x - 60 * u * k, y - 280 * u * k)], 26 * u * k, '#8A5A35'), stroke(c, [(x + 6 * u * k, y - 140 * u * k), (x + 80 * u * k, y - 270 * u * k)], 18 * u * k, '#8A5A35')] + [ell(c, x + a * u * k, y - b * u * k, q2 * u * k, 38 * u * k, '#8DB04C') for a, b, q2 in ((-90, 290, 130), (80, 290, 130), (0, 325, 140))])
        hill(c, W, H, g, 20 * u, '#E3B95C', 's2', u); hill(c, W, H, g + 70 * u, 12 * u, '#D3A648', 's3', u)
    s.finish(); return a

CLOUD = {'night': None, 'stage': None, 'rain': '#C3D2E0', 'woods': '#FFFFFF', 'savanna': '#FFF6E3'}
def live(c, name, t, W, H, back=True):
    """moving layer: back = behind the characters, front = in front of them"""
    u = min(W, H) / 1080; P = H > W; g = H * (.60 if P else .715)
    if back:
        col = CLOUD.get(name, '#FFFFFF')
        if col:
            for i, (y, s, v) in enumerate(((.13, .8, 16), (.25, .55, 10), (.07, .5, 13))): x = (i * .41 * W + t * v * u) % (W + 400 * u) - 200 * u; cloudshape(c, x, H * y, s * u, col, .9)
        if name == 'night':
            for i in range(16): sparkle(c, W * ((i * .618) % 1), H * .5 * ((i * .37) % 1) + 20, 17 * u * abs(sin(t * 1.6 + i)), '#FFF6CF')
        if name == 'stage': [note(c, W * ((i * .23 + .1) % 1), H * (.2 + .1 * sin(t + i)), .8 * u, '#FFD9E4', .2 * sin(t * 2 + i), .5) for i in range(5)]
        if name == 'rain': c.set_line_width(4 * u); setc(c, '#EAF6FF', .55); [(c.move_to(x, y), c.line_to(x - 5 * u, y + 30 * u)) for i in range(70) for x, y in [((i * 137.5 * u) % W, ((i * 71.3 + t * 900) * u) % (H + 40) - 40)]]; c.stroke()
        if name in ('meadow', 'royal', 'orchard'):
            for i in range(2): x = (W * (.3 + .5 * i) + 70 * u * t * (1 if i else -1)) % (W + 200) - 100; y = H * (.34 + .1 * i) + 26 * u * sin(t * 3 + i); c.save(); c.translate(x, y); c.scale(.22 * u, .22 * u); butterfly(c, t + i, 1, ('#FF8FA8', '#FFB84D')[i], '#FFFFFF'); c.restore()
    else:
        if name == 'woods': [leaf(c, (W * ((i * .37) % 1) + 60 * u * sin(t * 1.3 + i)), ((i * 173 + t * 95) * u) % (H + 60) - 30, 34 * u, 12 * u, t * 1.4 + i, ('#E0733A', '#EFA23C', '#D9563A')[i % 3]) for i in range(11)]
        if name == 'sea': [ell(c, x, H - 24 * u + 10 * u * sin(t * 2 + x), 84 * u, 46 * u, '#2B78B0') for x in np.arange(-60 * u, W + 90 * u, 128 * u)]
        elif name not in ('stage', 'track'):
            col = {'night': '#2F6B62', 'woods': '#B8823B', 'savanna': '#C29A3E', 'patch': '#93803D'}.get(name, '#58AE52')
            for k in range(int(W / (46 * u)) + 1):
                x = k * 46 * u; h = (46 + 26 * ((k * 7) % 5) / 4) * u; sw = 12 * u * sin(t * 1.8 + k * .5)
                for d in (-13, 0, 13): c.move_to(x + d * u - 7 * u, H + 4); c.curve_to(x + d * u - 4 * u, H - h * .5, x + d * u + sw * .5, H - h * .8, x + d * u + sw + d * .4 * u, H - h - abs(d) * -.6 * u); c.curve_to(x + d * u + sw * .5 + 6 * u, H - h * .7, x + d * u + 9 * u, H - h * .4, x + d * u + 8 * u, H + 4); c.close_path()
            setc(c, col); c.fill()
if __name__ == '__main__':
    import sys, cv2
    N = 'party orchard meadow veg pond barn wall picnic hill night patch royal rain sunny track stage sea woods play savanna'.split(); T = []
    for n in N:
        a = paint(n, 1920, 1080); s = cairo.ImageSurface.create_for_data(memoryview(a).cast('B'), cairo.FORMAT_ARGB32, 1920, 1080, 7680); c = cairo.Context(s); live(c, n, 5, 1920, 1080); live(c, n, 5, 1920, 1080, False); s.finish(); T.append(cv2.resize(a[:, :, :3], (480, 270), interpolation=cv2.INTER_AREA))
    cv2.imwrite('/tmp/bgs.png', np.vstack([np.hstack(T[i:i + 4]) for i in range(0, 20, 4)]))
