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
