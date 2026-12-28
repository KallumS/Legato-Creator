# The colour scheme

The house scheme, the same as Good Idea, Starting Blocks, Midi Suggester,
Midi Variator, Midi Catalogue and ScaleView: a dark cool-grey ground, a
light grey for things raised off it, and one yellow for whatever is on. Here
"on" is a join Legato Creator made, so the joins in the picture are the only
yellow.

Kept by hand, from Good Idea's `docs/COLOUR.md` (which has the full ramp and
the reasons). If you change a colour in `effects/Legato Creator.jsfx` (the
`C_…` values in `@init`), change it here too.

## What the window uses

| | value | what it is | contrast on what is under it |
| --- | --- | --- | --- |
| Ground | `#23272E` | the window (`gfx_clear`, set in `@init` so the first frame is not black) | |
| Body text | `#DDE1E7` | the message, what was done | 11.4:1 |
| Secondary text | `#B0B6C0` | the legend, the delay | 7.4:1 |
| Warning text | `#FF9E96` | "No notes are arriving…" | 7.6:1 |
| Controls | `#A9AFBA` | the Options button; the notes in the picture | |
| Control, pointer over it | `#C0C6CF` | the button | |
| Ink | `#14171C` | the button's label | 8.2:1 on `#A9AFBA` |
| Accent | `#FFF200` | the joins in the picture - never words | |
| Roll ground | `#111419` | behind the picture | |
| Rule | `#3A404A` | the picture's edge | |
| Focus ring | `#F2F4F7` | round Options when the keyboard is on it (not the accent: yellow means on, and a focused button need not be) | |

Legato Creator MIDI's window: the ground, one line of body text, one of
secondary text.

## Two rules worth carrying

**Keep the greys blue.** R < G < B in every grey. A neutral grey at the same
lightness looks right in a diff and flat on screen beside the yellow.

**Light controls force dark text.** The button is far lighter than the
ground, so its label takes the ink, not the body text colour.

## The values

```css
:root {
  --accent:        #FFF200;
  --control:       #A9AFBA;
  --control-hover: #C0C6CF;
  --ground:        #23272E;
  --rule:          #3A404A;
  --ink:           #14171C;
  --text:          #DDE1E7;
  --text-dim:      #B0B6C0;
  --roll:          #111419;
  --warn-text:     #FF9E96;
  --focus:         #F2F4F7;
}
```

## In another theme

The values here are the first theme's, Midnight Yellow. In the other nineteen
(Options → Theme, 0009) each one is turned to the theme's as it's drawn: a
grey along the theme's ramp by its lightness, the yellow to the theme's
accent, any other colour keeping its hue. Write new colours from this page;
the theme does the rest.
