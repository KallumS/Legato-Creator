# 0002. The notes come from the MIDI; the sound is measured from the audio

Taken 2026-12-02. Stands.

## Context

"Scan audio that has come from midi": the plug-in could find the notes by
listening (onsets and pitch tracking), or read the MIDI that made them.

## Decision

**Where and when the notes are** comes from the MIDI: note-on and note-off
to the sample, velocity, which notes are held together. **What the
instrument actually sounds like** comes from the audio, measured at each
join:

- the old note's real period (pitch), by correlation, searched within 3% of
  the written note, half it and twice it - so a double bass or piccolo that
  sounds an octave away, or a library tuned off A = 440, is read right; the
  shortest period that repeats nearly as well as the best is taken (two
  cycles always repeat as well as one);
- the new note's real period and loudness, once its attack is over (with
  the look-ahead, before the join is played);
- a running tuning figure, whole octaves aside, used to look for the next
  notes.

## Consequences

- Overlaps, fast runs and chords are exact; no detection to go wrong.
- If nothing repeats clearly enough to trust (correlation under 0.6), the
  written note's period is used.

## Alternatives

**Audio only** (pitch and onset detection): would make the plug-in one
piece instead of two, but a library's overlapping notes, its slow attacks
and its chords are exactly where detection fails, and exactly where legato
is decided. Kept as an idea if asked (CLAUDE.md, Left open).
