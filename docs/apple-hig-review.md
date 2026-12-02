# Review against Apple's Human Interface Guidelines: Foundations

Legato Creator checked against the Foundations as Good Idea applied them
([its review](https://github.com/KallumS/Good-Idea/blob/main/docs/apple-hig-review.md),
19 pages, October 2026), with the same house choices
([0007](decisions/0007-reapers-sliders-for-settings-the-window-for-what-happened.md)).

A JSFX is two things on screen: REAPER's own sliders, which REAPER draws,
and the `@gfx` area, which the plug-in draws. The sliders are system
controls - Apple's first advice - so most of the guidance is about the
`@gfx` area. Where a guideline is not met because a JSFX can't, this says
so rather than counting it as met.

## Met

| Guideline | How |
| --- | --- |
| **Prefer system controls** (BRA-05, BRA-07, DRK-13) | Every setting is a REAPER slider: keyboard, automation, REAPER's theme and REAPER's accessibility (OSARA screen reader) come with it. |
| **Text 13 points by default, larger to 200%** (ACC-06, ACC-08, TYP-01) | 13-point system-style sans (Arial, which REAPER has everywhere) × Text Size 100/125/150/200%, × 2 on a Retina screen. |
| **Contrast 7:1 for small text** (ACC-10, DRK-07) | Every word, measured against what is drawn under it: least 7.4:1. Words never in the house red or the old dim grey. |
| **Controls 28 points, room round them** (ACC-22, ACC-23) | Text Size… is 28 points tall and at least 24 wider than its label, 12 from the edges. |
| **Not colour alone** (ACC-02, ACC-15, COL-08) | Notes are bars, joins are lines; the legend names both colours and both shapes. The warning is worded. |
| **Accent only for what's on** (BRA-02, COL-01) | Yellow only for joins made. The keyboard's ring is near-white. |
| **Message at the top; nothing important at the bottom** (LAY-01, LAY-16) | Where the notes come from, or what to do, is the first line. |
| **Messages say what happened and what to do** (WRI-17, WRI-18) | "No notes are arriving. Put Legato Creator MIDI before your instrument on this track." |
| **Wrap rather than crop; adapt to the window** (LAY-07, LAY-08, TYP-16, TYP-19) | Lines wrap; the message drops under the button when the window is narrow; the picture, then the smaller print, give way when it is short. Tested from 400 points wide at 100% to 200% text, and Retina. |
| **The keyboard alone** (ACC-30, ACC-32) | Tab to Text Size…, Return or Space to open it, Esc to let go; Cmd+= / Cmd+- / Cmd+0. Sliders: REAPER's own keyboard handling. |
| **Send people to a setting with a button** (WRI-23) | Text Size… opens REAPER's own menu, the size in use ticked. |
| **Writing** (WRI-01 to WRI-09) | Slider labels in sentence case with their unit; values in title style (By Velocity); buttons in title style with a "…" where they ask; em dashes, curly quotes; counts in words ("Joined 1 note."). |
| **Be transparent about background behaviour** (DP-07) | The window says it adds 250 ms of delay, and that REAPER makes up for it. |
| **Motion** (MOT-01 to MOT-06) | Only the picture moves, with the music. |
| **Dark only** (DRK-04) | The house scheme, studio use, as Good Idea. |
| **Privacy** (PRV-01 to PRV-04) | Nothing collected or sent. The two plug-ins share notes in REAPER's memory, nothing else. |

## Not met, because a JSFX can't

- **The `@gfx` area is invisible to VoiceOver**: what it says (where the
  notes come from, what was joined) is not readable by a screen reader.
  The settings are, being REAPER sliders.
- **A smallest window size**: a JSFX can't set one, so the window gives way
  instead of growing (above).
- **Dynamic Type, Increase Contrast, the system font by name**: not
  readable from a JSFX. Text Size and 7:1 stand in.

## Unverified in REAPER

- That REAPER hands Cmd+= / Cmd+- / Cmd+0 and Tab to the plug-in window
  rather than to its own shortcuts (`gfx_getchar` is documented from REAPER
  4.60; Text Size… does the same either way).
- How Arial at these sizes looks in REAPER's own drawing; the host guesses
  wider text than any real sans-serif, so what fits there fits here.
- That `gfx_ext_retina` reports 2 on a Retina Mac (documented by the
  community, not on a page reachable here).

## Checked by

`tests/test_window.py`, from the host's drawing log: every word 7:1 on what
is under it, 13 points × the text size, the button's size, nothing off the
window and nothing under the button at nine sizes, the message first and never
squeezed into more than three lines, the longest counts shrinking to fit, the
warning colour and words, the accent only on joins, the bars and lines, the
keys, the menu, the ring. Each was broken on purpose and the suite failed
(CLAUDE.md, *Proving a test bites*).
