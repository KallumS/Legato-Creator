# 0001. A pair of JSFX, not a ReaScript

Taken 2026-12-02. Stands.

## Context

"I want to create a Reaper JSFX that will scan audio that has come from midi
and then apply legato transitions where they should be, using the same
sound as the library that's being heard." The sister repos all chose a
ReaScript (Good Idea's 0001: a JSFX "cannot write a file, reach the REAPER
API or create tracks", and "EEL2 only runs inside REAPER").

## Decision

JSFX, as asked - and two of them:

- **Legato Creator** goes after the instrument. It changes the sound, so it
  has to be in the audio path, playing in real time and on render; only an
  effect can do that. A ReaScript could at best render a new file.
- **Legato Creator MIDI** goes before the instrument. Most instruments
  (Kontakt among them) do not pass their MIDI on, so an effect after them
  cannot see the notes. This one passes everything through untouched and
  hands the notes over through REAPER's shared JSFX memory (`gmem`), one
  slot per track, found with `get_host_placement()` (REAPER 6.74 or later),
  so there is nothing to set.
- If the instrument does pass its MIDI on, Legato Creator reads that
  instead, and with both it reads each note once.

## Consequences

- The settings are REAPER's own sliders (see 0007).
- Good Idea's third reason against JSFX - untestable outside REAPER - is
  answered by a test host built on the same EEL2 engine (0008).
- Two plug-ins to place instead of one. The window says plainly when no
  notes are arriving and what to do.
- `gmem` is shared by every JSFX named `LegatoCreator` in REAPER: two
  projects playing at once with this on the same track number would share a
  slot. REAPER only plays one project at a time unless asked.
