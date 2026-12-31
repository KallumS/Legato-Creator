# Legato: what it is, how sample libraries do it, and how Legato Creator does it

Research done for Legato Creator on 2 December 2026. reaper.fm and most
vendors' pages are blocked from the container this was written in, so the
sources below were read through web-search excerpts; where a point is from
memory rather than a source, it says so.

## What legato is

Legato is playing notes joined, with no gap and no new start between them.
On a real instrument the join is the sound of the instrument *changing* note
while it keeps sounding:

- **Strings**: a finger goes down (or lifts) while the bow keeps moving.
  The pitch moves quickly but not instantly, often with a small dip in
  loudness and a brief rough patch; slower, or on a shift, the finger slides
  and the slide is heard (portamento). A bow change instead re-articulates.
- **Woodwinds and brass**: a slur. The air keeps going; the pitch moves
  through a short transition with the instrument's own colour (a "blip" on
  brass lip slurs).
- **Voice**: the vowel carries on and the pitch glides.

What a legato join is *not* is the new note's attack. That is the whole
problem with a patch that has no legato: every note is a fresh note, bow or
tongue starting from nothing, so a melody comes out as a string of separate
notes, and if the notes overlap you also hear the old note ringing on under
the new one.

## How sample libraries do it

### True legato: recorded transitions

The way libraries are judged is how well they do **true legato**: the
players record the transitions themselves. Spitfire describes it as
developers "recording the transitions between each and every note"
([Spitfire: What is legato in virtual instruments](https://support.spitfireaudio.com/en/articles/11816088-what-is-legato-in-virtual-instruments)).
A note played legato is then three pieces of audio:

1. the old note's sustain, which is cut;
2. a **transition sample** - the sound of going from that note to this one
   (recorded for each interval, up and down, often for each note it starts
   from);
3. the new note's sustain, faded in under the end of the transition.

Decent Sampler's developer guide describes exactly this: legato instruments
"generally consist of either two or three groups" - a sustain group, a
transition group, and optionally a sustain group after the transition
([Decent Sampler: How to implement true legato](https://decentsampler-developers-guide.readthedocs.io/en/1.12.9/topic-how-to-implement-true-legato.html)).
The SFZ tutorial explains why the third piece is usually a fade rather than
recorded with every transition: recording the full sustain after every
transition "adds greatly to the recording time, diskspace and RAM use", so
in most cases "it's possible to use transition samples which are short, then
fade in the regular sustain sample", and for wide-ranged instruments "it may
not be worthwhile to record every possible transition, and only record
transitions of up to one octave"
([SFZ: Legato](https://sfzformat.com/tutorials/legato)).

### The script that drives it

Around the samples is a script, and its rules are what make a legato patch
feel right or wrong:

- **One line at a time.** A legato patch is monophonic: a new note while
  one is held is a legato note, and the old one is silenced. Decent Sampler
  has triggers for this - `first` "only fires if no other notes are
  playing", `legato` "only fires if other notes are already playing" - and
  groups silence each other by tag; SFZ uses `trigger=legato` with `off_by`
  (both from the pages above).
- **Choosing the transition.** The script needs the note it came *from*:
  Decent Sampler's `previousNote` plays a sample only if the previous note
  matches, and `legatoInterval` (for example -2) only for a given interval.
- **Overlap means legato; a gap means a new note.** In most libraries you
  overlap the MIDI notes slightly to get legato; a gap re-articulates. Same
  note twice is a repetition, not a legato (libraries handle it as a rebow
  or retongue).
- **Velocity picks the speed or type.** Spitfire's intervals are "slow,
  hard, and run" transitions, selected by velocity and playing speed
  ([Spitfire: Legato insights](https://support.spitfireaudio.com/en/articles/11815898-legato-insights-legendary-low-strings-and-sparkling-woodwinds)).
  Cinematic Studio Strings uses three velocity bands - 0-64, 65-100,
  101-127 - for slow, medium and fast legato (user-uploaded copies of its
  manual; not the official document).
- **Fast runs** get their own short transitions, or the script shortens
  them, since a 100 ms note has no room for a 300 ms transition.

### The delay

A recorded transition starts when the key goes down, but the new pitch
arrives later - part way into the transition. So legato patches are *late*
by design, and you move their notes earlier to play in time. The copies of
the Cinematic Studio Strings manual give roughly 333 ms for slow legato,
250 ms for medium and 100 ms for fast, "determined by the velocity at which
you play each new legato note"; a Steinberg forum thread notes that
different articulations of one instrument range "from 0ms to up to even
330ms"
([Steinberg forum: articulation latency correction](https://forums.steinberg.net/t/feature-request-articulation-latency-correction/705760)).
Spitfire puts it the other way round: once the intervals are timed, "you
know how much negative delay to apply", which keeps them in time.

### Why some libraries' legato is poor

From the above, the weak points are predictable:

- **No transitions at all** - each note just starts. Every note has its
  attack; overlapping notes both sound.
- **"Fake" legato** - the script crossfades from the old note's sustain into
  the new note's, skipping the attack (sample start offset). No transition
  is heard; the pitch jumps, and a crossfade between two different pitches
  is heard as both at once.
- **Too few transitions** - one transition reused for several intervals and
  pitch-shifted, so it sounds wrong away from where it was recorded.
- **Badly timed transitions** - inconsistent delay, so lines rush and drag.
- **Seams** - the fade from the transition into the sustain is audible as a
  change of tone or loudness.

### Not from samples at all

Two other families of instrument make the join rather than play it back:

- **Modelling**. Eric Lindemann's Synful Orchestra builds phrases with
  "Reconstructive Phrase Modeling" (IEEE Signal Processing Magazine, 2007),
  using recordings as models in a form of additive synthesis, with "the
  emphasis on the transitions between notes" - for each instrument "there's
  a vocabulary of transitions"
  ([the paper's record](https://researchr.org/publication/Lindemann07-0/bibtex);
  [Mix magazine's profile](https://www.mixonline.com/live-sound/one-sine-wave-time-371942)).
- **Physical modelling** (Audio Modeling's SWAM instruments - from memory):
  the instrument is simulated, so a legato is just the simulation changing
  pitch while it plays.

## What this means for a plug-in after the instrument

A plug-in that comes *after* a library sees only the audio the library
plays. It cannot get the library's missing transition samples. What it can
do, in the library's own sound:

| What a legato patch does | What Legato Creator does |
| --- | --- |
| Monophonic: new note while one is held is legato | The same rule, read from the MIDI: one note held (or released within *Gap allowed*), a different pitch, within *Largest leap*. Chords, notes struck together (within 35 ms), repeats and longer leaps are left alone. |
| Plays a transition sample | Makes one: the end of the old note, cut into single cycles of its own waveform and laid back down closer together or further apart (pitch-synchronous overlap-add, TD-PSOLA - Moulines and Charpentier, 1990, from memory). The pitch glides along a curve; the tone colour stays the instrument's, because each cycle is the instrument's own. |
| Fades from transition into the new sustain | The copy covers the new note's attack (*Attack hide*), then crossfades into the new note's own sustain, matched to its loudness and its exact pitch (both measured, so a library that is out of tune or plays an octave from the written note still lands right). |
| Velocity picks slow or fast | *Style*: Legato (pitch changes in the middle of the transition), Slide (moves the whole way: portamento), By Velocity (soft notes slide, harder ones are quicker). |
| Moves into the new note's tone | *Tone from the new note*: a copy of the new note's own sustain takes over from the old note's once the new pitch has arrived. |
| Has settings for each instrument | *Start From*, in Options. |
| Silences the old note | Cuts the old note's ringing at its own harmonics only, where the new note has none (*Old note cut*). |
| A small dip in loudness at the change | *Loudness dip*. |
| Negative delay to stay in time | Looks 250 ms ahead and reports it to REAPER, which plays the track that much early; the new pitch arrives on the note-on, as a well-timed library's does. |

What it cannot do: invent a sound the library never made. The transition
is the old note's sound moved in pitch, which is what a real slur mostly
is, but not the extra noise of a real one (a bow's grind on a shift, a
brass "blip"). Large leaps (an octave) are the old note's tone at the new
pitch for the length of the join. And it can only clean what can be told
apart: two notes a semitone apart share their lowest frequencies too
closely to separate, so the old note's fundamental is left; from the second
harmonic up it is cut.

## Why it reads the MIDI rather than listening for notes

The audio came from MIDI, so the MIDI says - exactly, to the sample - which
note starts when, which notes are held together, and how hard each was
played. Guessing that from the audio (onset and pitch detection) would get
it wrong in exactly the places legato matters: notes that overlap, fast
runs, chords. Legato Creator does listen to the audio for what MIDI cannot
say: the instrument's real pitch and loudness at each join. See
[decision 0002](decisions/0002-notes-from-the-midi-sound-from-the-audio.md).
