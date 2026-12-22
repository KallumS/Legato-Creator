// jsfxhost - runs REAPER JSFX outside REAPER, for the tests.
//
// It is built on WDL's EEL2, the same engine REAPER runs JSFX on (the copy
// in WDL/ comes from the jsusfx 0.4.0 source, unchanged but for files not
// needed here being left out). What it adds is a small stand-in for REAPER
// around one FX chain on one track, written from the JSFX reference's own
// descriptions:
//
//   - the sections @init, @slider, @block, @sample, @gfx; sliders, including
//     hidden ones ("-" before the description) and lists ({A,B,C});
//   - midirecv / midisend with a sample offset per event; a JSFX that calls
//     midirecv passes on only what it sends, as in REAPER;
//   - gmem, one block shared by every JSFX in the process (options:gmem=);
//   - get_host_placement() - the track number given with `track` before
//     the `fx` line (so two FX can sit on different tracks);
//   - pdc_delay and friends are ordinary variables, read back with `dump`;
//   - a recording gfx: every rectangle, line and string drawn is written to
//     a log, with its colour and the font size, so a test can check sizes,
//     contrast and overflow the way Good Idea's hig_mock.lua does;
//     gfx_measurestr guesses 0.6 of the font size per character (wider
//     than any real sans-serif, so a layout that fits here fits there).
//
// Usage: jsfxhost commands.txt   (see tools/host/README.md)

#include <chrono>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <string>
#include <vector>
#include <map>

#include "WDL/eel2/ns-eel.h"
#include "WDL/eel2/ns-eel-int.h"
#include "WDL/ptrlist.h"
#include "WDL/assocarray.h"

class Fx;
class eel_string_context_state;
static eel_string_context_state *host_strings(void *opaque);
#define EEL_STRING_GET_CONTEXT_POINTER(opaque) (host_strings(opaque))
#include "WDL/eel2/eel_strings.h"
#include "WDL/eel2/eel_fft.h"

void NSEEL_HOSTSTUB_EnterMutex() {}
void NSEEL_HOSTSTUB_LeaveMutex() {}

struct MidiEvent { int offset; int m1, m2, m3; };

struct Slider {
  bool exists = false, hidden = false;
  double def = 0, mn = 0, mx = 1, inc = 0;
  std::string desc;
  std::vector<std::string> names;
};

static FILE *g_gfxlog = nullptr;
static int g_track = 0;
static std::vector<int> g_keys;     // queued for gfx_getchar
static std::vector<int> g_menu;     // answers for gfx_showmenu

class Fx {
public:
  std::string path;
  NSEEL_VMCTX vm;
  eel_string_context_state *strings;
  NSEEL_CODEHANDLE code[6] = {0, 0, 0, 0, 0, 0}; // init slider block sample gfx serialize
  Slider sliders[257];
  EEL_F *slidervar[257];
  EEL_F *spl[64];
  EEL_F *srate, *samplesblock, *num_ch, *pdc_delay, *pdc_bot_ch, *pdc_top_ch, *pdc_midi;
  EEL_F *gfx_r, *gfx_g, *gfx_b, *gfx_a, *gfx_x, *gfx_y, *gfx_w, *gfx_h, *gfx_texth,
        *gfx_clear, *gfx_ext_retina, *mouse_x, *mouse_y, *mouse_cap, *mouse_wheel,
        *play_state, *play_position, *tempo;
  int gfxw = 0, gfxh = 0;
  double fontsize = 8;
  bool usesMidirecv = false;
  std::vector<MidiEvent> midiIn, midiOut;
  size_t midiPos = 0;
  bool ok = false;
  int track = 0;

  Fx() {
    vm = NSEEL_VM_alloc();
    NSEEL_VM_SetCustomFuncThis(vm, this);
    strings = new eel_string_context_state();
    eel_string_initvm(vm);
    for (int i = 0; i < 64; i++) {
      char n[16]; snprintf(n, sizeof(n), "spl%d", i);
      spl[i] = NSEEL_VM_regvar(vm, n);
    }
    for (int i = 0; i < 257; i++) {
      char n[16]; snprintf(n, sizeof(n), "slider%d", i);
      slidervar[i] = NSEEL_VM_regvar(vm, n);
    }
#define V(x) x = NSEEL_VM_regvar(vm, #x); *x = 0;
    V(srate) V(samplesblock) V(num_ch) V(pdc_delay) V(pdc_bot_ch) V(pdc_top_ch) V(pdc_midi)
    V(gfx_r) V(gfx_g) V(gfx_b) V(gfx_a) V(gfx_x) V(gfx_y) V(gfx_w) V(gfx_h) V(gfx_texth)
    V(gfx_clear) V(gfx_ext_retina) V(mouse_x) V(mouse_y) V(mouse_cap) V(mouse_wheel)
    V(play_state) V(play_position) V(tempo)
#undef V
    *gfx_a = 1; *gfx_texth = 8; *play_state = 1; *tempo = 120;
  }

  bool parseSlider(int idx, const char *p) {
    Slider &s = sliders[idx];
    // slider1:var=5<0,10,1{A,B}>-Description  (the var= part optional)
    const char *eq = strchr(p, '=');
    const char *lt = strchr(p, '<');
    if (!lt) return false;
    if (eq && eq < lt && isalpha((unsigned char)*p)) {
      fprintf(stderr, "%s: named sliders are not used in this repo\n", path.c_str());
      return false;
    }
    s.def = atof(p);
    const char *q = lt + 1;
    s.mn = atof(q);
    q = strchr(q, ','); if (!q) return false; q++;
    s.mx = atof(q);
    const char *gt = strchr(q, '>');
    if (!gt) return false;
    const char *c2 = strchr(q, ',');
    if (c2 && c2 < gt) {
      s.inc = atof(c2 + 1);
      const char *br = strchr(c2, '{');
      if (br && br < gt) {
        std::string cur;
        for (const char *t = br + 1; *t && *t != '}'; t++) {
          if (*t == ',') { s.names.push_back(cur); cur.clear(); } else cur += *t;
        }
        s.names.push_back(cur);
      }
    }
    const char *d = gt + 1;
    if (*d == '-') { s.hidden = true; d++; }
    s.desc = d;
    while (!s.desc.empty() && (s.desc.back() == '\r' || s.desc.back() == '\n')) s.desc.pop_back();
    s.exists = true;
    *slidervar[idx] = s.def;
    return true;
  }

  bool load(const std::string &file) {
    path = file;
    FILE *f = fopen(file.c_str(), "rb");
    if (!f) { fprintf(stderr, "cannot open %s\n", file.c_str()); return false; }
    std::string sec[6];
    int secline[6] = {0, 0, 0, 0, 0, 0};
    int cur = -1;
    char line[8192];
    int ln = 0;
    while (fgets(line, sizeof(line), f)) {
      ln++;
      if (line[0] == '@') {
        const char *names[6] = {"@init", "@slider", "@block", "@sample", "@gfx", "@serialize"};
        cur = -1;
        for (int i = 0; i < 6; i++) if (!strncmp(line, names[i], strlen(names[i]))) cur = i;
        if (cur < 0) { fprintf(stderr, "%s:%d unknown section\n", file.c_str(), ln); fclose(f); return false; }
        if (cur == 4) sscanf(line + 4, "%d %d", &gfxw, &gfxh);
        secline[cur] = ln;
        continue;
      }
      if (cur < 0) {
        int idx;
        if (!strncmp(line, "slider", 6) && sscanf(line + 6, "%d:", &idx) == 1) {
          const char *p = strchr(line, ':') + 1;
          if (idx < 1 || idx > 256 || !parseSlider(idx, p)) {
            fprintf(stderr, "%s:%d bad slider\n", file.c_str(), ln); fclose(f); return false;
          }
        } else if (!strncmp(line, "import", 6)) {
          fprintf(stderr, "%s:%d import is not supported\n", file.c_str(), ln); fclose(f); return false;
        }
        continue;
      }
      sec[cur] += line;
    }
    fclose(f);
    for (int i = 0; i < 6; i++) {
      if (sec[i].empty()) continue;
      // Pad with newlines so error line numbers match the file.
      std::string src(secline[i], '\n');
      src += sec[i];
      code[i] = NSEEL_code_compile_ex(vm, src.c_str(), 0, NSEEL_CODE_COMPILE_FLAG_COMMONFUNCS);
      if (!code[i]) {
        fprintf(stderr, "%s: compile error: %s\n", file.c_str(), NSEEL_code_getcodeerror(vm));
        return false;
      }
      strings->update_named_vars(vm);
    }
    usesMidirecv = false;
    for (int i = 0; i < 6; i++) if (sec[i].find("midirecv") != std::string::npos) usesMidirecv = true;
    ok = true;
    return true;
  }

  void run(int i) { if (code[i]) NSEEL_code_execute(code[i]); }

  void init(double sr, int block) {
    *srate = sr; *samplesblock = block; *num_ch = 2;
    run(0);
    run(1);
  }

  void setSlider(int idx, double v) {
    *slidervar[idx] = v;
    run(1);
  }

  // One block: buffers are channel-major, n samples. MIDI in, MIDI out.
  void process(std::vector<std::vector<double>> &buf, int n, std::vector<MidiEvent> &midi) {
    *samplesblock = n;
    midiIn = midi; midiOut.clear(); midiPos = 0;
    run(2);
    if (code[3]) {
      int nch = (int)buf.size();
      for (int i = 0; i < n; i++) {
        for (int c = 0; c < 64; c++) *spl[c] = c < nch ? buf[c][i] : 0;
        run(3);
        for (int c = 0; c < nch; c++) buf[c][i] = *spl[c];
      }
    }
    if (usesMidirecv) {
      // whatever was not read is still passed on, as REAPER does for a block
      // the script never asked about (it would on the next call anyway)
      for (size_t i = midiPos; i < midiIn.size(); i++) midiOut.push_back(midiIn[i]);
      midi = midiOut;
    } else {
      midi.insert(midi.end(), midiOut.begin(), midiOut.end());
    }
  }
};

static eel_string_context_state *host_strings(void *opaque) { return ((Fx *)opaque)->strings; }

// ---- REAPER functions --------------------------------------------------

static EEL_F NSEEL_CGEN_CALL h_midirecv(void *opaque, INT_PTR np, EEL_F **parms) {
  Fx *fx = (Fx *)opaque;
  if (fx->midiPos >= fx->midiIn.size()) return 0;
  MidiEvent &e = fx->midiIn[fx->midiPos++];
  *parms[0] = e.offset;
  *parms[1] = e.m1;
  if (np >= 4) { *parms[2] = e.m2; *parms[3] = e.m3; }
  else *parms[2] = e.m2 + e.m3 * 256;
  return 1;
}

static EEL_F NSEEL_CGEN_CALL h_midisend(void *opaque, INT_PTR np, EEL_F **parms) {
  Fx *fx = (Fx *)opaque;
  MidiEvent e;
  e.offset = (int)*parms[0];
  e.m1 = (int)*parms[1];
  if (np >= 4) { e.m2 = (int)*parms[2]; e.m3 = (int)*parms[3]; }
  else { int v = (int)*parms[2]; e.m2 = v & 255; e.m3 = (v >> 8) & 255; }
  fx->midiOut.push_back(e);
  return e.m1;
}

static EEL_F NSEEL_CGEN_CALL h_placement(void *opaque, INT_PTR np, EEL_F **parms) {
  if (np >= 1) *parms[0] = 0;
  if (np >= 2) *parms[1] = 0;
  return ((Fx *)opaque)->track;
}

static EEL_F NSEEL_CGEN_CALL h_stub(void *opaque, INT_PTR np, EEL_F **parms) { return 0; }

// ---- gfx ----------------------------------------------------------------

static void logcol(Fx *fx) {
  fprintf(g_gfxlog, " %.4f %.4f %.4f %.4f", *fx->gfx_r, *fx->gfx_g, *fx->gfx_b, *fx->gfx_a);
}

static EEL_F NSEEL_CGEN_CALL h_gfx_set(void *opaque, INT_PTR np, EEL_F **p) {
  Fx *fx = (Fx *)opaque;
  *fx->gfx_r = *p[0];
  *fx->gfx_g = np > 1 ? *p[1] : *p[0];
  *fx->gfx_b = np > 2 ? *p[2] : *p[0];
  *fx->gfx_a = np > 3 ? *p[3] : 1;
  return 0;
}

static EEL_F NSEEL_CGEN_CALL h_gfx_rect(void *opaque, INT_PTR np, EEL_F **p) {
  Fx *fx = (Fx *)opaque;
  int filled = np > 4 ? (*p[4] != 0) : 1;
  if (g_gfxlog) {
    fprintf(g_gfxlog, "rect %.2f %.2f %.2f %.2f %d", *p[0], *p[1], *p[2], *p[3], filled);
    logcol(fx); fprintf(g_gfxlog, "\n");
  }
  return 0;
}

static EEL_F NSEEL_CGEN_CALL h_gfx_line(void *opaque, INT_PTR np, EEL_F **p) {
  Fx *fx = (Fx *)opaque;
  if (g_gfxlog) {
    fprintf(g_gfxlog, "line %.2f %.2f %.2f %.2f", *p[0], *p[1], *p[2], *p[3]);
    logcol(fx); fprintf(g_gfxlog, "\n");
  }
  return 0;
}

static EEL_F *NSEEL_CGEN_CALL h_gfx_lineto(void *opaque, EEL_F *x, EEL_F *y, EEL_F *aa) {
  Fx *fx = (Fx *)opaque;
  if (g_gfxlog) {
    fprintf(g_gfxlog, "line %.2f %.2f %.2f %.2f", *fx->gfx_x, *fx->gfx_y, *x, *y);
    logcol(fx); fprintf(g_gfxlog, "\n");
  }
  *fx->gfx_x = *x; *fx->gfx_y = *y;
  return x;
}

static EEL_F NSEEL_CGEN_CALL h_gfx_circle(void *opaque, INT_PTR np, EEL_F **p) {
  Fx *fx = (Fx *)opaque;
  if (g_gfxlog) {
    fprintf(g_gfxlog, "circle %.2f %.2f %.2f", *p[0], *p[1], *p[2]);
    logcol(fx); fprintf(g_gfxlog, "\n");
  }
  return 0;
}

static int utf8len(const char *s) {
  int n = 0;
  for (; *s; s++) if (((unsigned char)*s & 0xC0) != 0x80) n++;
  return n;
}

static EEL_F NSEEL_CGEN_CALL h_gfx_setfont(void *opaque, INT_PTR np, EEL_F **p) {
  Fx *fx = (Fx *)opaque;
  int idx = (int)*p[0];
  if (idx == 0) fx->fontsize = 8;
  else if (np >= 3) fx->fontsize = *p[2];
  *fx->gfx_texth = fx->fontsize;
  return 1;
}

static const char *getstr(void *opaque, EEL_F v) {
  return EEL_STRING_GET_CONTEXT_POINTER(opaque)->GetStringForIndex(v, NULL, false);
}

static EEL_F *NSEEL_CGEN_CALL h_gfx_measurestr(void *opaque, EEL_F *str, EEL_F *w, EEL_F *h) {
  Fx *fx = (Fx *)opaque;
  const char *s = getstr(opaque, *str);
  *w = s ? 0.6 * fx->fontsize * utf8len(s) : 0;
  *h = fx->fontsize;
  return str;
}

static EEL_F NSEEL_CGEN_CALL h_gfx_drawstr(void *opaque, INT_PTR np, EEL_F **p) {
  Fx *fx = (Fx *)opaque;
  const char *s = getstr(opaque, *p[0]);
  if (!s) s = "";
  double w = 0.6 * fx->fontsize * utf8len(s);
  if (g_gfxlog) {
    fprintf(g_gfxlog, "text %.2f %.2f %.2f %.2f", *fx->gfx_x, *fx->gfx_y, w, fx->fontsize);
    logcol(fx);
    fprintf(g_gfxlog, " %.2f |%s\n", fx->fontsize, s);
  }
  *fx->gfx_x += w;
  return 0;
}

static EEL_F NSEEL_CGEN_CALL h_gfx_getchar(void *opaque, INT_PTR np, EEL_F **p) {
  if (np >= 1 && *p[0] == 65536) return 7;
  if (np >= 1 && *p[0] != 0) return 0;
  if (g_keys.empty()) return 0;
  int k = g_keys.front();
  g_keys.erase(g_keys.begin());
  return k;
}

static EEL_F NSEEL_CGEN_CALL h_time_precise(void *, INT_PTR, EEL_F **) {
  return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}
// Offscreen pictures, for the fades: a copy laid over the window is written
// down ("blit <image> <alpha>"), one kept offscreen isn't.
static EEL_F *NSEEL_CGEN_CALL h_gfx_setimgdim(void *opaque, EEL_F *img, EEL_F *w, EEL_F *h) { return img; }
static EEL_F NSEEL_CGEN_CALL h_gfx_blit(void *opaque, INT_PTR np, EEL_F **p) {
  Fx *fx = (Fx *)opaque;
  if (g_gfxlog && *p[0] >= 0) fprintf(g_gfxlog, "blit %g %.4f\n", *p[0], *fx->gfx_a);
  return 0;
}
static EEL_F NSEEL_CGEN_CALL h_gfx_showmenu(void *opaque, INT_PTR np, EEL_F **p) {
  const char *s = getstr(opaque, *p[0]);
  if (g_gfxlog) fprintf(g_gfxlog, "menu |%s\n", s ? s : "");
  if (g_menu.empty()) return 0;
  int k = g_menu.front();
  g_menu.erase(g_menu.begin());
  return k;
}

static void registerAll() {
  NSEEL_init();
  EEL_string_register();
  EEL_fft_register();
  NSEEL_addfunc_varparm("midirecv", 3, NSEEL_PProc_THIS, &h_midirecv);
  NSEEL_addfunc_varparm("midisend", 3, NSEEL_PProc_THIS, &h_midisend);
  NSEEL_addfunc_varparm("get_host_placement", 0, NSEEL_PProc_THIS, &h_placement);
  NSEEL_addfunc_varparm("sliderchange", 1, NSEEL_PProc_THIS, &h_stub);
  NSEEL_addfunc_varparm("slider_automate", 1, NSEEL_PProc_THIS, &h_stub);
  NSEEL_addfunc_varparm("gfx_set", 1, NSEEL_PProc_THIS, &h_gfx_set);
  NSEEL_addfunc_varparm("gfx_rect", 4, NSEEL_PProc_THIS, &h_gfx_rect);
  NSEEL_addfunc_varparm("gfx_line", 4, NSEEL_PProc_THIS, &h_gfx_line);
  NSEEL_addfunc_retptr("gfx_lineto", 3, NSEEL_PProc_THIS, &h_gfx_lineto);
  NSEEL_addfunc_varparm("gfx_circle", 3, NSEEL_PProc_THIS, &h_gfx_circle);
  NSEEL_addfunc_varparm("gfx_setfont", 1, NSEEL_PProc_THIS, &h_gfx_setfont);
  NSEEL_addfunc_retptr("gfx_measurestr", 3, NSEEL_PProc_THIS, &h_gfx_measurestr);
  NSEEL_addfunc_varparm("gfx_drawstr", 1, NSEEL_PProc_THIS, &h_gfx_drawstr);
  NSEEL_addfunc_varparm("gfx_getchar", 0, NSEEL_PProc_THIS, &h_gfx_getchar);
  NSEEL_addfunc_retptr("gfx_setimgdim", 3, NSEEL_PProc_THIS, &h_gfx_setimgdim);
  NSEEL_addfunc_varparm("time_precise", 0, NSEEL_PProc_THIS, &h_time_precise);
  NSEEL_addfunc_varparm("gfx_blit", 1, NSEEL_PProc_THIS, &h_gfx_blit);
  NSEEL_addfunc_varparm("gfx_showmenu", 1, NSEEL_PProc_THIS, &h_gfx_showmenu);
}

// ---- the chain ------------------------------------------------------------

struct Stage { bool instrument; Fx *fx; };

int main(int argc, char **argv) {
  if (argc < 2) { fprintf(stderr, "usage: jsfxhost commands.txt\n"); return 2; }
  registerAll();
  FILE *cf = fopen(argv[1], "r");
  if (!cf) { fprintf(stderr, "cannot open %s\n", argv[1]); return 2; }

  double sr = 48000; int block = 512; bool midithru = false;
  std::string inPath, outPath, midiPath;
  int inCh = 2;
  std::vector<Stage> chain;
  std::vector<Fx *> fxs;
  std::vector<std::string> after;  // commands run once the audio is done
  struct SetS { int fx, idx; double v; };
  std::vector<SetS> sets;
  std::vector<std::pair<int, std::string>> watches;
  std::string watchPath, midiOutPath;

  char line[4096];
  bool audioDone = false;
  while (fgets(line, sizeof(line), cf)) {
    char cmd[64] = "";
    if (sscanf(line, "%63s", cmd) != 1 || cmd[0] == '#') continue;
    std::string rest = line + strlen(cmd);
    while (!rest.empty() && (rest[0] == ' ' || rest[0] == '\t')) rest.erase(0, 1);
    while (!rest.empty() && (rest.back() == '\n' || rest.back() == '\r')) rest.pop_back();
    std::string c = cmd;
    if (c == "srate") sr = atof(rest.c_str());
    else if (c == "block") block = atoi(rest.c_str());
    else if (c == "track") g_track = atoi(rest.c_str());   // for the FX loaded after this
    else if (c == "input") { char p[2048]; sscanf(rest.c_str(), "%2047s %d", p, &inCh); inPath = p; }
    else if (c == "output") outPath = rest;
    else if (c == "midi") midiPath = rest;
    else if (c == "midithru") midithru = atoi(rest.c_str()) != 0;
    else if (c == "watchfile") watchPath = rest;
    else if (c == "midiout") midiOutPath = rest;
    else if (c == "instrument") chain.push_back({true, nullptr});
    else if (c == "fx") {
      Fx *fx = new Fx();
      fx->track = g_track;
      if (!fx->load(rest)) return 1;
      chain.push_back({false, fx});
      fxs.push_back(fx);
    } else if (c == "slider") {
      SetS s; sscanf(rest.c_str(), "%d %d %lf", &s.fx, &s.idx, &s.v); sets.push_back(s);
    } else if (c == "watch") {
      int f; char v[256]; sscanf(rest.c_str(), "%d %255s", &f, v); watches.push_back({f, v});
    } else if (c == "run") {
      audioDone = true;
      // ---- run the audio ----
      for (Fx *fx : fxs) fx->init(sr, block);
      for (auto &s : sets) {
        if (s.fx < 1 || s.fx > (int)fxs.size() || !fxs[s.fx - 1]->sliders[s.idx].exists) {
          fprintf(stderr, "no slider %d on fx %d\n", s.idx, s.fx); return 1;
        }
        fxs[s.fx - 1]->setSlider(s.idx, s.v);
      }
      std::vector<float> input;
      if (!inPath.empty()) {
        FILE *f = fopen(inPath.c_str(), "rb");
        if (!f) { fprintf(stderr, "cannot open %s\n", inPath.c_str()); return 1; }
        fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
        input.resize(sz / sizeof(float));
        if (fread(input.data(), sizeof(float), input.size(), f) != input.size()) return 1;
        fclose(f);
      }
      long frames = inCh > 0 ? (long)input.size() / inCh : 0;
      std::vector<std::pair<long, MidiEvent>> events;
      if (!midiPath.empty()) {
        FILE *f = fopen(midiPath.c_str(), "r");
        if (!f) { fprintf(stderr, "cannot open %s\n", midiPath.c_str()); return 1; }
        long t; int a, b, d;
        while (fscanf(f, "%ld %d %d %d", &t, &a, &b, &d) == 4) events.push_back({t, {0, a, b, d}});
        fclose(f);
      }
      std::vector<float> output(frames * 2, 0);
      FILE *wf = watchPath.empty() ? nullptr : fopen(watchPath.c_str(), "w");
      FILE *mo = midiOutPath.empty() ? nullptr : fopen(midiOutPath.c_str(), "w");
      size_t ev = 0;
      for (long pos = 0; pos < frames; pos += block) {
        int n = (int)std::min<long>(block, frames - pos);
        std::vector<std::vector<double>> buf(2, std::vector<double>(n, 0.0));
        std::vector<MidiEvent> midi;
        while (ev < events.size() && events[ev].first < pos + n) {
          MidiEvent e = events[ev].second;
          e.offset = (int)std::max<long>(0, events[ev].first - pos);
          midi.push_back(e);
          ev++;
        }
        for (auto &st : chain) {
          if (st.instrument) {
            for (int c = 0; c < 2; c++)
              for (int i = 0; i < n; i++)
                buf[c][i] = input[(pos + i) * inCh + (c < inCh ? c : 0)];
            if (!midithru) midi.clear();
          } else {
            st.fx->process(buf, n, midi);
          }
        }
        for (int c = 0; c < 2; c++)
          for (int i = 0; i < n; i++) output[(pos + i) * 2 + c] = (float)buf[c][i];
        if (mo) for (auto &e : midi) fprintf(mo, "%ld %d %d %d\n", pos + e.offset, e.m1, e.m2, e.m3);
        if (wf && !watches.empty()) {
          fprintf(wf, "%ld", pos);
          for (auto &w : watches) {
            EEL_F *v = NSEEL_VM_getvar(fxs[w.first - 1]->vm, w.second.c_str());
            fprintf(wf, " %.9g", v ? *v : NAN);
          }
          fprintf(wf, "\n");
        }
      }
      if (wf) fclose(wf);
      if (mo) fclose(mo);
      if (!outPath.empty()) {
        FILE *f = fopen(outPath.c_str(), "wb");
        fwrite(output.data(), sizeof(float), output.size(), f);
        fclose(f);
      }
    } else if (!audioDone) {
      fprintf(stderr, "unknown command before run: %s\n", cmd); return 1;
    } else if (c == "dump") {
      int f; char v[256]; sscanf(rest.c_str(), "%d %255s", &f, v);
      EEL_F *p = NSEEL_VM_getvar(fxs[f - 1]->vm, v);
      printf("%s %.9g\n", v, p ? *p : NAN);
    } else if (c == "dumpmem") {
      int f; long a, n; sscanf(rest.c_str(), "%d %ld %ld", &f, &a, &n);
      EEL_F buf[4096]; if (n > 4096) n = 4096;
      for (long i = 0; i < n; i++) {
        EEL_F *m = NSEEL_VM_getramptr(fxs[f - 1]->vm, (unsigned)(a + i), NULL);
        printf("%.9g%c", m ? *m : NAN, i + 1 < n ? ' ' : '\n');
      }
      (void)buf;
    } else if (c == "sliders") {
      int f = atoi(rest.c_str());
      Fx *fx = fxs[f - 1];
      for (int i = 1; i <= 256; i++) {
        Slider &s = fx->sliders[i];
        if (!s.exists) continue;
        printf("slider %d %g %g %g %g %d |%s", i, s.def, s.mn, s.mx, s.inc, s.hidden ? 1 : 0, s.desc.c_str());
        for (auto &nm : s.names) printf("|%s", nm.c_str());
        printf("\n");
      }
    } else if (c == "set") {
      int f, idx; double v; sscanf(rest.c_str(), "%d %d %lf", &f, &idx, &v);
      fxs[f - 1]->setSlider(idx, v);
    } else if (c == "gfxlog") {
      if (g_gfxlog) fclose(g_gfxlog);
      g_gfxlog = fopen(rest.c_str(), "w");
    } else if (c == "frame") {
      // frame FX W H RETINA MOUSEX MOUSEY MOUSECAP
      int f, w, h; double ret, mx, my, mc;
      sscanf(rest.c_str(), "%d %d %d %lf %lf %lf %lf", &f, &w, &h, &ret, &mx, &my, &mc);
      Fx *fx = fxs[f - 1];
      *fx->gfx_w = w; *fx->gfx_h = h;
      if (*fx->gfx_ext_retina > 0) *fx->gfx_ext_retina = ret;
      *fx->mouse_x = mx; *fx->mouse_y = my; *fx->mouse_cap = mc;
      if (g_gfxlog) fprintf(g_gfxlog, "frame %d %d %g\n", w, h, ret);
      double r = *fx->gfx_r, g = *fx->gfx_g, b = *fx->gfx_b;
      (void)r; (void)g; (void)b;
      if (g_gfxlog && *fx->gfx_clear >= 0) {
        int cl = (int)*fx->gfx_clear;
        fprintf(g_gfxlog, "clear %.4f %.4f %.4f\n", (cl & 255) / 255.0, ((cl >> 8) & 255) / 255.0, ((cl >> 16) & 255) / 255.0);
      }
      fx->run(4);
      if (g_gfxlog) fprintf(g_gfxlog, "endframe\n");
      fflush(g_gfxlog);
    } else if (c == "key") {
      g_keys.push_back(atoi(rest.c_str()));
    } else if (c == "menu") {
      g_menu.push_back(atoi(rest.c_str()));
    } else {
      fprintf(stderr, "unknown command: %s\n", cmd); return 1;
    }
  }
  fclose(cf);
  return 0;
}
