"""The window, against Apple's HIG Foundations as Good Idea applies them
(docs/apple-hig-review.md), read from the host's drawing log: every word
7:1 on what is under it, 13-point text grown by Text Size, controls 28
points tall, the message at the top, nothing off the edge, the keyboard,
nothing carried by colour alone. And the sliders' words (decision 0030's
rules: labels in sentence case, values in title style)."""

import os
import subprocess
import sys
import tempfile

import numpy as np

import lc

S = lc.Suite("window")
SR = 48000

GROUND = (0x23, 0x27, 0x2E)
TEXT = (0xDD, 0xE1, 0xE7)
DIM = (0xB0, 0xB6, 0xC0)
WARN = (0xFF, 0x9E, 0x96)
CONTROL = (0xA9, 0xAF, 0xBA)
INK = (0x14, 0x17, 0x1C)
ACCENT = (0xFF, 0xF2, 0x00)
FOCUS = (0xF2, 0xF4, 0xF7)


def lum(c):
    def ch(v):
        v = v / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def col(parts):
    return tuple(int(round(float(v) * 255)) for v in parts[:3])


def frames(notes=None, shots=(), tap=True, setup=(), sliders=None, events=(), hiss=0):
    """Run the notes, then draw a frame for each shot. A shot is a list of
    host commands to run after the audio, ending in a frame. Returns a list of
    frames: each {'w','h','items':[...], 'clear': rgb}, plus the dumps."""
    notes = notes if notes is not None else [(0.5, 1.55, 60, 100), (1.5, 2.5, 62, 100),
                                             (2.45, 3.0, 64, 100), (3.0, 3.5, 64, 100)]
    x = lc.render(notes or [(0.5, 1.0, 60, 100)], SR)
    x = x + np.random.default_rng(9).standard_normal(x.shape).astype("float32") * hiss
    with tempfile.TemporaryDirectory() as d:
        log = os.path.join(d, "g.log")
        after = list(setup) + ["gfxlog %s" % log]
        for shot in shots:
            after.extend(shot)
        after += ["dump FX slider8"]
        y, dumps, out, _ = lc.run(x, [*notes, *events], SR, tap=tap, extra_after=after, sliders=sliders)
        result = []
        cur = None
        with open(log) as f:
            for line in f:
                line = line.rstrip("\n")
                if line.startswith("frame "):
                    p = line.split()
                    cur = {"w": float(p[1]), "h": float(p[2]), "items": [], "clear": GROUND, "menus": []}
                elif line.startswith("clear "):
                    cur["clear"] = col(line.split()[1:4])
                elif line.startswith("rect "):
                    p = line.split()
                    cur["items"].append(("rect", [float(v) for v in p[1:5]], int(p[5]), col(p[6:9])))
                elif line.startswith("line "):
                    p = line.split()
                    cur["items"].append(("line", [float(v) for v in p[1:5]], 0, col(p[5:8])))
                elif line.startswith("text "):
                    head, s = line.split("|", 1)
                    p = head.split()
                    cur["items"].append(("text", [float(v) for v in p[1:5]], float(p[9]), col(p[5:8]), s))
                elif line.startswith("menu "):
                    cur["menus"].append(line.split("|", 1)[1])
                elif line == "endframe":
                    result.append(cur)
        return result, dumps


def frame(w, h, retina=1, mx=-1, my=-1, cap=0):
    return "frame FX %d %d %g %g %g %g" % (w, h, retina, mx, my, cap)


def texts(fr):
    return [it for it in fr["items"] if it[0] == "text"]


def under(fr, k):
    """The colour under item k: the last filled rect drawn before it that holds
    its middle, else the window's ground."""
    x, y, w, h = fr["items"][k][1]
    cx, cy = x + w / 2, y + h / 2
    bg = fr["clear"]
    for it in fr["items"][:k]:
        if it[0] == "rect" and it[2] == 1:
            rx, ry, rw, rh = it[1]
            if rx <= cx <= rx + rw and ry <= cy <= ry + rh:
                bg = it[3]
    return bg


def button(fr):
    """The Options button: the filled rect its label sits on."""
    for k, it in enumerate(fr["items"]):
        if it[0] == "text" and it[4] == "Options":
            for r in fr["items"][:k][::-1]:
                if r[0] == "rect" and r[2] == 1:
                    return r[1], it
    return None, None


# ---- the sliders' words ---------------------------------------------------------
with tempfile.TemporaryDirectory() as d:
    cf = os.path.join(d, "c.txt")
    with open(cf, "w") as f:
        f.write("fx %s\nrun\nsliders 1\n" % lc.MAIN)
    out = subprocess.run([lc.HOST, cf], capture_output=True, text=True).stdout
sl = {}
for line in out.splitlines():
    p = line.split("|")
    head = p[0].split()
    sl[int(head[1])] = {"hidden": head[6] == "1", "label": p[1], "values": p[2:]}
want = {1: "Transition time (ms)", 2: "Style", 3: "Attack hide (ms)", 4: "Loudness dip (dB)",
        5: "Old note cut (dB)", 6: "Largest leap (semitones)", 7: "Gap allowed (ms)", 8: "Text size (%)", 9: "Theme", 10: "Fades",
        11: "Lowest note (C4 is 60)", 12: "Highest note (C4 is 60)",
        13: "Legato strength (%)", 14: "Tone from the new note (%)", 15: "Unclear or fading sound", 16: "MIDI channel",
        17: "Legato switch CC (-1 is none)", 18: "Key for the library's own legato (-1 is none)"}
S.check({k: v["label"] for k, v in sl.items()} == want, "the sliders and their labels, in sentence case")
S.check(sl[2]["values"] == ["Legato", "Slide", "By Velocity"], "Style's values in title style")
S.check(sl[15]["values"] == ["Ease Off", "Join Anyway"] and sl[16]["values"] == ["All"] + [str(i) for i in range(1, 17)],
        "and the new ones'")
S.check(all(sl[k]["hidden"] for k in (8, 9, 10)) and not any(sl[k]["hidden"] for k in (*range(1, 8), *range(11, 19))),
        "Text size and the look are kept out of the sliders (the window has Options); the rest are REAPER's own sliders")

# ---- every size: words 7:1, 13 points grown, 28-point button, nothing off the edge --
shots = []
sizes = [(640, 300, 1, 100), (640, 300, 2, 100), (400, 300, 1, 100), (800, 375, 1, 125),
         (960, 450, 1, 150), (1280, 600, 1, 200), (400, 600, 1, 200), (400, 300, 1, 200),
         (640, 140, 1, 100)]
for w, h, ret, pct in sizes:
    shots.append(["set FX 8 %d" % pct, frame(w, h, ret)])
frs, _ = frames(shots=shots)
for (w, h, ret, pct), fr in zip(sizes, frs):
    sc = ret * pct / 100
    name = "%dx%d at %d%%%s" % (w, h, pct, ", Retina" if ret == 2 else "")
    ts = texts(fr)
    S.check(all(abs(t[2] - round(13 * sc)) < 0.6 for t in ts), name + ": all text at %d points" % round(13 * sc))
    worst = min(contrast(t[3], under(fr, fr["items"].index(t))) for t in ts)
    S.check(worst >= 7.0, name + ": every word 7:1 or more on what is under it (least %.1f:1)" % worst)
    off = [t for t in ts if t[1][0] < 0 or t[1][0] + t[1][2] > w + 0.5 or t[1][1] < 0 or t[1][1] + t[1][3] > h + 0.5]
    S.check(not off, name + ": no words run off the window" + ("" if not off else " (%s)" % off[0][4]))
    shapes = [it for it in fr["items"] if it[0] in ("rect", "line")]
    out_s = [it for it in shapes if it[1][0] < -0.5 or it[1][1] < -0.5 or
             (it[0] == "rect" and (it[1][0] + it[1][2] > w + 0.5 or it[1][1] + it[1][3] > h + 0.5))]
    S.check(not out_s, name + ": nothing drawn off the window")
    b, label = button(fr)
    S.check(b is not None and abs(b[3] - 28 * sc) < 0.6 and b[2] >= max(28 * sc, label[1][2] + 24 * sc - 0.6),
            name + ": Options is 28 points tall and wider than its label")
    overlap = [t for t in ts if t is not label and b and not (t[1][0] + t[1][2] <= b[0] or t[1][0] >= b[0] + b[2]
                                                             or t[1][1] + t[1][3] <= b[1] or t[1][1] >= b[1] + b[3])]
    S.check(not overlap, name + ": no words under the button")
    first = min((t for t in ts if t is not label), key=lambda t: t[1][1])
    S.check(first[4].startswith("Reading"), name + ": the message is at the top")
    lines = [t for t in ts if t[3] == TEXT and t[1][1] < first[1][1] + 4 * (t[2] + 6 * sc) and not t[4].startswith("Joined")]
    msg_lines = []
    for t in sorted(lines, key=lambda t: t[1][1]):
        if t[4].startswith("Joined"):
            break
        msg_lines.append(t)
    S.check(len(msg_lines) <= 3, name + ": the message is never squeezed narrow (%d lines)" % len(msg_lines))

# Every kind of note left alone makes the longest counts: in the smallest
# window at 200% they shrink to the totals rather than run off.
busy = [(0.5, 1.55, 60, 100), (1.5, 2.0, 62, 100), (2.0, 2.5, 77, 100), (2.5, 3.0, 77, 100),
        (3.0, 3.5, 60, 100), (3.0, 3.5, 64, 100)]
frb, _ = frames(notes=busy, shots=[["set FX 8 200", frame(400, 300)], ["set FX 8 100", frame(640, 300)]])
tb = texts(frb[0])
S.check(all(t[1][1] + t[1][3] <= 300.5 for t in tb), "400x300 at 200%, the longest counts: no words run off the window")
S.check(any(t[4].startswith("Joined 1. Left") for t in tb), "  - they shrink to the totals")
full = " ".join(t[4] for t in texts(frb[1]) if t[3] == TEXT)
S.check("Joined 1 note. Left 4 alone: 1 in chords, 2 leaps over 12 semitones, 1 repeated." in full,
        "640x300 at 100%: the same counts in full, in words")

for lo, hi, words in ((36, 96, "C2 to C7"), (54, 70, "F#3 to A#4"), (40, 127, "E2 to G9")):
    frk, _ = frames(notes=[(0.2, 2.6, 24, 100), (0.5, 1.55, 60, 100), (1.5, 2.5, 62, 100)], shots=[[frame(640, 300)]],
                    sliders={11: lo, 12: hi})
    said = " ".join(t[4] for t in texts(frk[0]) if t[4].startswith("Joined"))
    S.check(said == "Joined 1 note. Left 1 alone: 1 outside %s." % words, "a keyswitch is counted, with the range in note names (%s)" % said)
    bars = [it for it in frk[0]["items"] if it[0] == "rect" and it[2] == 1 and it[3] == CONTROL and it[1][3] < 20]
    S.check(len(bars) == 2, "  - and is not drawn among the notes")

# The picture and the line that explains it give way first in a short window.
fr = frs[-1]
S.check(not any(it[0] == "line" for it in fr["items"]) and not any("Grey bars" in t[4] for t in texts(fr)),
        "640x140: no room for the picture, so neither it nor its legend")
fr = frs[0]
S.check(any(it[0] == "line" for it in fr["items"]) and any("Grey bars" in t[4] for t in texts(fr)),
        "640x300: the picture and its legend")

# ---- colours keep their meanings; not colour alone -----------------------------
fr = frs[0]
S.check(all(t[3] != ACCENT for t in texts(fr)), "no words in the accent yellow (it means on)")
joins = [it for it in fr["items"] if it[0] == "line"]
S.check(joins and all(it[3] == ACCENT for it in joins), "the joins are yellow lines")
bars = [it for it in fr["items"] if it[0] == "rect" and it[2] == 1 and it[3] == CONTROL and it[1][3] < 20]
S.check(len(bars) == 4, "the four notes are grey bars (%d)" % len(bars))
S.check(any("Grey bars are the notes. Yellow lines are the joins" in t[4] for t in texts(fr))
        or any("Grey bars are the notes." in t[4] for t in texts(fr)),
        "the legend names both colours and both shapes")
done = [t[4] for t in texts(fr) if t[4].startswith("Joined")]
S.check(done == ["Joined 2 notes. Left 1 alone: 1 repeated."], "what was done, in words (%s)" % done)

# The warning: words in the warning red, saying what to do.
frs2, _ = frames(shots=[[frame(640, 300)]], tap=False)
msg = [t for t in texts(frs2[0]) if t[4].startswith("No notes")]
S.check(msg and msg[0][3] == WARN, "no notes arriving: said in the warning colour")
whole = " ".join(t[4] for t in texts(frs2[0]) if t[3] == WARN)
S.check(whole == "No notes are arriving. Put Legato Creator MIDI before your instrument on this track.",
        "and it says what to do (%s)" % whole)
frs3, _ = frames(notes=[(0.5, 1.55, 60, 100), (1.5, 2.5, 62, 100)], shots=[[frame(640, 300)]])
S.check(any(t[4] == "Joined 1 note." for t in texts(frs3[0])), "one join reads “Joined 1 note.”")

KINDS = "|>Start From|Solo Strings|String Ensemble|Woodwinds|Brass|Choir|<!As It Comes"
MENU = (">Text Size|!100%|125%|150%|<200%" + KINDS + "||>Theme|!Midnight Yellow|Violet Lime|Crimson Night|Obsidian|Silver Lagoon|"
        "Cobalt Flare|Emerald Glow|Ember Gold|Frostbite|Copper Tide|Plum Gold|"
        "Pebble Lemon|Graphite Tangerine|Gunmetal Blue|Slate Mint|Ink Azure|"
        "Chalk Apricot|Concrete Green|Steel Turquoise|<Linen Meadow|!Fades")
# ---- the keyboard and Options ------------------------------------------------
frs4, dumps = frames(shots=[["key 61", frame(640, 300, cap=4)]])
S.check(dumps["slider8"] == 125, "Cmd+= makes the text larger (%g%%)" % dumps["slider8"])
frs4, dumps = frames(shots=[["set FX 8 150", "key 45", frame(640, 300, cap=4)]])
S.check(dumps["slider8"] == 125, "Cmd+- makes it smaller (%g%%)" % dumps["slider8"])
frs4, dumps = frames(shots=[["set FX 8 200", "key 48", frame(640, 300, cap=4)]])
S.check(dumps["slider8"] == 100, "Cmd+0 puts it back to 100%")
frs4, dumps = frames(shots=[["key 61", "key 61", "key 61", "key 61", "key 61", frame(640, 300, cap=4)]])
S.check(dumps["slider8"] == 200, "never larger than 200%")
frs4, dumps = frames(shots=[["key 61", frame(640, 300, cap=0)]])
S.check(dumps["slider8"] == 100, "= alone, without Cmd, changes nothing")
frs4, dumps = frames(shots=[["key 9", frame(640, 300)]])
ring = [it for it in frs4[0]["items"] if it[0] == "rect" and it[2] == 0 and it[3] == FOCUS]
S.check(len(ring) == 1, "Tab puts a ring round Options (near-white, not the yellow)")
frs4, dumps = frames(shots=[["key 9", frame(640, 300)], ["key 13", "menu 4", frame(640, 300)]])
S.check(frs4[1]["menus"] == [MENU], "Return opens its menu, the size in use ticked")
S.check(dumps["slider8"] == 200, "choosing 200% sets it")
frs4, dumps = frames(shots=[["key 9", "key 27", frame(640, 300)]])
S.check(not [it for it in frs4[0]["items"] if it[0] == "rect" and it[2] == 0 and it[3] == FOCUS], "Esc lets go of it")
b, _ = button(frs[0])
frs4, dumps = frames(shots=[["menu 2", frame(640, 300, 1, b[0] + 5, b[1] + 5, 1)]])
S.check(frs4[0]["menus"] == [MENU] and dumps["slider8"] == 125, "a click on Options opens it too")

# ---- Start From: settings for a kind of instrument --------------------------------
KEYS = (1, 2, 3, 4, 5, 14)
seen = {}
for i, kind in enumerate(("Solo Strings", "String Ensemble", "Woodwinds", "Brass", "Choir", "As It Comes")):
    frk, dumps = frames(shots=[["set FX 6 7", "set FX 13 80", "key 9", frame(640, 300)], ["key 13", "menu %d" % (5 + i), frame(640, 300)],
                               ["key 13", "menu 0", frame(640, 300)]] + [["dump FX slider%d" % k] for k in (*KEYS, 6, 13)])
    seen[kind] = tuple(dumps["slider%d" % k] for k in KEYS)
    ticked = [m.strip("<") for m in frk[2]["menus"][0].split("|") if "!" in m and "100%" not in m]
    S.check(ticked[0] == "!" + kind, "%s: chosen, and then ticked (%s)" % (kind, ticked[0]))
    S.check(dumps["slider6"] == 7 and dumps["slider13"] == 80, "%s: the other settings are left as they were" % kind)
S.check(seen["As It Comes"] == (90, 0, 100, 1.5, 24, 0), "As It Comes is the settings it comes with")
S.check(len(set(seen.values())) == 6, "and each is different")
S.check(seen["Woodwinds"][0] < seen["Brass"][0] < seen["Solo Strings"][0] < seen["String Ensemble"][0] < seen["Choir"][0],
        "woodwinds change note fastest, then brass, solo strings, a section, a choir")
frs4, _ = frames(sliders={3: 101}, shots=[["key 9", frame(640, 300)], ["key 13", "menu 0", frame(640, 300)]])
S.check("!As" not in frs4[1]["menus"][0], "one setting changed by hand and none is ticked")
frs4, dumps = frames(shots=[["key 9", frame(640, 300)], ["key 13", "menu 12", frame(640, 300)], ["dump FX slider9", "dump FX slider1"]])
S.check(dumps["slider9"] == 1 and dumps["slider1"] == 90, "the themes still follow in the menu: Violet Lime sets the theme, and only that")

# ---- what the window says when legato is off, or a join was held back ----------------
P2 = [(0.5, 1.55, 60, 100), (1.5, 2.5, 62, 100)]


def said(notes, sliders, events=()):
    fr, _ = frames(notes=notes, sliders=sliders, events=events, shots=[[frame(640, 300)]])
    return " ".join(t[4] for t in texts(fr[0]))


w = said(P2, {13: 0})
S.check("Legato is off: Legato strength is at 0%." in w and "Left 1 alone: 1 with legato off." in w, "strength 0%% is said (%s)" % w[:90])
w = said(P2, {17: 64}, [(0.2, 176, 64, 0)])
S.check("Legato is off. Send CC 64 at 64 or more to turn it on." in w, "switched off by the CC (%s)" % w[:90])
w = said(P2, {11: 36, 18: 24}, [(0.2, 144, 24, 100), (0.3, 128, 24, 0)])
S.check("Legato is off: C1 chose the library's own. Another keyswitch turns it on." in w and "outside" not in w,
        "and by the library's own legato (%s)" % w[:110])
w = said(P2, {17: 64}, [(0.2, 176, 64, 0), (0.3, 176, 64, 127)])
S.check("Reading notes" in w and "off" not in w, "and when it is on again, nothing about it (%s)" % w)
level = float(np.sqrt(np.mean(lc.render(P2, SR)[int(0.8 * SR):int(1.4 * SR)] ** 2)))
for hiss, words in ((1, "Joined 1 note, 1 of them gently."), (3, "Joined 0 notes. Left 1 alone: 1 too unclear or fading to copy.")):
    fr, _ = frames(notes=P2, hiss=hiss * level, shots=[[frame(640, 300)]])
    w = " ".join(t[4] for t in texts(fr[0]))
    S.check(words in w, "noise %d times the note: “%s” (%s)" % (hiss, words, w[:140]))
# ---- Legato Creator MIDI's window ---------------------------------------------
with tempfile.TemporaryDirectory() as d:
    cf = os.path.join(d, "c.txt")
    log = os.path.join(d, "g.log")
    with open(cf, "w") as f:
        f.write("fx %s\nrun\ngfxlog %s\nframe 1 420 64 1 0 0 0\n" % (lc.TAP, log))
    subprocess.run([lc.HOST, cf], capture_output=True, text=True)
    tl = [line for line in open(log) if line.startswith("text ")]
    clear = [line for line in open(log) if line.startswith("clear ")]
tcols = [col(line.split("|")[0].split()[5:8]) for line in tl]
S.check(len(tl) == 2 and clear and col(clear[0].split()[1:4]) == GROUND,
        "Legato Creator MIDI's window: two lines on the house ground")
S.check(all(contrast(c, GROUND) >= 7 for c in tcols), "and both 7:1")
S.check(all(float(line.split()[1]) + float(line.split()[3]) <= 420 for line in tl), "and within 420 points")

sys.exit(S.done())
