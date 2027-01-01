# Starting a fresh session

Paste the prompt below into a new Claude Code session on this repository.
It is kept here so it survives the session that wrote it; update it at the
end of each session.

---

I'm continuing work on **Legato Creator**, my pair of REAPER JSFX that give
a sample library without legato a legato made from its own sound: Legato
Creator MIDI goes before the instrument and hands the notes over, Legato
Creator goes after it and joins each note of a line to the next - the old
note gliding into the new one, the new attack hidden, the old note's
ringing cut. I'm a musician, not a programmer, so please explain
everything in musical terms (what I'll hear, which notes, how long, how
loud), with numbers you've measured.

Where we are: **version 1.6**. Kalibre's themes and what a click changes fading came in 1.1 (22 December 2026), and its twenty themes in 1.3 (28 December). 1.4 (29 December) fixed what an outside review found: long runs, wide leaps, late slides, chords and resets. 1.5 (the same day) added the playable range, for keyswitches. 1.6 (31 December) added the review's design ideas: strength, tone from the new note, leaving unclear sound alone, switches, and settings to start from; and it evened out the joins' tone and loudness. GitHub now runs the tests on every push. It has been tested against a stand-in
library in a test host built on REAPER's own EEL2 engine, but [say whether
you have heard it in REAPER, and with which libraries].

Before you change anything, please:

1. Read `CLAUDE.md` all the way through - especially "How a join is made",
   "EEL2, learned the hard way" and "What has been learned".
2. Read `docs/LEGATO.md` before any change to how a join sounds.
3. Skim `docs/decisions/README.md` and the latest session log in
   `docs/sessions/`. The whole first conversation is in
   `docs/Legato Creator backup 021226.odt` (and the
   review, 1.4, 1.5 and 1.6 in `docs/Legato Creator backup 010127.odt`), if you need what I actually said.
4. `pip install numpy` if needed, run `tools/test.sh` and confirm
   everything passes before you start.

How I like the work done - the same as Good Idea:

- Every change is a release: tests for what it promises, each new thing
  broken on purpose with `tools/bite.sh` to prove a test catches it, the
  version bumped in both JSFX, a decision record, CLAUDE.md, the README and
  the session log updated, a new `<version>` in `index.xml` pinned to the
  commit with a changelog in my words, then push. Don't open a pull request
  unless I ask.
- Measure rather than guess, and tell me the numbers in plain words.
- Settle what a sensible default can settle and tell me; ask me only what's
  mine to decide.
- The window follows Apple's HIG Foundations and writing rules as Good
  Idea does (`docs/apple-hig-review.md`, `docs/COLOUR.md`).

What I'd like to do next: **[describe it here]**
