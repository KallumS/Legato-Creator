"""Where a join is made and where it is not, and where the notes come from."""

import sys

import numpy as np

import lc

S = lc.Suite("rules")
SR = 48000


def counts(notes, **kw):
    x = lc.render(notes, SR)
    y, d, _, _ = lc.run(x, notes, SR, **kw)
    return d, x, lc.aligned(y)


def says(d, joined=0, chord=0, leap=0, repeat=0, short=0):
    return (d["n_joined"], d["n_chord"], d["n_leap"], d["n_repeat"], d["n_short"]) == (joined, chord, leap, repeat, short)


def got(d):
    return "joined %d, chord %d, leap %d, repeated %d, short %d" % (
        d["n_joined"], d["n_chord"], d["n_leap"], d["n_repeat"], d["n_short"])


A, B = (0.5, 1.55, 60, 100), (1.5, 2.5, 62, 100)

# ---- a line is joined -----------------------------------------------------------
d, _, _ = counts([A, B])
S.check(says(d, joined=1), "two overlapping notes are joined (%s)" % got(d))
d, _, _ = counts([(0.5, 1.48, 60, 100), B])
S.check(says(d, joined=1), "a gap of 20 ms is joined, under Gap allowed's 30 (%s)" % got(d))
d, x, y = counts([(0.5, 1.4, 60, 100), B])
S.check(says(d), "a gap of 100 ms is a rest: not joined (%s)" % got(d))
n = min(len(x), len(y)) - 10
S.check(np.max(np.abs(y[:n] - x[:n])) < 1e-6, "after a rest, the new note is the instrument's own, untouched")
d, _, _ = counts([(0.5, 1.4, 60, 100), B], sliders={7: 150})
S.check(says(d, joined=1), "Gap allowed 150 ms joins across the 100 ms gap (%s)" % got(d))

# ---- and left alone where it should be ------------------------------------------
d, x, y = counts([(0.5, 1.55, 60, 100), (0.5, 1.55, 64, 100), (1.5, 2.5, 67, 100)])
S.check(says(d, chord=2), "a chord then a note: nothing joined, both counted as chords (%s)" % got(d))
S.check(np.max(np.abs(y[:n] - x[:n])) < 1e-6, "a chord is the instrument's own sound, untouched")
d, x, y = counts([(0.5, 1.55, 60, 100), (1.5, 2.5, 64, 100), (1.51, 2.5, 67, 100)])
S.check(says(d, chord=2), "a note into a chord: the join into its first note is taken back (%s)" % got(d))
i1 = int(1.45 * SR)
S.check(np.max(np.abs(y[:i1] - x[:i1])) < 1e-6, "so the first note is not touched as it ends either")
d, _, _ = counts([A, (1.5, 2.5, 75, 100)])
S.check(says(d, leap=1), "a leap of 15 semitones is left alone (%s)" % got(d))
d, _, _ = counts([A, (1.5, 2.5, 75, 100)], sliders={6: 16})
S.check(says(d, joined=1), "Largest leap 16 joins it (%s)" % got(d))
d, _, _ = counts([A, (1.5, 2.5, 60, 100)])
S.check(says(d, repeat=1), "the same note again, overlapping: left alone (%s)" % got(d))
d, _, _ = counts([(0.5, 1.5, 60, 100), (1.5, 2.5, 60, 100)])
S.check(says(d, repeat=1), "the same note again, end to end: left alone (%s)" % got(d))
d, _, _ = counts([(0.5, 0.56, 60, 100), (0.55, 1.5, 62, 100)])
S.check(says(d, short=1), "after a note of 60 ms there is too little to copy: left alone (%s)" % got(d))
d, _, _ = counts([(0.5, 0.62, 60, 100), (0.6, 1.5, 62, 100)])
S.check(says(d, joined=1), "after a note of 100 ms there is enough (%s)" % got(d))
ev = [(0.5, 144, 60, 100), (1.0, 176, 123, 0), (1.5, 144, 62, 100), (2.5, 128, 62, 0)]
x = lc.render([(0.5, 1.0, 60, 100), (1.5, 2.5, 62, 100)], SR)
y, d, _, _ = lc.run(x, ev, SR)
S.check(says(d), "All Notes Off ends the line: the next note is not joined (%s)" % got(d))
# Even within Gap allowed, and even when the note was lifted first.
for cc, name in ((120, "All Sound Off"), (123, "All Notes Off")):
    x = lc.render([(0.5, 1.48, 60, 100), (1.5, 2.5, 62, 100)], SR)
    for lift in ([], [(1.47, 128, 60, 0)]):
        ev = [(0.5, 144, 60, 100)] + lift + [(1.48, 176, cc, 0), (1.5, 144, 62, 100), (2.5, 128, 62, 0)]
        _, d, _, _ = lc.run(x, ev, SR)
        S.check(says(d), "%s 20 ms before a note%s: a new phrase, not joined (%s)" % (name, ", the last one lifted" if lift else "", got(d)))

# The longest transitions wait to know it is not a chord before they start.
for sr, late, sl in ((48000, 0.034, {1: 200, 2: 1}), (48000, 0.034, {1: 250}), (192000, 0.034, {1: 200, 2: 1})):
    notes = [(0.5, 1.55, 60, 100), (1.5, 2.5, 64, 100), (1.5 + late, 2.5, 67, 100)]
    x = lc.render(notes, sr)
    y, d, _, _ = lc.run(x, notes, sr, sliders=sl)
    y = lc.aligned(y, sr)
    m = min(len(x), len(y)) - 10
    S.check(says(d, chord=2) and np.max(np.abs(y[:m] - x[:m])) < 1e-6,
            "%d Hz, %s: a chord spread over 34 ms is untouched from start to end (%s)" % (sr, sl, got(d)))

# ---- the playable range: keyswitches are not music --------------------------------
RANGE = {11: 36, 12: 96}
x = lc.render([A, B], SR)
plain = lc.run(x, [A, B], SR)[0]
for what, ks in (("a low keyswitch held under the line", (0.2, 2.6, 24, 100)),
                 ("a high one", (0.2, 2.6, 108, 1)),
                 ("one tapped during the first note", (1.2, 1.3, 24, 100)),
                 ("one tapped just before the second", (1.49, 1.56, 24, 100)),
                 ("one tapped just after it", (1.51, 1.56, 24, 100)),
                 ("one a semitone below the range", (0.2, 2.6, 35, 100)),
                 ("one a semitone above it", (0.2, 2.6, 97, 100))):
    y, d, _, _ = lc.run(x, [A, B, ks], SR, sliders=RANGE)
    S.check(says(d, joined=1) and d["n_range"] == 1 and np.max(np.abs(y - plain)) < 1e-6,
            "%s: the line sounds just as it does without it (%s, outside %d)" % (what, got(d), d["n_range"]))
_, d, _, _ = lc.run(x, [A, B, (0.2, 2.6, 24, 100)], SR)
S.check(d["n_joined"] == 0 and d["n_range"] == 0, "with the range left wide open, every note is music (%s)" % got(d))
y, d, _, _ = lc.run(x, [A, B], SR, sliders={11: 60, 12: 62})
S.check(says(d, joined=1) and d["n_range"] == 0, "the lowest and highest notes are inside the range (%s)" % got(d))
_, d, _, _ = lc.run(x, [A, B, (0.2, 2.6, 24, 100)], SR, sliders={11: 96, 12: 36})
S.check(says(d, joined=1), "the two set the wrong way round still make the same range (%s)" % got(d))
ev = [(0.2, 144, 24, 100), (0.5, 144, 60, 100), (1.5, 144, 62, 100), (1.55, 128, 60, 0), (2.5, 128, 62, 0), (2.6, 128, 24, 0)]
_, d, _, _ = lc.run(x, ev, SR, sliders=RANGE, midithru=True, midiout=True)
S.check(d["_midi"] == d["_midi_in"], "keyswitches still go through to whatever comes next")

# ---- where the notes come from ---------------------------------------------------
d, _, _ = counts([A, B])
S.check(d["source"] == 1, "with Legato Creator MIDI before the instrument, reads its notes")
d, _, _ = counts([A, B], tap=False, midithru=True)
S.check(d["source"] == 2 and says(d, joined=1), "without it, reads MIDI that the instrument passes on (%s)" % got(d))
d, _, _ = counts([A, B], tap=True, midithru=True)
S.check(d["source"] == 1 and says(d, joined=1), "with both, each note is read once (%s)" % got(d))
d, x, y = counts([A, B], tap=False, midithru=False)
S.check(d["source"] == 0 and says(d), "with neither: says no notes are arriving, joins nothing")
d, _, _ = counts([A, B], tap=True, track=4, tap_track=3)
S.check(d["source"] == 0 and says(d), "Legato Creator MIDI on another track is not read")
d, _, _ = counts([A, B], tap=True, track=-1, tap_track=-1)
S.check(d["source"] == 1 and says(d, joined=1), "on the master track too")
d, _, _ = counts([A, B], block=64)
S.check(says(d, joined=1), "with 64-sample blocks (%s)" % got(d))
d, _, _ = counts([A, B], block=2048)
S.check(says(d, joined=1), "with 2048-sample blocks (%s)" % got(d))

# The timing is to the sample, from either source: the join lands the same.
x = lc.render([A, B], SR)
y1, _, _, _ = lc.run(x, [A, B], SR)
y2, _, _, _ = lc.run(x, [A, B], SR, tap=False, midithru=True)
y3, _, _, _ = lc.run(x, [A, B], SR, block=128)
S.check(np.max(np.abs(y1 - y2)) < 1e-6, "notes from Legato Creator MIDI and from the instrument give the same sound")
S.check(np.max(np.abs(y1 - y3)) < 1e-6, "and the block size changes nothing")

# Every MIDI event goes on, unchanged, through both.
ev = [(0.5, 144, 60, 100), (0.7, 176, 1, 64), (1.0, 224, 0, 70), (1.5, 144, 62, 90),
      (1.55, 128, 60, 0), (2.0, 160, 62, 30), (2.5, 128, 62, 0)]
x = lc.render([(0.5, 1.55, 60, 100), (1.5, 2.5, 62, 90)], SR)
y, d, _, _ = lc.run(x, ev, SR, midithru=True, midiout=True)
S.check(d["_midi"] == d["_midi_in"], "every MIDI event comes out unchanged, at the same sample")

sys.exit(S.done())
