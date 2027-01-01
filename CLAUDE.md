# Legato Creator

Two REAPER JSFX that give a sample library without legato a legato made
from its own sound: **Legato Creator MIDI** before the instrument hands the
notes over, **Legato Creator** after it joins each note of a line to the
next. **The user is a musician, not a programmer - explain in those terms**
(what you will hear, which notes, how long, how loud), with numbers
measured, not guessed.

The house style is Good Idea's (github.com/KallumS/Good-Idea): its
decision records, session logs, handover, colour scheme, Apple's HIG
Foundations and writing rules, tests proved to bite, every change a
release. When in doubt, do what Good Idea does.

## Shape of it

| | |
| --- | --- |
| `effects/Legato Creator.jsfx` | The work: notes in, the join, the old-note cut, the window. |
| `effects/Legato Creator MIDI.jsfx` | Before the instrument: passes everything on, writes note events to `gmem`. |
| `docs/LEGATO.md` | The research: legato on instruments, in libraries, and what maps to what here. **Read it before changing how a join sounds.** |
| `tools/host/` | `jsfxhost`: runs the JSFX outside REAPER on WDL's EEL2. Its README lists the commands. |
| `tests/lc.py` | The stand-in library, the host runner, the measurements. |
| `tests/test_*.py` | The suites (below). |
| `tools/test.sh` | Builds the host if needed, runs every suite, side by side. |
| `tools/bite.sh` | Breaks the JSFX on purpose in a copy and runs a suite: proves a test bites. |
| `docs/decisions/` | Why things are the way they are, one file per decision. |
| `docs/sessions/` | What happened in a session, written at the end of it. |
| `docs/HANDOVER.md` | The prompt to start a fresh session with. |
| `docs/COLOUR.md`, `docs/apple-hig-review.md` | The window's colours and the HIG review. |
| `index.xml` | The ReaPack index. |
| `docs/Legato Creator backup 021226.odt` | The first session's conversation (2-8 December 2026), start to finish - your words and the replies, no tool output - as Good Idea keeps its own. |
| `docs/Legato Creator backup 311226.odt` | The conversation of 29-31 December 2026: the outside review, 1.4 and 1.5. |
| `docs/Legato Creator backup 010127.odt` | The same conversation to its end, 29 December 2026 to 1 January 2027: also 1.6. |
| `.github/workflows/check.yml` | GitHub runs `tools/test.sh` on every pull request and every push to the default branch. |
| `tools/backup_chat.py` | Makes such a backup from a session's transcript (`~/.claude/projects/…/<session>.jsonl`), titled with the dates it ran over. Run it again before a chat is cleared, so the backup reaches its last message. |

## How a join is made (`Legato Creator.jsfx`)

All times are **input samples** (`nin` counts them from playback start);
what you hear at any moment is input time `p = nin - LA`, `LA` = 250 ms
([0004](docs/decisions/0004-look-ahead-250-ms.md), `pdc_delay`).

1. **Notes** (`@block`): from Legato Creator MIDI's `gmem` slot if it ran
   this block (it counts blocks in `[0]`, this counts back in `[2]`; they
   differ only if it ran), else from `midirecv` (everything is passed on
   with `midisend` either way). `handle` -> `noteon` / `noteoff` /
   `alloff`, at `nin + offset`.
2. **The rules** (`noteon`, [0006](docs/decisions/0006-where-a-join-is-made.md)):
   one note held or released within *Gap allowed*, a different note within
   *Largest leap*, not within `chordwin` (35 ms) of the note before - which also
   takes back a join into that note (`J_CANCEL`). `alloff` ends the line.
   A note outside `rangelo` .. `rangehi` never reaches `noteon` (`handle`): only
   `n_range` knows of it. `legatooff` (strength 0, the switch CC, the library's own
   legato key) makes it `R_OFF`; the last two live in `gmem` `[5]` and `[6]`, as
   `@init` runs again when playback starts. A join record (`JN`,
   fields `J_…`) gets its transition `D` and curve `K` from Style, and
   `J_TSRAW` = note-on - 0.7 D. That part is at most `maxpre` (215 ms: the
   look-ahead less the wait for a chord), and D is shortened to fit. Everything noted in the history (`HIS`) for
   the window, with its reason (`R_…`); counts in `n_…`.
3. **The old note measured** (`analyse_a`, when `nin` reaches the new
   note-on): what can be copied, `J_RS` .. `J_LIM` (from Attack hide in,
   or the back half of a short note; to 3 ms before it ends); its period
   `J_PA` (`findperiod`, [0002](docs/decisions/0002-notes-from-the-midi-sound-from-the-audio.md));
   its loudness; `J_TSFRESH` (no earlier than two cycles into the region);
   `J_REGION` false when there is too little; an old-note cut (`SUP`).
   `fitness` says how fit it is to be copied (`J_FIT`: how well it repeats, how
   fast it fades), taken from the join before if the copy will still be sounding
   (`carries`). `J_AMT` = Legato strength x that; `setamount` shortens the glide
   by it; too little and it is `R_UNCLEAR`
   ([0011](docs/decisions/0011-how-much-of-a-join-and-of-whose-sound.md)).
4. **The new note measured** (`analyse_b`, once its sustain has passed
   through the cut, `bdue`): its period `J_PB` and loudness `J_LEVB` -
   unless the next note came first.
5. **The copy** (`@sample`, the voice, `v_…`,
   [0003](docs/decisions/0003-the-join-is-made-from-the-old-notes-own-cycles.md)):
   started at `J_TSRAW` if a copy is already playing (a run: carry on),
   else at `J_TSFRESH` if there is a region, else the note is left alone
   (`R_SHORT`). `grain_spawn` lays a piece two cycles long (`hg = v_pa`)
   every output cycle (`v_pout`), stretched (`v_str`) past an octave down so
   the pieces still meet, its source a whole number of
   cycles from the last (`v_src`, begun at the strongest part of the cycle: `centre`), following the music (`v_epoch`) until the
   region ends, then back and forth over its last 80 ms (`v_ping`). Pitch
   `v_sem` and loudness `g_cur` follow the curve; output scaled by
   `v_lev`, the gain `copylevel` measures for the pitch it is going to. It
   reads `CL`/`CR`, A's sound kept by `voice_start`, never the live ring
   ([0010](docs/decisions/0010-the-copy-keeps-its-sound-and-its-loudness.md)). In: linear 8 ms (the copy is the same
   sound); out: equal-power 30 ms at `min(J_TEND, J_TBOFF)`.
   Made in part, B's own sound is let in from its note-on (`v_dry`).
   *Tone from the new note*: pieces of B's sustain, from `PL`/`PR` (`g[5]`), laid
   at the same moments (`tone_grain`), lined up with A's by `tone_fit`.
6. **The dry path** (`doframe`, [0005](docs/decisions/0005-the-old-notes-ringing-is-cut-at-its-harmonics.md)):
   every `HOP` samples a frame of `FFTN` (~85 ms) from `HL`/`HR` into
   `PL`/`PR` - windowed overlap-add only, unless an old-note cut is active,
   then FFT, notch the old note's harmonics away from the new note's, IFFT.

**Memory** (local, items): `HL`/`HR` raw input 2^18 each; `PL`/`PR` dry
path 2^17 each; `FFTB` at 12 × 65,536 (**an FFT must not cross a 65,536
boundary**); `WIN`, `GAIN`, then the tables, the
pieces (`GR`) and `CL`/`CR`, 2^17 each. `memset` in `@init` clears it.
`gmem` (`LegatoCreator`): slot = 4096 + 512 × (((track + 2) × 4 + (flags & 3)) % 2040);
layout in Legato Creator MIDI's header. **Keep it the same in both files.**

## EEL2, learned the hard way

- **Names are not case sensitive.** `T` and `t` are one variable: the first
  transition time was the note's start time. Globals here are long names
  (`trans_t`, `LA`, `FFTN`); never a one-letter global.
- **`while (cond) ( body );`** - the body needs its brackets.
- **`==` is approximate** (to 0.00001); fine for sample times as used.
- **`@gfx` runs on another thread** from `@block`/`@sample`. Every variable
  the window section touches is `u_…`, and nothing else uses those. Window
  helpers are defined in `@init`.
- **`gfx_clear` in `@init`**, or the first frame is black (the window test
  caught Legato Creator MIDI's).
- `ifft(fft(x))` is `size × x`; `fft_permute` after `fft` for bins in order,
  `fft_ipermute` before `ifft`.
- `(expr)[i]` works for memory at an address held in a variable.

## The window

REAPER's sliders for every setting; `@gfx` for what happened
([0007](docs/decisions/0007-reapers-sliders-for-settings-the-window-for-what-happened.md)).
Rules for new drawing: sizes through `u_px()` (text size × Retina); text
through `u_wrap()` (it wraps, and with `u_dry` only measures); colours from
the `C_…` table (docs/COLOUR.md) - words only in `C_TEXT`, `C_DIM`,
`C_WARN`, or `C_INK` on a control; the accent only for joins; anything new
must give way in a short window, after the message and the counts.
Slider labels in sentence case with the unit; values in title style;
messages say what happened, then what to do (Good Idea's 0030).

## REAPER, from a JSFX

reaper.fm is blocked from the container; calls were checked through web
search excerpts of the JSFX reference: `get_host_placement([chain_pos,
flags])` (REAPER 6.74+: track index, -1 master, -2 hardware outputs; flags
1 take FX, 2 record input, 4 inactive project); `fft`/`ifft`/
`fft_permute`/`fft_ipermute` (no 65,536 crossing, scale 1/size);
`gfx_getchar` (REAPER 4.60+, 65536 for window flags); `gfx_showmenu`
(4.76+); `options:gmem=`. **From memory, not seen on a page here**:
`pdc_delay`/`pdc_bot_ch`/`pdc_top_ch`/`pdc_midi` (as REAPER's own JSFX use
them), `gfx_ext_retina`. If the user can attach the JSFX reference pages,
check these first.

## Tests

```
tools/test.sh
LC_SAY=1 python3 tests/test_sound.py     # every check, passing ones too
```

| | |
| --- | --- |
| `test_sound.py` | What you hear. The delay reported and nothing changed with no notes, at 44.1/48/96 kHz (sample for sample); one join measured end to end (the old note untouched before it, pitch from C4, arriving on D4's note-on, only rising, always pitched, the attack 20 dB or more quieter, no loudness step over 2 dB, smoother than the overlap, the old note's harmonics 15 dB or more down, the new note's untouched, the instrument's own sound once the old note has died, its stereo kept); eleven intervals up and down from C2 to G6; instruments sounding an octave away (and the cycle read as the one heard) and a library 50 cents flat; every slider (Style, By Velocity, Transition time, Attack hide - when the new note's own sound is back, exactly - Loudness dip, Old note cut); soft into loud; a note lifted early (the instrument's own release 35 ms later, exactly); a run of eight; a 7-second trill at 48 and 96 kHz and three octaves up and down, in tune throughout; wide leaps down without silence; the join as loud as the new note at eight intervals from two notes; the longest slides arriving within 50 ms. |
| `test_rules.py` | Where a join is made: overlap, gaps either side of Gap allowed, chords, a note into a chord (taken back), leaps either side of Largest leap, repeats, a note too short to copy, All Notes Off and All Sound Off (also within Gap allowed), keyswitches outside the playable range (the line sample for sample as without them), a chord spread over 34 ms under the longest transitions; MIDI channel, the switch CC and the library's own legato key, a mod wheel that must not lose notes; where notes come from (Legato Creator MIDI, MIDI through the instrument, both, neither, another track, the master); block sizes; the same sound from either source; every MIDI event out unchanged. |
| `test_shape.py` | Legato strength (attack, ringing, glide and dip each following it, 0% sample for sample, a run at half); Tone from the new note (three pairs where the new note is brighter or darker, the glide before the note unchanged, runs in tune); unclear and fading sound left alone, and sections, halls, wide vibrato and a diminuendo joined in full. |
| `test_window.py` | The sliders' words; Start From's six; what is said when legato is off; at nine sizes (100-200%, Retina, narrow, short, and 400x300 at 200%): 13-point text scaled, 7:1, nothing off the edge or under the button, the button's size, the message first and never squeezed into more than three lines; the longest counts shrinking to the totals in the smallest window; the picture and legend giving way; colours keeping their meanings; the warning; the counts in words; Cmd+= / - / 0, Tab, Return, Esc, the menu, a click; Legato Creator MIDI's window. |

The stand-in library (`lc.render`): each note its own voice - additive
harmonics through fixed body resonances (450, 1100, 2600 Hz), 8-cent
vibrato, a 50 ms swell with a bump, a high-passed noise burst (the
scratch), a 400 ms release; right channel 0.92 of the left. Measurements:
`pitch_at` (YIN), `envelope_db`, `band_db` (one harmonic - measure the old
note's 3rd and 5th, which sit clear of the new note's; its fundamental
does not), `highband_db` (the attack, above 6 kHz).

A fresh container has no numpy (`pip install numpy`) and needs `g++` for
the host.

## Releasing

`index.xml` is the ReaPack index. Each `<version>` pins both files to a
commit hash, so a release is: commit the code, then add a `<version>` block
pointing at that commit. Never edit an existing one. ReaPack keys a package
by its name: do not rename the files.

Every change is a release, in this order:

1. Read `docs/LEGATO.md` before a change to how a join sounds.
2. `tools/test.sh`.
3. Write the tests for what the change promises; break each new thing on
   purpose and watch a test fail (`tools/bite.sh`).
4. Bump `//version:` in both JSFX headers.
5. A decision record (or a dated section on the one it extends), this file,
   the README, and the day's session log.
6. Commit; add the `<version>` block pinned to that commit with a changelog
   in the musician's words; commit; push.

## What has been learned

**Working with the user.** As Good Idea: musical terms, measured numbers,
ask only what is theirs to decide, quote sources only from their own text
(web-search excerpts here; reaper.fm and most vendors' pages are blocked).

**Measure, then tune.** The first version cut the old note by 2 dB, not 23
(frames too short to separate a tone at middle C); joined nothing in a fast
run (the copy waited out a full Attack hide on a 100 ms note); read an
instrument sounding an octave up as two cycles (any two cycles repeat as
well as one). Each was found by measuring, not listening to the code.

**Measure what you mean.** The first measure of the old note's ringing
looked at its fundamental, a tone from the new note's - and read the new
note's spill as the old note's ring. Measure harmonics that sit apart.

**Proving a test bites** (`tools/bite.sh "what" test_x.py "r(path, old,
new)"`: copies `effects/`, applies the replace, runs one suite against the
copy, prints BIT / MISSED / DID NOT APPLY). Batch them from a worktree of
the commit (`git worktree add <scratch>/w HEAD`, build its host, run the
batch) so the working tree stays free. 2026-12-02: 44 sabotages, 40 bit
at once; the four MISSED were real gaps - nothing checked the period read
for an instrument sounding an octave up (it still arrived in tune, so the
test passed); the "lifted early" check looked too late to see the copy run
on; no window size squeezed the message beside the button, and none was
small enough, with counts long enough, to need the short counts. All four
have tests now, each proved to bite. A sabotage must change behaviour, and
a test must look where the case lives.

**The container.** No numpy at first; `apt-get source jsusfx` (with a
`deb-src` line) is where `tools/host/WDL` came from. Scratch scripts go in
the session's scratchpad, never the repo. Commit often.

**Left open** (none asked for yet): not yet heard in REAPER with a real
library - the user's ears are the test that matters; the window is
invisible to screen readers (the sliders are not); notes found from the
audio alone, without MIDI (0002); a transition noise (bow grind, brass
blip) taken from the library's own attacks; per-channel lines (divisi on
one track); Start From's numbers, chosen without listening; the old
note's fundamental on semitone steps.

## Themes and fades

The window is drawn in one of twenty themes, chosen in Options → Theme (0009),
and what a click changes fades. The `kt_…` functions hold both. Colours stay
written in the house scheme and are turned as they're set, so **every new
`gfx_set` or `gfx_r = …` goes through the function that ends with
`kt_turn()`**. `kt_begin()` starts a frame and `kt_end()` ends it; images 126
and 127 are theirs. New sliders go after Theme and Fades. `kt_host` set by the
host (Kalibre) means it does both itself. The code is the same in the whole
family: change it everywhere or nowhere.
