# 0006. Where a join is made

Taken 2026-12-02. Stands.

## Decision

A new note is joined to the one before when, as a legato patch would:

- exactly one note is held - the line's last - or none is held and the
  last ended no more than *Gap allowed* ago (30 ms);
- it is a different note, no more than *Largest leap* away (12 semitones,
  as the SFZ tutorial's "transitions of up to one octave");
- it was not struck with the note before (35 ms or less apart): that is a
  chord, and a join already made into that first note is taken back;
- the note before left at least four cycles or 20 ms to copy (0003).

Everything else is left as the instrument plays it, and counted in the
window: in chords, a leap, repeated, after a note too short to copy. All
Notes Off ends the line. MIDI channels are not told apart.

## Since: a reset ends the phrase (2026-12-29)

All Notes Off and All Sound Off used to end the notes but not the line, so a
note within *Gap allowed* of one was still joined. Now the next note is a
first note, however soon it comes.

## Since: a playable range (2026-12-29)

A keyswitch was a note like any other: held, it made every note a chord;
tapped anywhere near a join, it stopped it. *Lowest note* and *Highest note*
now say what is music. A note outside them takes no part in the line, held or
not, and the window counts it as outside the range.

- They start wide open (0 to 127), so nothing changes until they are set. A
  guess at where keyswitches sit would be wrong for some instrument: a double
  bass plays where a violin library keeps its keyswitches.
- Numbers on the sliders, with C4 given as 60, because libraries disagree on
  what octave middle C is in. The window says the range in note names.
- Not covered: keyswitches inside the playable range, or an articulation
  chosen by MIDI channel or controller.

## Since: channel, controller, the library's own legato (2026-12-31)

The last two gaps above are closed by 0011: one MIDI channel can be chosen, a
controller can switch joining off, and so can the keyswitch that chooses the
library's own legato - which may sit inside the range. A note played while it is
off is counted as "with legato off", and the line goes on from it.
