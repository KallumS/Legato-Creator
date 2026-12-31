# 0011. How much of a join is made, and of whose sound

Taken 2026-12-31. The review's design ideas (its section 2), asked for by the
user before the plug-in had been heard in REAPER.

## Context

Until 1.5 a join was made in full or not at all, from the old note's sound
alone, however unsuitable that sound was, and one set of settings served every
instrument. The review asked for a strength control, tone from both notes, an
"intelligent bypass", instrument profiles, and ways to switch legato off.

## Decision

- **None of this changes the sound until it is asked for**, but for sound that
  cannot be copied well (below). At the settings it comes with, it gave what 1.5
  gave on clear sound, to a ten-millionth, in 45 cases. (1.6 does sound a little
  different from 1.5, for another reason: 0010, 31 December.)
- **Legato strength** (100%) scales the four parts of a join together: the
  glide's length, how far the new attack is hidden, the dip, the old note's
  cut (in dB). The new note's own sound is let in from its note-on, never
  before, so two pitches never sound at once. 0% is the instrument, sample for
  sample.
- **Tone from the new note** (0%). A second copy, made from the new note's own
  sustain, takes over from the old note's between the note-on and the end of
  *Attack hide*. Its cycles are lined up with the old note's when it starts and
  every 5 ms after; lined up only once, the upper harmonics cancelled and half
  was worse than none.
- **Unclear or fading sound** (Ease Off). Two measures of the old note: how well
  it repeats from cycle to cycle (0.75 or more, joined in full; 0.5 or less, not
  at all), and how fast it dies away over its last 400 ms (20 dB a second or
  less, in full; 40 or more, not at all). In between the join is made more
  gently. In a run, only the note the copy was made from is judged. On by
  default: 1.5 guessed at a pitch for sound that had none.
- **Start From**, in Options, sets six sliders for a kind of instrument. It is
  an action, not a slider: a "profile" slider would have to set the others when
  a project loads, over whatever had been changed by hand since.
- **Switching off**: *MIDI channel*, *Legato switch CC* (under 64 is off), and
  *Key for the library's own legato*. The last two are remembered in `gmem`,
  not in the effect: `@init` runs again when playback starts, and the
  instrument does not forget its articulation then. Legato Creator MIDI hands
  on a controller only when it crosses 64, or a moving mod wheel would push the
  notes out of the 64 places they have.

## Consequences

- Measured on the stand-in library: at 25, 50, 75 and 100% the new attack is
  2.5, 6, 12 and 25 dB quieter, the old ringing 6, 12, 18 and 23.
- With a new note 6 dB an octave brighter or darker, the copy ends 6 to 7.5 dB
  from its tone at 0%, 3 to 5 at 50%, 1 to 2 at 100%.
- Sections of up to sixteen players 20 cents apart, a loud two-second hall and
  50-cent vibrato all repeat at 0.95 or more: joined in full. Real sections may
  read lower.
- The glide itself is still the old note's tone. The new note's clean sustain
  is not known until about its note-on, 250 ms ahead being all there is.
- Start From's numbers follow the review and `LEGATO.md`, not listening.

## Alternatives

- **Strength as a plain mix of the two sounds**: the old note's pitch would sound
  against the glide.
- **Bypass by detecting the articulation**: unknowable from sound alone. Whether it
  can be copied is not.
- **Keyswitch exclusion zones**: *Lowest note* and *Highest note* already exclude
  everything on both sides of the range.
- **A channel's lines each joined on their own**: a different plug-in inside; put
  one Legato Creator on each track instead.
