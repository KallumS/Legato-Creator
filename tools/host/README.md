# jsfxhost

Runs the JSFX in `effects/` outside REAPER, for the tests. Built on WDL's
EEL2 (in `WDL/`, from the jsusfx 0.4.0 source package - the same engine
REAPER runs JSFX on, here in its portable, non-JIT form), with a small
stand-in for REAPER around one track's FX chain. `jsfxhost.cpp` says what
it models and how.

    tools/host/build.sh          # needs g++; tools/test.sh runs it for you

A command file, one command a line:

| | |
| --- | --- |
| `srate 48000`, `block 512` | sample rate and block size |
| `track 3` | what `get_host_placement()` returns, for the FX loaded after it |
| `input in.f32 2` | the instrument's output: 32-bit floats, interleaved, 2 channels |
| `midi m.txt` | MIDI events, `sample status data1 data2` a line, from the start |
| `midithru 0` | whether MIDI passes the instrument (most instruments: 0) |
| `fx path.jsfx` | an FX in the chain, in order |
| `instrument` | where the instrument sits: its output replaces the audio |
| `slider FX N value` | set a slider before the run |
| `watch FX var`, `watchfile f` | write variables at the end of every block |
| `output out.f32` | the chain's output, stereo |
| `midiout m.txt` | the MIDI that leaves the chain, as `midi` reads it |
| `run` | play the whole input through the chain |

After `run`: `dump FX var`, `dumpmem FX addr count`, `sliders FX`,
`set FX N value`, `gfxlog file`, `frame FX w h retina mousex mousey mousecap`
(runs `@gfx` once and logs every rectangle, line and string with its
colour and size), `key code` (queued for `gfx_getchar`), `menu n` (the
answer `gfx_showmenu` gives).

What it cannot tell you: how anything sounds in REAPER with a real library,
how text looks in REAPER's own fonts (it guesses 0.6 of the font size per
character, wider than any real sans-serif), or REAPER's PDC itself (it
reads `pdc_delay` back; REAPER does the compensating).
