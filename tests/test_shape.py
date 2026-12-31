"""How much of a join is made, and of whose sound: Legato strength, Tone from
the new note, and sound that is too unclear or fading to copy."""

import sys

import numpy as np

import lc

S = lc.Suite("shape")
SR = 48000
NOTES = [(0.1, 0.95, 60, 100), (0.9, 1.6, 64, 100)]
FA, FB = lc.hz(60), lc.hz(64)


def go(x, notes=NOTES, **sliders):
    y, d, _, _ = lc.run(x, notes, SR, sliders={int(k[1:]): v for k, v in sliders.items()})
    return lc.aligned(y), d


def same(y, x, t0=0.0, t1=9.0):
    n = min(len(x), len(y)) - 10
    a, b = int(t0 * SR), min(n, int(t1 * SR))
    return np.max(np.abs(y[a:b] - x[a:b])) < 1e-6


# ---- Legato strength -------------------------------------------------------------
x = lc.render(NOTES, SR, length=1.8)
hidden, ring, moved = [], [], []
for pct in (0, 25, 50, 75, 100):
    y, d = go(x, s13=pct)
    hidden.append(lc.highband_db(x, SR, 0.9, 0.96) - lc.highband_db(y, SR, 0.9, 0.96))
    ring.append(lc.band_db(x, SR, 1.08, 1.28, 3 * FA, 0.006) - lc.band_db(y, SR, 1.08, 1.28, 3 * FA, 0.006))
    moved.append(next((i for i in range(len(x)) if i < len(y) and abs(y[i, 0] - x[i, 0]) > 1e-3), len(x)) / SR)
    t, e = lc.envelope_db(y, SR)
    sel = (t > 0.75) & (t < 1.15)
    step = np.max(np.abs(np.diff(e[sel])))
    S.check(step < 2.0, "strength %d%%: no sudden change in loudness (largest %.1f dB in 5 ms)" % (pct, step))
    if pct == 0:
        S.check(d["n_joined"] == 0 and d["n_off"] == 1 and same(y, x), "strength 0%: the instrument's own sound, sample for sample")
    else:
        S.check(d["n_joined"] == 1 and d["n_eased"] == 0, "strength %d%%: joined" % pct)
S.check(all(b > a + 2 for a, b in zip(hidden, hidden[1:])),
        "the more strength, the quieter the new attack (%s dB)" % ", ".join("%.0f" % v for v in hidden))
S.check(abs(hidden[2] - 6) < 1.5, "at 50%% it is about 6 dB quieter (%.1f)" % hidden[2])
S.check(all(b > a + 3 for a, b in zip(ring, ring[1:])),
        "and the quieter the old note's ringing (%s dB)" % ", ".join("%.0f" % v for v in ring))
S.check(abs(ring[2] - 12) < 2, "at 50%% it is cut by half of Old note cut's 24 dB (%.1f)" % ring[2])
S.check(all(b < a for a, b in zip(moved[1:], moved[2:])),
        "and the sooner the glide starts (%s ms before the note)" % ", ".join("%.0f" % (1000 * (0.9 - v)) for v in moved[1:]))
y, _ = go(x, s13=50)
S.check(same(y, x, 0, 0.86), "at 50% the old note is untouched until 40 ms before the new one")

# Before the note there is one pitch, the glide's, not the old note's beside it.
y, _ = go(x, s13=75)
g = [lc.cents(lc.pitch_at(y, SR, t, fmin=180, fmax=500, win=0.02), FA) for t in np.arange(0.84, 0.92, 0.005)]
S.check(all(v == v for v in g) and all(b > a - 6 for a, b in zip(g, g[1:])) and g[-1] > 350,
        "at 75%% one pitch rises all the way (%s cents)" % ", ".join("%.0f" % v for v in g))

# A long slide up an octave has left C4 well behind by the last 50 ms.
wide = [(0.1, 0.95, 60, 100), (0.9, 1.6, 72, 100)]
xw = lc.render(wide, SR, length=1.8)
y, _ = go(xw, wide, s13=75, s1=250, s2=1)
left = lc.band_db(y, SR, 0.845, 0.895, FA, 0.05) - lc.band_db(xw, SR, 0.845, 0.895, FA, 0.05)
S.check(left < -20, "and nothing of the old note's own pitch is left under it (%.0f dB)" % left)

# A run at half strength: every note still lands in tune.
run = [(0.1 + 0.12 * i, 0.23 + 0.12 * i, n, 100) for i, n in enumerate((60, 62, 64, 65, 67, 69, 71, 72))]
xr = lc.render(run, SR, length=1.7)
y, d = go(xr, run, s13=50)
off = [abs(lc.cents(lc.pitch_at(y, SR, s + 0.07), lc.hz(n))) for s, _, n, _ in run]
S.check(d["n_joined"] == 7 and max(off) < 35, "a run at 50%%: seven joins, every note in tune (worst %.0f cents)" % max(off))

# Loudness dip follows it too. (The same length of glide both times: 100% of 125 ms
# and 50% of 250.)
low = []
for pct, ms in ((50, 250), (100, 125)):
    v = [lc.rms_db(go(x, s13=pct, s1=ms, s4=dip)[0], SR, 0.865, 0.885) for dip in (0, 6)]
    low.append(v[0] - v[1])
S.check(1.5 < low[0] < 0.65 * low[1], "a 6 dB dip is about half as deep at 50%% (%.1f dB) as at 100%% (%.1f dB)" % tuple(low))


# ---- Tone from the new note --------------------------------------------------------
def tilt(a, db):
    """Brighter (or darker) by db an octave above 500 Hz: another sample layer."""
    X = np.fft.rfft(a, axis=0)
    f = np.fft.rfftfreq(len(a), 1 / SR)
    g = 10 ** (db * np.log2(np.maximum(f, 500) / 500) / 20)
    return np.fft.irfft(X * g[:, None], len(a), axis=0).astype(np.float32)


def colour(y, t0, t1, f):
    h = np.array([lc.band_db(y, SR, t0, t1, k * f, 0.02) for k in range(1, 9)])
    return h - 10 * np.log10(np.sum(10 ** (h / 10)))


for a, b, db in ((60, 64, 6), (60, 64, -6), (67, 60, 6)):
    notes = [(0.1, 0.95, a, 100), (0.9, 1.7, b, 100)]
    x2 = lc.render(notes[:1], SR, length=1.9) + tilt(lc.render(notes[1:], SR, length=1.9), db)
    want = colour(x2, 1.4, 1.448, lc.hz(b))
    err = []
    for pct in (0, 50, 100):
        y, d = go(x2, notes, s14=pct)
        diff = (colour(y, 0.95, 0.998, lc.hz(b)) - want)[want > -35]
        err.append(np.sqrt(np.mean(diff ** 2)))
        if pct == 0:
            y0 = y
    name = "%d to a %s %d" % (a, "brighter" if db > 0 else "darker", b)
    S.check(err[0] > 5 and err[2] < 2.5, "%s: 100%% ends in the new note's tone (%.1f dB off, %.1f without)" % (name, err[2], err[0]))
    S.check(err[2] < err[1] < err[0] - 0.8, "%s: 50%% is between (%.1f dB)" % (name, err[1]))
    S.check(same(y, y0, 0, 0.88), "%s: the glide up to the note is the old note's own, as before" % name)
    t, e = lc.envelope_db(y, SR)
    sel = (t > 0.92) & (t < 1.06)
    S.check(np.max(np.abs(np.diff(e[sel]))) < 2.0, "%s: no jump in loudness (%.1f dB in 5 ms)" % (name, np.max(np.abs(np.diff(e[sel])))))
    p = [abs(lc.cents(lc.pitch_at(y, SR, v, fmin=lc.hz(b) * 0.6, fmax=lc.hz(b) * 1.7), lc.hz(b))) for v in np.arange(0.95, 1.05, 0.01)]
    S.check(max(p) < 25, "%s: in tune through it (worst %.0f cents)" % (name, max(p)))

# ---- the same join, whenever it starts ----------------------------------------------
# The note moved by fifths of a cycle, for waves of three shapes (how the harmonics
# are timed against each other differs from instrument to instrument).
def wave(f, n, shape):
    r = np.random.default_rng(4)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for h in range(1, int(min(40, 16000 / f)) + 1):
        ph = {"stand-in": 0.3 * h, "pulse": np.pi / 2, "random": r.uniform(0, 2 * np.pi)}[shape]
        out += lc.body_gain(np.array([h * f]))[0] / h * np.sin(2 * np.pi * h * f * t + ph)
    return out * np.minimum(1, t / 0.05)


for shape in ("stand-in", "pulse", "random"):
    for a, b in ((60, 64), (48, 55)):
        fb = lc.hz(b)
        err, loud = [], []
        for k in range(5):
            o = k / 5 / fb
            xo = np.zeros(int(1.5 * SR))
            g = wave(lc.hz(a), SR, shape)
            g[int(0.85 * SR):] *= np.exp(-np.arange(SR - int(0.85 * SR)) / (0.087 * SR))
            xo[int(0.1 * SR):int(0.1 * SR) + SR] += g
            i = int(round((0.9 + o) * SR))
            xo[i:] += wave(fb, len(xo) - i, shape)
            xo = (np.stack([xo, 0.92 * xo], 1) * 0.2).astype(np.float32)
            y, _ = go(xo, [(0.1, 0.95, a, 100), (0.9 + o, 1.4, b, 100)], s4=0)
            want = colour(xo, 1.2, 1.25, fb)
            err.append(np.sqrt(np.mean((colour(y, 0.93 + o, 0.98 + o, fb) - want)[want > -30] ** 2)))
            loud.append(lc.rms_db(y, SR, 0.93 + o, 0.98 + o))
        S.check(max(err) < 1.8 and max(err) - min(err) < 0.3,
                "%s, %d to %d: the join's tone is the same wherever the note falls (%s dB off)" % (shape, a, b, ", ".join("%.1f" % v for v in err)))
        S.check(max(loud) - min(loud) < 2.6, "%s, %d to %d: and as loud (within %.1f dB)" % (shape, a, b, max(loud) - min(loud)))

# The copy takes over without a gap: until the glide moves, it is the old note.
gap = []
for k in range(4):
    o = k / 4 / lc.hz(40)
    notes = [(0.1, 0.95, 40, 100), (0.9 + o, 1.4, 43, 100)]
    xo = lc.render(notes, SR, length=1.5, vibrato_cents=0)
    y, _ = go(xo, notes, s4=0)
    i0, i1 = int((0.837 + o) * SR), int((0.855 + o) * SR)
    gap.append(np.max(np.abs(y[i0:i1] - xo[i0:i1])) / np.max(np.abs(xo[i0:i1])))
S.check(max(gap) < 0.005, "the copy takes over from a low E2 without a gap (%.1f%% different at most)" % (100 * max(gap)))

# However the two notes' cycles happen to fall against each other, they are lined up
# from the first moment both are heard: at eight places across a cycle.
agree = []
for k in range(8):
    o = k / 8 / FB
    notes = [(0.1, 0.95, 60, 100), (0.9 + o, 1.4, 64, 100)]
    _, _, _, w = lc.run(lc.render(notes, SR, length=1.5), notes, SR, sliders={14: 100}, block=64, watches=("v_tone", "v_bagree"))
    agree.append(next(r[-1] for r in w if r[-2] > 0))
S.check(min(agree) > 0.7, "wherever the note falls, the two copies agree from the start (%s)" % ", ".join("%.2f" % v for v in agree))

y, d = go(xr, run, s14=100)
off = [abs(lc.cents(lc.pitch_at(y, SR, s + 0.07), lc.hz(n))) for s, _, n, _ in run]
S.check(d["n_joined"] == 7 and max(off) < 35, "a run at 100%%: in tune (worst %.0f cents)" % max(off))
line = [(0.1 + 0.2 * i, 0.32 + 0.2 * i, n, 100) for i, n in enumerate((60, 67, 60, 72, 60))]
xl = lc.render(line, SR, length=1.7)
y, d = go(xl, line, s14=100, s3=250)
off = [abs(lc.cents(lc.pitch_at(y, SR, s + 0.12, fmin=180, fmax=700), lc.hz(n))) for s, _, n, _ in line]
t, e = lc.envelope_db(y, SR)
sel = (t > 0.25) & (t < 1.1)
S.check(max(off) < 35 and np.max(np.abs(np.diff(e[sel]))) < 3,
        "200 ms notes under a 250 ms Attack hide: in tune (worst %.0f cents), no jumps (%.1f dB)" % (max(off), np.max(np.abs(np.diff(e[sel])))))


# ---- too unclear, or fading, to copy -------------------------------------------------
def noisy(a, db):
    r = np.random.default_rng(9)
    p = np.sqrt(np.mean(a[int(0.3 * SR):int(0.8 * SR)] ** 2))
    return (a + r.standard_normal(a.shape) * p * 10 ** (db / 20)).astype(np.float32)


def fading(a, tau):
    t = np.arange(len(a)) / SR
    e = np.where(t < 0.9, np.exp(-np.maximum(0, t - 0.1) / tau), np.exp(-np.maximum(0, t - 0.9) / tau))
    return (a * e[:, None]).astype(np.float32)


def room(a, wet, t60=2.0):
    r = np.random.default_rng(3)
    n = int(t60 * SR)
    ir = r.standard_normal((n, 2)) * np.exp(-6.9 * np.arange(n) / n)[:, None]
    ir /= np.sqrt((ir ** 2).sum(0))
    m = len(a) + n
    w = np.stack([np.fft.irfft(np.fft.rfft(a[:, c], m) * np.fft.rfft(ir[:, c], m), m)[:len(a)] for c in (0, 1)], 1)
    return (a + wet * w).astype(np.float32)


def players(n, cents):
    r = np.random.default_rng(5)
    return (sum(lc.render(NOTES, SR, length=1.8, transpose=r.normal(0, cents) / 100, seed=k, vibrato_cents=r.uniform(4, 18))
                for k in range(n)) / np.sqrt(n)).astype(np.float32)


hiss = noisy(x, 6)
y, d = go(hiss)
S.check(d["n_joined"] == 0 and d["n_unclear"] == 1 and same(y, hiss), "noise louder than the note: left as the instrument plays it")
y, d = go(hiss, s15=1)
S.check(d["n_joined"] == 1 and d["n_unclear"] == 0, "Join Anyway joins it all the same")
half = noisy(x, 0)
y, d = go(half)
S.check(d["n_joined"] == 1 and d["n_eased"] == 1, "noise as loud as the note: joined gently, and counted so")
for tau, what in ((0.2, "dying away like a plucked note"), (0.1, "a short one")):
    xf = fading(x, tau)
    y, d = go(xf)
    S.check(d["n_unclear"] == 1 and same(y, xf), "%s: left alone" % what)
for what, a in (("eight players, 8 cents apart", players(8, 8)), ("sixteen, 20 cents apart", players(16, 20)),
                ("a two-second hall, twice as loud as the note", room(x, 2)), ("wide vibrato", lc.render(NOTES, SR, length=1.8, vibrato_cents=50)),
                ("a diminuendo of 14 dB in a second", fading(x, 0.62)), ("noise 20 dB down", noisy(x, -20))):
    y, d = go(a)
    S.check(d["n_joined"] == 1 and d["n_eased"] == 0, "%s: joined in full" % what)
xh = room(xr, 1)
y, d = go(xh, run)
S.check(d["n_joined"] == 7 and d["n_eased"] == 0, "a run in a hall: all seven joined in full (%d, %d gently)" % (d["n_joined"], d["n_eased"]))

# In a run the copy is the first note's, so noise that comes later is not in it.
late = noisy(xr, 6)
late[:int(0.3 * SR)] = xr[:int(0.3 * SR)]
y, d = go(late, run)
S.check(d["n_joined"] == 7 and d["n_eased"] == 0, "noise from the second note on: the run carries on in full (%d, %d gently)" % (d["n_joined"], d["n_eased"]))

sys.exit(S.done())
