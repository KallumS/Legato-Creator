# 0005. The old note's ringing is cut at its own harmonics

Taken 2026-12-02. Stands.

## Context

A library with no legato lets the old note ring on under the new one - its
release, its room. A legato patch silences it.

## Decision

The dry path runs through a short-time Fourier transform (frames of about
85 ms - 4096 samples at 44.1 and 48 kHz, 8192 at 96 kHz - Hann windows,
75% overlap, both channels in one complex FFT). From the new note's start,
each frame takes the old note's harmonics down by *Old note cut*, but only
where the new note (the line's latest note at that moment) has no harmonic
of its own nearby. It reaches full depth half way through Attack hide,
holds while the old note is held and for a second after it is released,
then fades over 0.4 s.

With nothing to cut the frames are only windowed and added back, so the
sound is untouched - the tests check it sample for sample.

## Consequences

- Two notes a semitone apart are too close for the lowest harmonics to be
  told apart in an 85 ms frame; the old fundamental stays, the rest goes.
- Shorter frames could not separate even a tone at middle C (the first
  version used 43 ms and cut 2 dB instead of 23).
