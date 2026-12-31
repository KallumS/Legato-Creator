# Legato Creator

Legato for sample libraries that don't have it - made from the library's
own sound, in REAPER.

Orchestral libraries are judged on their legato: how one note of a line
flows into the next. A library without good legato plays every note as a
new note - each with its own bow scratch or tongued start, the old note
ringing on underneath if the notes overlap. Legato Creator sits after the
instrument and, wherever your MIDI makes a legato line, joins the notes
the way a legato patch does: the old note glides into the new one, the new
note's attack is hidden, the loudness carries across, and the old note
stops ringing.

It does it with **the instrument's own sound**: the glide is the end of the
old note, cut into single cycles of its own waveform and laid back down at
the new spacing, so its tone colour stays the instrument's. Nothing is
borrowed from another library.

[`docs/LEGATO.md`](docs/LEGATO.md) is the research behind it: what legato
is on real instruments, how sample libraries record and script it (true
legato, transition samples, velocity speeds, the delay), why some
libraries' legato is poor, and how each part of a legato patch maps to what
Legato Creator does.

## Two plug-ins, one each side of the instrument

```
  MIDI ─► Legato Creator MIDI ─► your instrument ─► Legato Creator ─► out
```

- **Legato Creator MIDI** goes *before* the instrument. It changes nothing;
  it passes your notes on to Legato Creator, because most instruments
  (Kontakt among them) don't pass MIDI through.
- **Legato Creator** goes *after* the instrument. It does the work.

They find each other by track - nothing to set. If your instrument does
pass its MIDI on, Legato Creator can work on its own, but use both anyway:
it is the reliable way.

## What you'll hear

Take C4 held into D4, the notes overlapping a little, on a strings patch
with no legato:

- **Before**: C4, then a second bow stroke starting D4 - a scratch, a swell
  - with C4's release ringing on under it for half a second.
- **After**: C4 bends up into D4 over about 45 ms, the new pitch arriving
  within about 5 ms of D4's note-on, a touch quieter in the middle of the change as a
  real one is. D4's own scratch is gone (30 dB quieter, measured), and 100
  ms later D4's own sustain takes over, at D4's own loudness. C4's ringing
  under it is 23-24 dB quieter at its own harmonics; D4's are untouched.

A note is joined to the one before when it's a line, as a legato patch
decides it: one note held (or just released - within *Gap allowed*), a
different note, no more than an octave away. **Chords, notes struck
together, repeated notes, leaps over the octave and notes after a rest are
left as the instrument plays them.** The window counts both.

"Struck together" means within 35 ms. A chord rolled more slowly than that
looks like a line at its first note, and that note may be joined. All Notes
Off and All Sound Off end the phrase: the next note starts a new one.

Fast runs work: a run of eight 100 ms notes is joined all the way, every
note in tune, every attack 21 dB or more quieter.

A join sounds the same whenever it falls, and is as loud as the note it goes
to: within 1 dB, at every interval measured, up to two octaves.

## The settings

| | |
| --- | --- |
| **Transition time** | How long a change of note takes, 20-250 ms. 90 ms is a natural finger change on strings; shorter for runs and woodwinds, longer for a lazier join. |
| **Style** | **Legato** - the pitch changes in the middle of the transition, like a finger or a slur. **Slide** - it moves the whole way, two and a half times as long: an audible portamento, settling on the new pitch about 25-40 ms after its note-on. A slide is at its longest, about 300 ms, from a Transition time of 123 ms up; a longer one could only arrive late. **By Velocity** - soft notes (under 64) slide; harder ones are quicker the harder you play, as in many libraries. |
| **Attack hide** | How long the copy covers the new note before handing over to its own sound, 30-300 ms. Long enough to hide the library's attack: 100 ms suits most strings; longer for slow-swelling patches. |
| **Loudness dip** | How much quieter the middle of a change is, 0-6 dB. |
| **Old note cut** | How far the old note's ringing under the new one is taken down, 0-40 dB. 0 leaves the library's release as it is. |
| **Largest leap** | The widest interval that's joined, 1-24 semitones. Past an octave down, the join gets darker as well as lower. Wider leaps are left as separate notes. |
| **Gap allowed** | How long after the last note ends a new note still counts as joined, 0-250 ms. Longer than that is a rest. |
| **Lowest note**, **Highest note** | The instrument's playable range, as MIDI note numbers (C4 is 60; in Kontakt that key is called C3). Notes outside it are taken for keyswitches: they still reach the instrument, but play no part in the line. As it comes, every note counts as music. |
| **Legato strength** | How much of the join is made, 0-100%. It shortens the glide and eases off the attack hiding, the dip and the old note cut together. At 50% the new note's attack is 6 dB quieter instead of 25 and the old note's ringing 12 dB quieter instead of 23. Turn it down for a patch that is nearly good enough by itself. 0% is the instrument untouched. |
| **Tone from the new note** | How far the join takes on the new note's tone before handing over to it, 0-100%. Try it where the two notes differ - a wide interval, soft into loud. The glide itself is still the old note's sound. |
| **Unclear or fading sound** | **Ease Off** - where the old note is too noisy to copy, or is dying away (plucked, struck or short notes), the join is made more gently or left out. **Join Anyway** - joins it regardless. |
| **MIDI channel** | Which channel's notes are the line. All, or one. |
| **Legato switch CC** | A controller that turns joining on (64 or more) and off (under 64), for passages you want left alone. -1 is none. Put it a little before the note it is for. |
| **Key for the library's own legato** | If your library has a legato of its own on a keyswitch, that key's note number. While it is chosen, Legato Creator stays out of the way; the next keyswitch outside the playable range brings it back, so set *Lowest note* or *Highest note* too. -1 is none. |

Every setting is a REAPER slider, so it can be automated - a passage of
slides, a run with a shorter transition.

## The window

At the top, where the notes are coming from - or, in red, that none are,
and what to do. Then what it has done since you pressed play: "Joined 12
notes. Left 3 alone: 2 in chords, 1 leap over 12 semitones." Then the
last six seconds you heard: the notes as grey bars, each join as a yellow
line showing the glide it made. "3 of them gently" means the sound was hard to
copy, so less of the join was made (see *Unclear or fading sound*). When
something has switched legato off, the top line says what, and how to turn it
back on.

**Options → Start From** sets the sliders for a kind of instrument, to go on
from by ear:

| | Transition | Style | Attack hide | Dip | Old note cut | New note's tone |
| --- | --- | --- | --- | --- | --- | --- |
| **Solo Strings** | 110 ms | By Velocity | 110 ms | 1.5 dB | 24 dB | 50% |
| **String Ensemble** | 140 ms | Legato | 160 ms | 1 dB | 16 dB | 50% |
| **Woodwinds** | 50 ms | Legato | 70 ms | 1 dB | 24 dB | 50% |
| **Brass** | 80 ms | Legato | 110 ms | 3 dB | 20 dB | 50% |
| **Choir** | 180 ms | Legato | 180 ms | 0.5 dB | 16 dB | 50% |
| **As It Comes** | 90 ms | Legato | 100 ms | 1.5 dB | 24 dB | 0% |

It moves those six sliders once and leaves the rest alone; the one your sliders
match is ticked. These are reasoned starting points, not yet tuned by ear.

**Options → Text Size** at the top right makes the window's words larger, up
to 200%; Cmd+= and Cmd+- (Ctrl on Windows) do the same, Cmd+0 puts it back.
Tab puts a ring round the button, Return opens it, Esc lets go. A plug-in
window can't make itself bigger, so if you grow the text, grow the window
too: in a small window the picture and the smaller print give way first.

- **Options → Theme**: the window in any of Kalibre's twenty colour themes:
  Midnight Yellow (as it always was), Violet Lime, Crimson Night, Obsidian,
  Silver Lagoon, Cobalt Flare, Emerald Glow, Ember Gold, Frostbite, Copper
  Tide, Plum Gold, Pebble Lemon, Graphite Tangerine, Gunmetal Blue, Slate
  Mint, Ink Azure, Chalk Apricot, Concrete Green, Steel Turquoise and Linen
  Meadow. Silver Lagoon, Pebble Lemon, Chalk Apricot, Concrete Green and Linen
  Meadow are the light ones.
- What a click changes in the window passes from how it was to how it is,
  instead of jumping. **Fades** in the same menu turns them off.

## Timing

Legato Creator looks 250 ms ahead - that's how its glide can start before
the new note and arrive right on it - and tells REAPER, which plays the
track 250 ms early to make up for it. On playback and render it's in time
with everything else; **playing live through it, you'll hear it 250 ms
late**, as with legato libraries that are timed for their own transitions.
Record your part first, or bypass it while you play.

## What it can't do

- **It can't invent sounds the library never made.** The join is the old
  note's sound moved to the new pitch, which is most of what a real slur
  is, but not the extra noise of one - a bow's grind on a shift, a brass
  lip's blip.
- **Big leaps** (towards an octave) are the old note's tone at the new pitch
  for the length of the join; the shorter the join, the less you notice.
- **Semitones**: the two notes are too close for their lowest frequencies
  to be told apart, so the old note's fundamental rings on as the library
  plays it; from its second harmonic up it's cut.
- **One line per track.** Chords and divisi are left alone; split lines
  onto their own tracks to have each joined.
- **Pitched, sustained instruments only.** Strings, winds, brass, voices.
  Not percussion, not plucked or struck instruments: those are left alone,
  unless you choose Join Anyway.
- **It hasn't been heard in REAPER yet.** Everything above was measured by
  running the plug-ins themselves against a stand-in library (see
  *Checking it*). How it sounds with your libraries is the real test -
  please say what you hear.

## Installing

Needs REAPER 6.74 or later (for `get_host_placement`, which lets the two
plug-ins find each other by track).

- **With ReaPack**: Extensions -> ReaPack -> Import repositories, paste
  `https://raw.githubusercontent.com/KallumS/Legato-Creator/HEAD/index.xml`,
  then Browse packages, find Legato Creator and Install.
- **By hand**: Options -> Show REAPER resource path in explorer/finder, go
  into `Effects/`, and put both files from this repository's `effects`
  folder there:

  ```
  Effects/
    Legato Creator.jsfx
    Legato Creator MIDI.jsfx
  ```

Then on the instrument's track: add **JS: Legato Creator MIDI** before the
instrument and **JS: Legato Creator** after it.

### If something goes wrong

**It says no notes are arriving.** Legato Creator MIDI isn't before the
instrument on the same track (or is bypassed). Put it first in the chain.

**Nothing is joined, and the library uses keyswitches.** Set *Lowest note*
(or *Highest note*, if they sit above) to the end of the instrument's
playable range. Otherwise a keyswitch counts as a note of the line, and one
held down makes everything a chord.

**Nothing is joined.** Check the count in the window: if it says your notes
were left alone "in chords", the notes start together or more than one is
held - legato is one line at a time. If it says nothing at all, the notes
have gaps longer than *Gap allowed*: overlap them slightly, as you would for
a legato library, or raise it.

**It says legato is off.** It names what turned it off: *Legato strength* at
0%, the *Legato switch CC*, or the key for the library's own legato.

**Notes are left alone as "too unclear or fading to copy".** The old note was
noisy, or dying away like a plucked one. If the join sounds fine to you anyway,
set *Unclear or fading sound* to Join Anyway.

**The join sounds late or early.** It's timed for playback; if you're
playing live through it, it's 250 ms late by design (see *Timing*).

## Checking it

```
tools/test.sh
```

builds a small JSFX host (`tools/host`, on WDL's EEL2 - the engine REAPER
runs JSFX on), renders a stand-in library from MIDI (every note with its
own scratchy attack, vibrato and a 400 ms release), runs it through the two
real plug-ins, and measures what comes out: the pitch path of each join,
the attack, the loudness, the old note's harmonics, every slider doing what
it says, which notes are joined and which aren't, MIDI passing through
untouched, and the window - every word 7:1 on what's under it, nothing off
the edge from 100% to 200%, the keys and the Options menu. 366 checks in
all. Every test was proved by breaking the code on purpose and watching it
fail (`tools/bite.sh`).
