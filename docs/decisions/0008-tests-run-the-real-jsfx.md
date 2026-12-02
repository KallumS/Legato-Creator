# 0008. The tests run the real JSFX, on EEL2, against a stand-in library

Taken 2026-12-02. Stands.

## Context

Good Idea tests every rule against mocked REAPER. Here the thing to test is
EEL2 code processing audio - a mock of it would test nothing.

## Decision

`tools/host/jsfxhost` runs the two JSFX unchanged on WDL's EEL2 (taken
from the jsusfx 0.4.0 source package; the same engine REAPER uses, in its
portable form), with a stand-in for what REAPER provides: sections,
sliders, `midirecv`/`midisend` with sample offsets, `gmem`,
`get_host_placement`, the gfx calls (logged with colours and sizes). Its
behaviour comes from the JSFX reference's own words (searched; reaper.fm is
blocked here) - and where that was not reachable, from what the JSFX
REAPER ships do (`pdc_delay`), said so in CLAUDE.md.

`tests/lc.py` renders a **stand-in library**: each note its own voice with
a scratchy attack, a swell, vibrato, fixed body resonances and a 400 ms
release - a patch with no legato. The suites measure what you would hear:
pitch (YIN), loudness, the attack's high band, single harmonics.

## Consequences

- It finds what static reading does not: EEL2's names are not case
  sensitive (`T` was the same variable as `t`), a `while` needs brackets
  round its body, a window's ground set inside `@gfx` flashes black first.
- It cannot say how a real library sounds through it, or how REAPER's fonts
  look. Both are for the user, in REAPER.
