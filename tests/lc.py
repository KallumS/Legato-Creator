"""Shared helpers for the tests: a stand-in sample library, the host, and
measurements.

The stand-in library plays each MIDI note as its own voice, the way a patch
with no legato does: every note has its attack (a bow-scratch burst of noise
and a 50 ms swell), a light vibrato, a fixed tone colour (the same body
resonances whatever the pitch, like a real instrument), and a 400 ms release
after its note-off. Overlapping notes both sound. That is exactly the
problem Legato Creator is for.
"""

import os
import subprocess
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = os.path.join(ROOT, "tools", "host", "bin", "jsfxhost")
TAP = os.path.join(ROOT, "effects", "Legato Creator MIDI.jsfx")
MAIN = os.path.join(ROOT, "effects", "Legato Creator.jsfx")

# Overridable by tools/bite.sh, which points them at a broken copy.
if os.environ.get("LC_ROOT"):
    TAP = os.path.join(os.environ["LC_ROOT"], "effects", "Legato Creator MIDI.jsfx")
    MAIN = os.path.join(os.environ["LC_ROOT"], "effects", "Legato Creator.jsfx")

LOOKAHEAD = 0.25


def hz(note):
    return 440.0 * 2 ** ((note - 69) / 12)


# ---- the stand-in library ------------------------------------------------

def body_gain(f):
    """The instrument's body: the same resonances whatever note is played."""
    g = np.zeros_like(f)
    for centre, width, amp in ((450, 180, 1.0), (1100, 350, 0.7), (2600, 700, 0.45)):
        g += amp * np.exp(-0.5 * ((f - centre) / width) ** 2)
    return (0.15 + g) / np.maximum(1.0, f / 3000.0) ** 2


def render(notes, sr=48000, length=None, release=0.4, attack=0.05,
           vibrato_cents=8.0, transpose=0, seed=1, scratch=0.25):
    """notes: list of (start s, end s, note, velocity). Returns stereo float32."""
    if length is None:
        length = max(n[1] for n in notes) + release + 0.6
    total = int(length * sr)
    out = np.zeros((total, 2))
    rng = np.random.default_rng(seed)
    for k, (t0, t1, note, vel) in enumerate(notes):
        i0 = int(round(t0 * sr))
        i1 = min(total, int(round((t1 + release) * sr)) + 1)
        n = i1 - i0
        t = np.arange(n) / sr
        f0 = hz(note + transpose)
        vib = 1 + (2 ** (vibrato_cents / 1200) - 1) * np.sin(2 * np.pi * 5.3 * t + k)
        phase = 2 * np.pi * np.cumsum(f0 * vib) / sr
        sig = np.zeros(n)
        nh = int(min(40, 16000 / f0))
        for h in range(1, nh + 1):
            sig += body_gain(np.array([h * f0]))[0] / h * np.sin(h * phase + 0.3 * h)
        env = np.minimum(1.0, t / attack) * (1 + 0.25 * np.exp(-((t - attack) / 0.03) ** 2))
        held = t1 - t0
        rel = np.where(t > held, np.exp(-(t - held) / (release / 4.6)), 1.0)
        env = env * rel
        burst = rng.standard_normal(n) * np.exp(-t / 0.015) * scratch
        # the scratch is mostly high: a crude high-pass
        burst = burst - np.concatenate(([0.0], burst[:-1])) * 0.9
        level = 0.25 * (0.4 + 0.6 * vel / 127)
        voice = level * (sig * env + burst * (t < 0.08))
        out[i0:i1, 0] += voice
        out[i0:i1, 1] += voice * 0.92
    return out.astype(np.float32)


# ---- the host --------------------------------------------------------------

def run(audio, notes=(), sr=48000, tap=True, midithru=False, sliders=None,
        block=512, track=3, extra_after=(), watches=(), main=None, tap_track=None, midiout=False):
    """Run audio through [tap] -> instrument -> Legato Creator.

    notes are MIDI events as (time s, status, data1, data2) or note tuples
    (start, end, note, vel). Returns (output stereo array, dumps dict, stdout).
    """
    main = main or MAIN
    events = []
    for n in notes:
        if len(n) == 4 and isinstance(n[1], int) and n[1] >= 128:
            events.append((int(round(n[0] * sr)), n[1], n[2], n[3]))
        else:
            t0, t1, note, vel = n
            events.append((int(round(t0 * sr)), 144, note, vel))
            events.append((int(round(t1 * sr)), 128, note, 0))
    events.sort(key=lambda e: (e[0], 0 if e[1] == 128 else 1))
    with tempfile.TemporaryDirectory() as d:
        inp = os.path.join(d, "in.f32")
        out = os.path.join(d, "out.f32")
        mid = os.path.join(d, "m.txt")
        wat = os.path.join(d, "watch.txt")
        mo = os.path.join(d, "midiout.txt")
        np.asarray(audio, dtype=np.float32).tofile(inp)
        with open(mid, "w") as f:
            for e in events:
                f.write("%d %d %d %d\n" % e)
        cmd = ["srate %d" % sr, "block %d" % block,
               "input %s 2" % inp, "output %s" % out, "midi %s" % mid,
               "midithru %d" % (1 if midithru else 0), "watchfile %s" % wat]
        if midiout:
            cmd.append("midiout %s" % mo)
        if tap:
            cmd.append("track %d" % (track if tap_track is None else tap_track))
            cmd.append("fx %s" % TAP)
        cmd.append("instrument")
        cmd.append("track %d" % track)
        cmd.append("fx %s" % main)
        fxn = 2 if tap else 1
        for k, v in (sliders or {}).items():
            cmd.append("slider %d %d %s" % (fxn, k, v))
        for w in watches:
            cmd.append("watch %d %s" % (fxn, w))
        cmd.append("run")
        for v in ("pdc_delay", "n_joined", "n_chord", "n_leap", "n_repeat",
                  "n_short", "n_range", "n_off", "n_unclear", "n_eased", "source", "tune"):
            cmd.append("dump %d %s" % (fxn, v))
        cmd.extend(a.replace("FX", str(fxn)) for a in extra_after)
        cf = os.path.join(d, "c.txt")
        with open(cf, "w") as f:
            f.write("\n".join(cmd) + "\n")
        r = subprocess.run([HOST, cf], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("host failed: " + r.stderr)
        y = np.fromfile(out, dtype=np.float32).reshape(-1, 2)
        dumps = {}
        for line in r.stdout.splitlines():
            parts = line.split()
            if len(parts) == 2:
                try:
                    dumps[parts[0]] = float(parts[1])
                except ValueError:
                    pass
        if midiout:
            with open(mo) as f:
                dumps["_midi"] = [tuple(int(v) for v in line.split()) for line in f if line.strip()]
            dumps["_midi_in"] = events
        watch = None
        if watches and os.path.exists(wat):
            watch = np.loadtxt(wat, ndmin=2)
        return y, dumps, r.stdout, watch


def aligned(y, sr=48000):
    """The output moved back by the look-ahead, so time t is the note's time."""
    n = int(np.floor(LOOKAHEAD * sr))
    return y[n:]


# ---- measurements ----------------------------------------------------------

def mono(x):
    return x[:, 0] + x[:, 1] if x.ndim == 2 else x


def rms_db(x, sr, t0, t1):
    seg = mono(x)[int(t0 * sr):int(t1 * sr)]
    return 10 * np.log10(np.mean(seg ** 2) + 1e-20)


def envelope_db(x, sr, step=0.005, win=0.02):
    m = mono(x)
    w = int(win * sr)
    s = int(step * sr)
    times, vals = [], []
    for i in range(0, len(m) - w, s):
        seg = m[i:i + w]
        times.append((i + w / 2) / sr)
        vals.append(10 * np.log10(np.mean(seg ** 2) + 1e-20))
    return np.array(times), np.array(vals)


def pitch_at(x, sr, t, fmin=60, fmax=1500, win=0.03):
    """Pitch in Hz of x around time t (YIN), or 0 when nothing is pitched."""
    m = mono(x)
    w = int(win * sr)
    i0 = int(t * sr - w / 2)
    if i0 < 0 or i0 + 2 * w > len(m):
        return 0.0
    seg = m[i0:i0 + 2 * w]
    taumax = int(sr / fmin)
    taumin = int(sr / fmax)
    taumax = min(taumax, w - 1)
    d = np.array([np.sum((seg[:w] - seg[tau:tau + w]) ** 2) for tau in range(taumax + 1)])
    cm = np.ones_like(d)
    cs = np.cumsum(d[1:])
    cm[1:] = d[1:] * np.arange(1, len(d)) / np.maximum(cs, 1e-20)
    tau = None
    for k in range(taumin, taumax):
        if cm[k] < 0.15:
            while k + 1 < taumax and cm[k + 1] < cm[k]:
                k += 1
            tau = k
            break
    if tau is None:
        k = int(np.argmin(cm[taumin:taumax])) + taumin
        if cm[k] > 0.35:
            return 0.0
        tau = k
    if 1 <= tau < len(cm) - 1:
        a, b, c = cm[tau - 1], cm[tau], cm[tau + 1]
        den = a - 2 * b + c
        if den > 0:
            tau = tau + 0.5 * (a - c) / den
    return sr / tau


def cents(f, ref):
    return 1200 * np.log2(f / ref) if f > 0 else float("nan")


def band_db(x, sr, t0, t1, f, width=0.012):
    """Energy at frequency f (within +-width of it) between t0 and t1, in dB."""
    seg = mono(x)[int(t0 * sr):int(t1 * sr)]
    seg = seg * np.hanning(len(seg))
    spec = np.abs(np.fft.rfft(seg)) ** 2
    freqs = np.fft.rfftfreq(len(seg), 1 / sr)
    sel = np.abs(freqs - f) <= max(f * width, 2 * sr / len(seg))
    return 10 * np.log10(np.sum(spec[sel]) + 1e-20)


def highband_db(x, sr, t0, t1, cutoff=6000):
    seg = mono(x)[int(t0 * sr):int(t1 * sr)]
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
    freqs = np.fft.rfftfreq(len(seg), 1 / sr)
    return 10 * np.log10(np.sum(spec[freqs >= cutoff]) + 1e-20)


# ---- reporting ---------------------------------------------------------------

class Suite:
    def __init__(self, name):
        self.name = name
        self.passed = 0
        self.failed = 0
        self.say = bool(os.environ.get("LC_SAY"))

    def check(self, ok, what):
        if ok:
            self.passed += 1
            if self.say:
                print("  ok   " + what)
        else:
            self.failed += 1
            print("  FAIL " + what)

    def done(self):
        print("%d passed, %d failed" % (self.passed, self.failed))
        return 1 if self.failed else 0
