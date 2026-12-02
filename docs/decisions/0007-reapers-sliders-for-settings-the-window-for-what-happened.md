# 0007. REAPER's sliders for the settings; the window for what happened

Taken 2026-12-02. Stands. Applies Good Idea's 0030 (writing) and 0031 (HIG
Foundations) to a JSFX.

## Context

The user asked for the house style of Good Idea and Apple's Human
Interface Guidelines. Good Idea draws everything itself in ReaImGui; a JSFX
has REAPER's own sliders, and an `@gfx` area it draws itself.

## Decision

- **Every setting is a REAPER slider.** They are REAPER's own controls:
  automatable, reachable from the keyboard, read by screen readers through
  REAPER's accessibility (OSARA), and the size of REAPER's theme. Apple
  prefers system controls to custom ones. Labels in sentence case with
  their unit; Style's values in title style (Legato, Slide, By Velocity).
- **The window shows what happened**, Good Idea's way: the house colours
  (docs/COLOUR.md); the message at the top saying where the notes come from
  or, in the warning colour, what to do; what was joined and why the rest
  were left; the last six seconds as grey bars (notes) and yellow lines
  (joins, the one thing that is "on") with a line saying which is which;
  the delay.
- **Text Size…** (100-200%), a button at the top right opening REAPER's own
  menu; Cmd+= / Cmd+- / Cmd+0 (Ctrl on Windows); Tab, Return, Space, Esc.
  13-point text, a 28-point button, every word 7:1 on what is under it.
  Saved with the project as a hidden slider.
- **Nothing off the edge.** A JSFX cannot set its own smallest size, so the
  window gives way: the message drops under the button when beside it would
  be narrow; the picture and its legend go first when the window is short,
  then the note about the delay, then the counts' details.
- Everything the window touches is named `u_…`: `@gfx` runs on REAPER's
  window thread while the audio runs on another, and a shared loop counter
  would corrupt both.
