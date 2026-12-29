# 0004. Look 250 ms ahead, and tell REAPER

Taken 2026-12-02. Stands.

## Context

The transition has to start before the new note does, so its pitch can
arrive on the note-on; and the new note's real pitch and loudness are only
known once its attack is over.

## Decision

A fixed look-ahead of 250 ms, reported as `pdc_delay` (both channels), so
REAPER plays the track 250 ms early and it stays in time on playback and
render. The longest part of a transition before its note is capped at 90%
of it (225 ms).

## Consequences

- Playing live through it, you hear the delay - as with any legato library
  timed for its own transitions (Cinematic Studio Strings' slow legato is
  about 333 ms, docs/LEGATO.md). The window says so.
- Fixed rather than following the sliders, so REAPER's compensation never
  changes under a playing project.

## Since: the chord wait comes out of it (2026-12-29)

The part before the note is capped at 215 ms, not 225: a join may not start
sounding until the 35 ms wait for a chord is over. And the whole transition is
shortened to match, so 70% of it still comes before the note. Before, only the
first part was capped, and Slide at 250 ms arrived 285 ms late; now 40 ms.
The price is that slides stop getting longer at about 300 ms. Longer ones
that arrive in time need a longer look-ahead, which is heard as more delay
when playing live.
