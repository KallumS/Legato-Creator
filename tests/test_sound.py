"""What you hear: the joins themselves, and every slider doing what its
label says. Measured on the stand-in library (tests/lc.py)."""

import sys

import numpy as np

import lc

S = lc.Suite("sound")
SR = 48000
JOINS = 868480   # where the first join record sits in Legato Creator's memory (JN)


def join(a=60, b=62, sr=SR, over=0.05, b_end=2.5, sliders=None, vel=100, **kw):
    notes = [(0.5, 1.5 + over, a, 100), (1.5, b_end, b, vel)]
    x = lc.render(notes, sr, **kw)
    y, d, _, _ = lc.run(x, notes, sr, sliders=sliders)
    return x, lc.aligned(y, sr), d


def path(y, sr, a, b, t0, t1, step=0.01, transpose=0):
    fa, fb = lc.hz(a + transpose), lc.hz(b + transpose)
    lo, hi = min(fa, fb) * 0.6, max(fa, fb) * 1.6
    return [(t, lc.pitch_at(y, sr, t, fmin=lo, fmax=hi, win=max(0.02, 3 / lo)))
            for t in np.arange(t0, t1, step)]


def arrival(p, fb, after):
    for t, f in p:
        if t > after and f > 0 and abs(lc.cents(f, fb)) < 35:
            return t
    return None


def fraction_moved(f, fa, fb):
    """How far f is from fa toward fb, in pitch (0 at A, 1 at B)."""
    if f <= 0:
        return float("nan")
    return np.log2(f / fa) / np.log2(fb / fa)


# ---- the delay, and nothing changed where nothing is joined -----------------

for sr in (44100, 48000, 96000):
    notes = [(0.5, 1.55, 60, 100), (1.5, 2.5, 62, 100)]
    x = lc.render(notes, sr)
    y, d, _, _ = lc.run(x, [], sr)
    ya = lc.aligned(y, sr)
    n = min(len(x), len(ya)) - 10
    S.check(d["pdc_delay"] == int(0.25 * sr), "%d Hz: tells REAPER of 250 ms of delay" % sr)
    S.check(np.max(np.abs(ya[:n] - x[:n])) < 1e-6,
            "%d Hz: with no notes, the instrument comes out untouched, 250 ms later" % sr)

# ---- one join, C4 to D4, the notes overlapping by 50 ms ---------------------

notes = [(0.5, 1.55, 60, 100), (1.5, 4.5, 62, 100)]
x = lc.render(notes, SR)
y, d, _, _ = lc.run(x, notes, SR)
ya = lc.aligned(y)
fa, fb = lc.hz(60), lc.hz(62)
S.check(d["n_joined"] == 1, "C4 to D4 is joined")
i0, i1 = int(0.5 * SR), int(1.38 * SR)
S.check(np.max(np.abs(ya[i0:i1] - x[i0:i1])) < 1e-6,
        "before the join, C4 is the instrument's own sound, sample for sample")
p = path(ya, SR, 60, 62, 1.38, 1.75, 0.005)
before = [f for t, f in p if t <= 1.40]
S.check(all(abs(lc.cents(f, fa)) < 20 for f in before), "the join starts from C4's pitch")
t_arr = arrival(p, fb, 1.4)
S.check(t_arr is not None and t_arr <= 1.52,
        "D4's pitch arrives by 20 ms after its note-on (at %s)" % (None if t_arr is None else "%+.0f ms" % ((t_arr - 1.5) * 1000)))
glide = [f for t, f in p if 1.43 <= t <= 1.52 and f > 0]
S.check(len(glide) >= 15 and all(b2 >= a2 * 2 ** (-6 / 1200) for a2, b2 in zip(glide, glide[1:])),
        "between them the pitch only rises (a glide, not a jump back and forth)")
S.check(sum(1 for t, f in p if f == 0) == 0, "the sound stays pitched all through the join")
att_in = lc.highband_db(x, SR, 1.5, 1.56)
att_out = lc.highband_db(ya, SR, 1.5, 1.56)
S.check(att_in - att_out >= 20, "D4's scratchy attack is %.0f dB quieter (want 20 or more)" % (att_in - att_out))
t, ein = lc.envelope_db(x, SR)
_, eout = lc.envelope_db(ya, SR)
m = min(len(ein), len(eout))
sel = (t[:m] > 1.3) & (t[:m] < 1.8)
step = np.max(np.abs(np.diff(eout[:m][sel])))
S.check(step < 2.0, "no sudden change in loudness through the join (largest %.1f dB in 5 ms)" % step)
rng_in = ein[:m][sel].max() - ein[:m][sel].min()
rng_out = eout[:m][sel].max() - eout[:m][sel].min()
S.check(rng_out < rng_in, "smoother than the two notes overlapping (%.1f dB swing, was %.1f)" % (rng_out, rng_in))
for h in (3, 5):
    cut = lc.band_db(x, SR, 1.65, 1.85, h * fa, 0.006) - lc.band_db(ya, SR, 1.65, 1.85, h * fa, 0.006)
    S.check(cut >= 15, "C4's ringing under D4 is %.0f dB quieter at its harmonic %d (want 15 or more)" % (cut, h))
keep = lc.band_db(x, SR, 1.65, 1.85, 3 * fb, 0.006) - lc.band_db(ya, SR, 1.65, 1.85, 3 * fb, 0.006)
S.check(abs(keep) < 1.0, "D4's own harmonics are left alone (%.1f dB)" % keep)
i0, i1 = int(3.2 * SR), int(4.2 * SR)
S.check(np.max(np.abs(ya[i0:i1] - x[i0:i1])) < 1e-3,
        "once C4 has died away, D4 is the instrument's own sound again")
lr = np.sqrt(np.mean(ya[int(1.45 * SR):int(1.6 * SR), 1] ** 2) / np.mean(ya[int(1.45 * SR):int(1.6 * SR), 0] ** 2))
S.check(abs(lr - 0.92) < 0.02, "the join keeps the instrument's stereo (right/left %.2f, the instrument's 0.92)" % lr)

# ---- every interval, up and down, high and low -----------------------------

for a, b in ((60, 62), (62, 60), (60, 61), (60, 67), (67, 60), (60, 72), (72, 60),
             (40, 43), (36, 38), (84, 86), (88, 91)):
    x, ya, d = join(a, b)
    p = path(ya, SR, a, b, 1.30, 1.75)
    t_arr = arrival(p, lc.hz(b), 1.35)
    S.check(d["n_joined"] == 1 and t_arr is not None and t_arr <= 1.54,
            "%d to %d: joined, and arrives on time (%s)" % (a, b, None if t_arr is None else "%+.0f ms" % ((t_arr - 1.5) * 1000)))
    # (a window short enough to follow the glide, on low notes too)
    lo = lc.hz(min(a, b)) * 0.85
    lost = sum(lc.pitch_at(ya, SR, t, fmin=lo, fmax=lc.hz(max(a, b)) * 1.6, win=max(0.012, 1.3 / lo)) == 0 for t in np.arange(1.3, 1.75, 0.01))
    S.check(lost <= 2, "%d to %d: stays pitched through the join" % (a, b))

# An instrument that sounds an octave from the written note (a double bass
# below, a piccolo above): the join still lands on the note you hear.
for tr in (-12, 12):
    notes = [(0.5, 1.55, 60, 100), (1.5, 2.5, 62, 100)]
    x = lc.render(notes, SR, transpose=tr)
    y, d, out, _ = lc.run(x, notes, SR, extra_after=["dumpmem FX %d 11" % JOINS])
    ya = lc.aligned(y)
    pa = float(out.splitlines()[-1].split()[10])
    S.check(abs(pa / (SR / lc.hz(60 + tr)) - 1) < 0.005,
            "sounding an octave %s: reads C4's cycle as the one it hears (%.1f samples, want %.1f)" % ("down" if tr < 0 else "up", pa, SR / lc.hz(60 + tr)))
    p = path(ya, SR, 60, 62, 1.30, 1.75, transpose=tr)
    t_arr = arrival(p, lc.hz(62 + tr), 1.35)
    S.check(t_arr is not None and t_arr <= 1.54, "sounding an octave %s: arrives on time" % ("down" if tr < 0 else "up"))
    S.check(abs(d["tune"] - 1) < 0.01, "sounding an octave %s: still reads as in tune (%.3f)" % ("down" if tr < 0 else "up", d["tune"]))

# A library tuned a quarter-tone flat: the join goes to the note it plays.
notes = [(0.5, 1.55, 60, 100), (1.5, 2.5, 62, 100)]
x = lc.render(notes, SR, transpose=-0.5)
y, d, _, _ = lc.run(x, notes, SR)
ya = lc.aligned(y)
f_end = lc.pitch_at(ya, SR, 1.53)
S.check(abs(lc.cents(f_end, lc.hz(61.5))) < 20, "a library tuned 50 cents flat: the join lands on its D4 (%.0f cents off)" % lc.cents(f_end, lc.hz(61.5)))

# ---- the sliders -------------------------------------------------------------

# Style: Legato changes pitch in the middle of the transition; Slide moves
# the whole way, so you hear it going.
_, y_leg, _ = join(60, 64, sliders={1: 120, 2: 0})
_, y_sli, _ = join(60, 64, sliders={1: 120, 2: 1})
fa, fb = lc.hz(60), lc.hz(64)
m_leg = fraction_moved(lc.pitch_at(y_leg, SR, 1.39), fa, fb)
m_sli = fraction_moved(lc.pitch_at(y_sli, SR, 1.39), fa, fb)
S.check(m_leg < 0.1 and m_sli > 0.2,
        "Slide is already on its way 110 ms early (%.0f%% of the way), Legato is not (%.0f%%)" % (100 * m_sli, 100 * m_leg))
t_leg = arrival(path(y_leg, SR, 60, 64, 1.3, 1.8), fb, 1.35)
t_sli = arrival(path(y_sli, SR, 60, 64, 1.3, 1.8), fb, 1.35)
S.check(t_leg is not None and t_sli is not None and t_sli > t_leg, "Slide takes longer to arrive than Legato")

# By Velocity: soft notes slide, hard ones are quick.
_, y_soft, _ = join(60, 64, sliders={1: 120, 2: 2}, vel=40)
_, y_hard, _ = join(60, 64, sliders={1: 120, 2: 2}, vel=120)
m_soft = fraction_moved(lc.pitch_at(y_soft, SR, 1.39), fa, fb)
m_hard = fraction_moved(lc.pitch_at(y_hard, SR, 1.39), fa, fb)
S.check(m_soft > 0.2 and m_hard < 0.1, "By Velocity: a soft note slides (%.0f%%), a hard one does not (%.0f%%)" % (100 * m_soft, 100 * m_hard))
t_hard = arrival(path(y_hard, SR, 60, 64, 1.3, 1.8), fb, 1.35)
S.check(t_hard is not None and t_leg is not None and t_hard <= t_leg, "By Velocity: a hard note arrives no later than Legato")

# Transition time: longer starts sooner.
_, y40, _ = join(60, 64, sliders={1: 40})
_, y200, _ = join(60, 64, sliders={1: 200})
m40 = fraction_moved(lc.pitch_at(y40, SR, 1.45), fa, fb)
m200 = fraction_moved(lc.pitch_at(y200, SR, 1.45), fa, fb)
S.check(m200 > m40 + 0.15, "Transition time 200 ms is further along 50 ms early (%.0f%%) than 40 ms (%.0f%%)" % (100 * m200, 100 * m40))

# Attack hide: how long the copy covers the new note before its own sound
# is back. (Old note cut off, so "its own sound" is exactly the input.)
x, y60, _ = join(60, 62, sliders={3: 60, 5: 0})
_, y250, _ = join(60, 62, sliders={3: 250, 5: 0})
i0, i1 = int(1.60 * SR), int(1.70 * SR)
S.check(np.max(np.abs(y60[i0:i1] - x[i0:i1])) < 1e-6,
        "Attack hide 60 ms: D4's own sound is back 100 ms after it starts")
S.check(np.max(np.abs(y250[i0:i1] - x[i0:i1])) > 1e-2,
        "Attack hide 250 ms: 100 ms in, the copy is still covering D4")
i0, i1 = int(1.80 * SR), int(1.90 * SR)
S.check(np.max(np.abs(y250[i0:i1] - x[i0:i1])) < 1e-6,
        "Attack hide 250 ms: D4's own sound is back 300 ms in")

# Loudness dip: 6 dB dips deeper than none.
_, yd0, _ = join(60, 64, sliders={4: 0})
_, yd6, _ = join(60, 64, sliders={4: 6})
lo0 = min(lc.rms_db(yd0, SR, t - 0.01, t + 0.01) for t in np.arange(1.42, 1.52, 0.01))
lo6 = min(lc.rms_db(yd6, SR, t - 0.01, t + 0.01) for t in np.arange(1.42, 1.52, 0.01))
S.check(lo0 - lo6 >= 2.0, "Loudness dip 6 dB dips %.1f dB deeper than 0 dB in the middle of the join" % (lo0 - lo6))

# Old note cut: 0 dB leaves the old note ringing.
x, yc0, _ = join(60, 62, sliders={5: 0})
fa = lc.hz(60)
left = lc.band_db(x, SR, 1.65, 1.85, 3 * fa, 0.006) - lc.band_db(yc0, SR, 1.65, 1.85, 3 * fa, 0.006)
S.check(abs(left) < 2.0, "Old note cut 0 dB leaves C4 ringing as the instrument plays it (%.1f dB)" % left)

# ---- loudness: a soft note joined to a loud one -------------------------------

notes = [(0.5, 1.55, 60, 30), (1.5, 2.5, 62, 127)]
x = lc.render(notes, SR)
y, d, _, _ = lc.run(x, notes, SR, sliders={4: 0})
ya = lc.aligned(y)
want = lc.rms_db(x, SR, 1.75, 1.85)
got_mid = lc.rms_db(ya, SR, 1.56, 1.58)
S.check(abs(got_mid - want) < 2.0, "pp into ff: the copy reaches the loud note's level by its arrival (%.1f dB off)" % (got_mid - want))
t, e = lc.envelope_db(ya, SR)
sel = (t > 1.3) & (t < 1.8)
S.check(np.max(np.abs(np.diff(e[sel]))) < 2.0, "and gets there smoothly (largest step %.1f dB in 5 ms)" % np.max(np.abs(np.diff(e[sel]))))

# ---- a note lifted before its attack is over ---------------------------------

x, ya, d = join(60, 62, b_end=1.56, sliders={5: 0})
i0, i1 = int(1.595 * SR), int(1.63 * SR)
S.check(np.max(np.abs(ya[i0:i1] - x[i0:i1])) < 1e-6,
        "D4 lifted after 60 ms: the copy stops with it - 35 ms later it is the instrument's own release")

# ---- a fast run -----------------------------------------------------------------

run = [(0.5 + 0.1 * i, 0.61 + 0.1 * i, n, 100) for i, n in enumerate((60, 62, 64, 65, 67, 69, 71, 72))]
x = lc.render(run, SR)
y, d, _, _ = lc.run(x, run, SR)
ya = lc.aligned(y)
S.check(d["n_joined"] == 7, "a run of eight 100 ms notes: all seven joins made (%d)" % d["n_joined"])
off = [lc.cents(lc.pitch_at(ya, SR, s + 0.06), lc.hz(n)) for s, _, n, _ in run]
S.check(all(abs(c) < 30 for c in off), "every note of the run is in tune in the middle (worst %.0f cents)" % max(abs(c) for c in off))
quiet = [lc.highband_db(x, SR, s, s + 0.04) - lc.highband_db(ya, SR, s, s + 0.04) for s, _, _, _ in run[1:]]
S.check(min(quiet) >= 20, "every joined note's attack is 20 dB or more quieter (least %.0f dB)" % min(quiet))

# ---- a long run: the copy must outlast the few seconds of sound kept --------------

for sr in (48000, 96000):
    trill = [(0.5 + 0.1 * i, 0.61 + 0.1 * i, 60 + 2 * (i % 2), 100) for i in range(72)]
    x = lc.render(trill, sr)
    y, d, _, _ = lc.run(x, trill, sr)
    ya = lc.aligned(y, sr)
    off = [abs(lc.cents(lc.pitch_at(ya, sr, s + 0.06, fmin=180, fmax=500), lc.hz(n))) for s, _, n, _ in trill]
    S.check(d["n_joined"] == 71 and all(c < 30 for c in off),
            "%d Hz: a 7-second trill stays in tune to its last note (worst %.0f cents)" % (sr, np.max(off)))

# A scale over three octaves, up and down, is one copied line all the way.
up = [48 + 12 * o + m for o in range(3) for m in (0, 2, 4, 5, 7, 9, 11)] + [84]
for name, line in (("up", up), ("down", up[::-1])):
    scale = [(0.5 + 0.1 * i, 0.61 + 0.1 * i, n, 100) for i, n in enumerate(line)]
    x = lc.render(scale, SR)
    ya = lc.aligned(lc.run(x, scale, SR)[0])
    off = [abs(lc.cents(lc.pitch_at(ya, SR, s + 0.06, fmin=lc.hz(n) * 0.6, fmax=lc.hz(n) * 1.7), lc.hz(n))) for s, _, n, _ in scale]
    S.check(all(c < 30 for c in off), "three octaves %s in 100 ms notes: in tune (worst %.0f cents)" % (name, np.max(off)))

# ---- wide leaps: no holes in the sound, and as loud as the note they go to -----------

for a, b in ((84, 60), (79, 60), (72, 48), (60, 36)):
    _, ya, d = join(a, b, sliders={6: 24})
    hole = np.mean(np.abs(ya[int(1.5 * SR):int(1.58 * SR), 0]) < 1e-5)
    S.check(d["n_joined"] == 1 and hole < 0.03, "%d down to %d: no silence between the cycles (%.1f%% silent)" % (a, b, 100 * hole))

for a in (60, 72):
    for iv in (-24, -12, -7, -2, 2, 7, 12, 24):
        x, ya, d = join(a, a + iv, sliders={3: 200, 4: 0, 6: 24}, vibrato_cents=0, b_end=2.9)
        off = lc.rms_db(ya, SR, 1.58, 1.68) - lc.rms_db(x, SR, 2.2, 2.6)
        S.check(abs(off) < 1.5, "%d to %d: the join is as loud as the note it goes to (%+.1f dB)" % (a, a + iv, off))

# ---- the longest slides still arrive with the note -----------------------------------

for ms in (90, 150, 250):
    _, ya, _ = join(60, 64, sliders={1: ms, 2: 1}, b_end=3)
    t_arr = arrival(path(ya, SR, 60, 64, 1.35, 2.0, 0.005), lc.hz(64), 1.4)
    S.check(t_arr is not None and t_arr <= 1.55, "Slide, Transition time %d ms: arrives within 50 ms of the note-on (%s)"
            % (ms, None if t_arr is None else "%+.0f ms" % ((t_arr - 1.5) * 1000)))

sys.exit(S.done())
