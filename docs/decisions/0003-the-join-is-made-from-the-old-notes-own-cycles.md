# 0003. The join is made from the old note's own cycles (TD-PSOLA)

Taken 2026-12-02. Stands.

## Context

The join has to be "the same sound as the library". A library's true
legato plays a recorded transition (docs/LEGATO.md); here there is none,
only the two notes as the library plays them.

## Decision

The end of the old note is cut into pieces two of its own cycles long, each
centred one cycle after the last (pitch-synchronous overlap-add, TD-PSOLA).
Laid back down one cycle apart, it is the old note, sample for sample;
closer together it is higher, further apart lower - and because every piece
is the instrument's own waveform, its tone colour (where its resonances
sit) stays put, as an instrument's does when it changes note.

- The copy starts in step with the old note (the same audio, so the
  crossfade into it is 8 ms and inaudible), and follows it while it lasts;
  past the end of what can be copied, it goes back and forth over the last
  80 ms, a whole cycle at a time, so it neither freezes on one cycle nor
  clicks.
- Its pitch moves along a raised-cosine curve: for Legato in the middle
  half of the transition, for Slide all of it; 70% of the transition comes
  before the new note-on, so the new pitch arrives on the note.
- Its loudness moves from the old note's to the new note's (measured), with
  the *Loudness dip* in the middle.
- It covers the new note's attack for *Attack hide*, then hands over to the
  new note's own sound with a 30 ms equal-power crossfade.
- Notes too quick for their own hide (a run) keep the copy going from note
  to note; the run is one copied line until a note is long enough to hand
  over.
- What can be copied: from Attack hide after the old note started (or its
  back half, if shorter) to 3 ms before it ends or the new note starts.
  Less than four cycles or 20 ms of that, and the note is left alone,
  counted as "after a note too short to copy".

## Alternatives

- **Crossfade only** ("fake legato"): the pitch jumps and both notes are
  heard at once through the fade - the thing people dislike.
- **Resampling the old note** (a varispeed glide): changes the tone colour
  with the pitch (an octave up sounds like a smaller instrument) and runs
  out of audio going up.
- **Phase vocoder**: works on any sound, but smears it in time and gives a
  gliding single voice a phasey, "underwater" quality; for one pitched
  voice PSOLA is the usual choice, and it is cheap enough for EEL2.
- **Pitch-bending the new note**: needs the instrument to respond to pitch
  bend, and keeps its attack.
