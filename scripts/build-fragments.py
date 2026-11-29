#!/usr/bin/env python3
"""Writes the home page's generated SVG markup into src/generated/.

It draws the tree of runs as inline SVG (made-up data from a fixed seed, so every build gives
the same drawing) and makes the wordmark with its letters in the page's text colour.
The output files are committed; run this only to change the drawing.

    python3 -I scripts/build-fragments.py [variant]

The variants are "a", "b" and "c"; the default is the one the page uses.
"""
import math
import pathlib
import random
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "generated"

DEFAULT = "c"
VARIANTS = {
    # seed, trunks, children per level, bend, bush sizes, glow
    "a": dict(seed=3, trunks=5, kids=[(2, 3), (1, 2), (0, 1)], bend=1.0, bushes=[3, 4, 6], glow=False),
    "b": dict(seed=8, trunks=5, kids=[(2, 3), (0, 2), (0, 1)], bend=1.25, bushes=[3, 5, 7], glow=True),
    "c": dict(seed=21, trunks=4, kids=[(2, 4), (1, 2), (0, 2)], bend=1.7, bushes=[2, 4, 6], glow=True),
}
variant = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
V = VARIANTS[variant]

W, H = 1200, 640
X0 = 46
X_MAX = 1160
SPEED = 560.0  # pixels a second while a run grows
KINDS = ["crash", "power", "clock", "net"]
rng = random.Random(V["seed"])


def fmt(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


class Run:
    def __init__(self, parent, fx, x_end, level, kind="run"):
        self.parent, self.fx, self.x_end, self.level, self.kind = parent, fx, x_end, level, kind
        self.children, self.faults, self.fails, self.side = [], [], False, 1
        self.y = 0.0
        self.t0 = 0.0


def bend_len(dy):
    return min(170.0, 26 + 9.5 * math.sqrt(abs(dy)) * V["bend"])


# 1. The shape: trunks from the start, runs that fork from runs, two or three levels deep.
root = Run(None, X0, X0, 0, "root")


def long_or_short(fx):
    r = rng.random()
    if r < 0.28:
        return min(X_MAX, fx + 140 + rng.random() * 220)  # a short run
    if r < 0.45:
        return min(X_MAX, fx + 380 + rng.random() * 260)
    return X_MAX - rng.random() * 60


def grow(run):
    if run.level >= 3:
        return
    lo, hi = V["kids"][run.level - 1] if run.level >= 1 else (0, 0)
    n = rng.randint(lo, hi)
    start = run.fx + 120
    stop = run.x_end - 110
    if stop - start < 60:
        return
    for _ in range(n):
        fx = start + rng.random() * (stop - start)
        child = Run(run, fx, long_or_short(fx), run.level + 1)
        child.side = rng.choice([-1, 1])
        run.children.append(child)
        grow(child)


for i in range(V["trunks"]):
    t = Run(root, X0, X_MAX - rng.random() * 50 if i % 3 else 760 + rng.random() * 260, 1)
    t.side = -1 if i < V["trunks"] / 2 else 1
    root.children.append(t)
    grow(t)

allruns = []


def walk(r):
    for c in r.children:
        allruns.append(c)
        walk(c)


walk(root)

# 2. A few runs break a promise. Each ends red, and a bush of reruns grows from it.
cands = [r for r in allruns if r.level >= 2 and 560 < r.x_end - 0 and r.x_end - r.fx > 260]
rng.shuffle(cands)
fails = []
for r in cands:
    if len(fails) == len(V["bushes"]):
        break
    if any(abs(r.x_end - f.x_end) < 40 and f.level == r.level for f in fails):
        continue
    r.x_end = min(r.x_end, 760 + rng.random() * 220)
    r.children = [c for c in r.children if c.fx < r.x_end - 200]
    r.fails = True
    fails.append(r)


allruns = []
walk(root)  # again: a run that broke its promise lost the runs that forked after its end


def place_faults(r, lo, hi, n, gap=46):
    out = []
    tries = 0
    while len(out) < n and tries < 60:
        tries += 1
        x = lo + rng.random() * (hi - lo)
        if all(abs(x - o[0]) > gap for o in out) and all(abs(x - c.fx) > 18 for c in r.children):
            out.append((x, rng.choice(KINDS)))
    return sorted(out)


for r in allruns:
    seg_lo = r.fx + bend_len(60) + 10
    seg_hi = r.x_end - 16
    if seg_hi - seg_lo < 30:
        continue
    if r.fails:
        n = rng.randint(2, 3)
        r.faults = place_faults(r, seg_lo, seg_hi - 70, n - 1)
        r.faults.append((r.x_end - 30 - rng.random() * 20, rng.choice(KINDS)))  # the cause
    else:
        n = rng.choice([0, 1, 1, 2, 2, 3])
        r.faults = place_faults(r, seg_lo, seg_hi, n)

for size, f in zip(V["bushes"], fails):
    cause = f.faults[-1]
    for k in range(size):
        fx = f.x_end - 70 - rng.random() * 190
        keep_cause = k < size - 1  # the last rerun drops the cause, and passes
        x_end = f.x_end + rng.uniform(-6, 6) if keep_cause else min(X_MAX, f.x_end + 140 + rng.random() * 120)
        b = Run(f, fx, x_end, f.level + 1, "bush")
        b.side = rng.choice([-1, 1])
        b.fails = keep_cause
        b.faults = [x for x in f.faults[:-1] if x[0] > fx + 40 and rng.random() < 0.5]
        if keep_cause:
            b.faults.append(cause)
        f.children.append(b)
        allruns.append(b)

# 3. Rows: a child's block sits next to its parent's row, and the nearer a child is, the later
# it forks, so no line crosses another.
order = []


def rows(r):
    ups = sorted([c for c in r.children if c.side < 0], key=lambda c: c.fx)
    downs = sorted([c for c in r.children if c.side > 0], key=lambda c: -c.fx)
    for c in ups:
        rows(c)
    if r.kind != "root":
        order.append(r)
    else:
        order.append(None)  # the start's own row
    for c in downs:
        rows(c)


rows(root)
weights = [1.0 if (r is None or r.kind != "bush") else 0.55 for r in order]
gap = (H - 40) / sum(weights)
y = 20.0
root_y = H / 2
for r, w in zip(order, weights):
    y += gap * w / 2
    if r is None:
        root_y = y
    else:
        r.y = y
    y += gap * w / 2
root.y = root_y

# 4. Times: a child starts growing when its parent's tip passes its fork.
trunk_order = root.children[:]
rng.shuffle(trunk_order)
for i, t in enumerate(trunk_order):
    t.t0 = 0.1 + i * 0.42


def timing(r):
    for c in r.children:
        if c.kind == "bush":
            continue
        c.t0 = r.t0 + (c.fx - r.fx) / SPEED + 0.15 + rng.random() * 0.5
        timing(c)


for t in root.children:
    timing(t)


def path_len(r):
    return (r.x_end - r.fx) + abs(r.y - r.parent.y) * 0.4


def t_end(r):
    return r.t0 + path_len(r) / SPEED


for f in fails:
    bt = t_end(f) + 0.35
    for c in sorted([c for c in f.children if c.kind == "bush"], key=lambda c: c.fx):
        c.t0 = bt
        bt += 0.26

done = max(t_end(r) for r in allruns)
plain = [r for r in allruns if r.kind == "run" and not r.fails]
newest = max(plain, key=t_end)
ends_sorted = sorted(plain, key=t_end)
age = {id(r): i / max(1, len(ends_sorted) - 1) for i, r in enumerate(ends_sorted)}


def at(r, x):
    return r.t0 + max(0.0, x - r.fx) / SPEED


def shape(kind, x, y, delay, small=False):
    d = f'style="--d:{delay:.2f}s"'
    if small:
        d = d.replace('style="', 'style="scale:0.72;')
    if kind == "crash":
        s = 9
        return f'<rect class="m f-crash" x="{fmt(x - s / 2)}" y="{fmt(y - s / 2)}" width="{s}" height="{s}" rx="1.5" {d}/>'
    if kind == "power":
        p = f"{fmt(x)},{fmt(y - 6.5)} {fmt(x + 6)},{fmt(y + 4.5)} {fmt(x - 6)},{fmt(y + 4.5)}"
        return f'<polygon class="m f-power" points="{p}" {d}/>'
    if kind == "clock":
        p = f"{fmt(x)},{fmt(y - 6.5)} {fmt(x + 6.5)},{fmt(y)} {fmt(x)},{fmt(y + 6.5)} {fmt(x - 6.5)},{fmt(y)}"
        return f'<polygon class="m f-clock" points="{p}" {d}/>'
    return f'<circle class="m f-net" cx="{fmt(x)}" cy="{fmt(y)}" r="4.6" {d}/>'


lines_pass, lines_fail, marks, ends = [], [], [], []
for r in sorted(allruns, key=lambda r: r.t0):
    py = r.parent.y
    L = bend_len(r.y - py)
    sx = r.fx
    d = (f"M{fmt(sx)},{fmt(py)} C{fmt(sx + L * 0.55)},{fmt(py)} {fmt(sx + L * 0.45)},{fmt(r.y)} "
         f"{fmt(sx + L)},{fmt(r.y)} L{fmt(max(r.x_end, sx + L + 1))},{fmt(r.y)}")
    dur = path_len(r) / SPEED
    if r.kind == "bush":
        cls = "run run-bush" if r.fails else "run run-bush-pass"
        o = 1.0
    elif r.fails:
        cls, o = "run run-fail", 1.0
    else:
        cls = f"run lvl{r.level}" + (" run-new" if r is newest else "")
        o = 0.5 + 0.5 * age[id(r)]
    style = f"--d:{r.t0:.2f}s;--t:{dur:.2f}s;--o:{o:.2f}"
    (lines_fail if (r.fails or r.kind == "bush") else lines_pass).append(
        f'<path class="{cls}" pathLength="1" d="{d}" style="{style}"/>')
    for x, kind in r.faults:
        if x < sx + L + 6 or x > r.x_end - 6:
            continue  # a fault sits on the run's straight part only
        marks.append(shape(kind, x, r.y, at(r, x), small=(r.kind == "bush")))
    te = t_end(r)
    if r.kind == "run" and r.fails:
        ends.append(f'<circle class="halo" cx="{fmt(r.x_end)}" cy="{fmt(r.y)}" r="15" style="--d:{te:.2f}s"/>')
        ends.append(f'<circle class="m end-fail" cx="{fmt(r.x_end)}" cy="{fmt(r.y)}" r="7.5" style="--d:{te:.2f}s"/>')
    elif r.fails:
        ends.append(f'<circle class="m end-fail-small" cx="{fmt(r.x_end)}" cy="{fmt(r.y)}" r="4" style="--d:{te:.2f}s"/>')
    else:
        big = " end-new" if r is newest else ""
        ends.append(f'<circle class="m end-pass{big}" cx="{fmt(r.x_end)}" cy="{fmt(r.y)}" r="{4.2 if big else 3.2}" style="--d:{te:.2f}s"/>')

ALL_DONE = done + 1.0
body = (
    '<g class="layer-pass">' + "".join(lines_pass) + "</g>"
    '<g class="layer-fail">' + "".join(lines_fail) + "</g>"
    '<g class="layer-marks">' + "".join(marks) + "".join(ends) + "</g>"
)
# A faint copy of the whole tree stays under the growing one, so even the first frame of the
# animation shows the complete drawing.
ghost = '<g class="ghost" aria-hidden="true">' + re.sub(r' style="[^"]*"', "", body) + "</g>"
glow = " glow" if V["glow"] else ""
svg = (
    f'<svg id="tree" class="tree{glow}" viewBox="0 0 {W} {H}" role="img" '
    f'aria-labelledby="tree-title tree-desc">'
    '<title id="tree-title">hydo at work</title>'
    '<desc id="tree-desc">From one start point, runs of a system grow to the right and fork into more '
    'runs. Coloured shapes on them are faults: crashes, power cuts, clock jumps and network cuts. A few '
    'runs end in a red dot, a bug, and from each a small bush of reruns grows.</desc>'
    + ghost + body +
    f'<circle class="root" cx="{X0}" cy="{fmt(root.y)}" r="10"/>'
    + "</svg>"
)

wm = (ROOT / "public" / "hydo-wordmark-on-dark.svg").read_text()
wm = wm.replace('fill="#dfe5ee"', 'fill="currentColor"').replace('stroke="#dfe5ee"', 'stroke="currentColor"')
wm = wm.replace("<svg ", '<svg class="wordmark" role="img" aria-label="hydo" ', 1)

GH_MARK = ('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>')

OUT.mkdir(parents=True, exist_ok=True)
for name, text in (("tree.svg", svg), ("wordmark.svg", wm), ("github-mark.svg", GH_MARK)):
    (OUT / name).write_text(text)
print("src/generated:", variant, len(allruns), "runs; animation ends at", f"{ALL_DONE:.1f} s")
