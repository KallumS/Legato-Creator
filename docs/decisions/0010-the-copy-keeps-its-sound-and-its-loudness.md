# 0010. The copy keeps its own sound, meets at every spacing, and measures its loudness

Taken 2026-12-29. Extends 0003.

## Context

An outside review measured 1.3 and found two faults in the copy, both
reproduced here. Checking them turned up a third.

- **Long runs went out of tune.** A run is one copied line, made from its
  first note, read from a ring that holds 5.5 seconds at 48 kHz and 2.7 at
  96. After that, newer notes had been written over it: a trill of 100 ms
  notes went wrong at its 54th note (27th at 96 kHz), by up to 194 cents.
- **Wide leaps down had holes.** Pieces two cycles long stop meeting more
  than an octave down. C6 to C4 was silent half the time.
- **Loudness was wrong away from the old note's pitch.** The gain was a
  formula that assumed how overlapping pieces add up. Against the new note's
  own level the join was 7 dB too loud two octaves down, 4 to 7 dB too quiet
  a fifth up, and up to 20 dB too quiet two octaves up.

## Decision

- When a copy starts, the piece of the old note it can use is copied to
  storage of its own, and everything is read from there.
- Past an octave down, each piece is stretched just enough to reach the
  next. Up to an octave nothing changes.
- The gain is measured: one cycle of the copy is built at the pitch it is
  going to and its power compared with the old note's.
- Room for 40 pieces at once, not 16: a run three octaves up needs 17.

## Consequences

- The trill stays within 10 cents for as long as it was tried (72 notes).
  The leaps have no holes. The join is within 2.5 dB of the new note at every
  interval measured.
- A stretched piece is darker as well as lower, by up to an octave of tone
  colour at 24 semitones.
- A run still has its first note's tone and loudness until a note is long
  enough to hand over.

## Since: cut around the strongest part of the cycle (2026-12-31)

Pieces were cut wherever in the cycle the join happened to begin. Cut around a
weak part, the strong part falls where one piece fades into the next, and once
moved in pitch it is heard twice: some harmonics nearly cancel. So the same join
had a different tone, by up to 10 dB, depending on the instant it began. Now
`centre` finds where in the cycle the old note is strongest, and every piece is
cut around there. Four wave shapes, four intervals, five starting instants each:
the tone no longer changes with the instant, and where it changed most (C4 to E4,
C3 to G3) it ends 0.1 to 1.3 dB from the new note's.

That steadied the loudness enough to show a mistake in this record's own
measurement: `copypower` left out one of the overlapping pieces, and turned joins
going down up by about 3 dB. With every piece counted, the join is within 1 dB of
the new note at all sixteen intervals tested (it was within 3).

This changes how every join sounds, a little.

## Alternatives

- **A longer ring**: only moves the note where it goes wrong.
- **Taking fresh sound from later notes of the run**: the tone would change
  as the run goes, as a real one does. But in a fast run each note is mostly
  attack with the last notes ringing over it. Worth trying with real
  libraries to listen to.
- **Longer pieces for wide leaps**: the old note's own pitch comes through.
- **A smaller Largest leap**: takes away a setting instead of mending it.
