/* MacBoot · asistente gráfico interactivo (framebuffer + evdev) */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <ctype.h>
#include <fcntl.h>
#include <unistd.h>
#include <dirent.h>
#include <errno.h>
#include <poll.h>
#include <time.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <sys/mman.h>
#include <linux/fb.h>
#include <linux/input.h>
#include <linux/input-event-codes.h>
#include <linux/fs.h>
#include <openssl/sha.h>

#define UI_W 800
#define UI_H 600
#define UIB_PRI_X 531
#define UIB_PRI_W 234
#define UIB_SEC_X 291
#define UIB_SEC_W 220
#define UIB_Y 521
#define UIB_H 48
#define BAR_X 184
#define BAR_Y 442
#define BAR_W 432
#define BAR_H 12

#define PKG_SIZE 18389700804ULL
#define PKG_ROUNDED 18389701120ULL

#define C_FG 0xFF252832u
#define C_BLUE 0xFF006adcu
#define C_RING 0xFF0b57c2u

enum {
 S_DESCARGA, S_DESCARGA_ERR, S_LISTO, S_PROGRESO, S_OK, S_ERROR, S_SIGUIENTE, S_SIN_MEDIO, S_MENU,
 S_DISCO_CONF, S_DISCO_PROG, S_DISCO_OK, S_DISCO_ERR
};
struct Rect { int x, y, w, h; };
static const struct Rect menu_rects[4] = {
 {220, 318, 360, 46}, {220, 372, 360, 46}, {220, 426, 360, 46}, {220, 480, 360, 46}
};
static int menu_mode = 0;

static uint32_t base[UI_W * UI_H];
static uint32_t canvas[UI_W * UI_H];
static int fb_fd = -1;
static int fb_w, fb_h, fb_cw, fb_ch, fb_offx, fb_offy, fb_pitch;
static unsigned char *fb_map = NULL;
static int state = S_DESCARGA;
static int focus = 0;
static int dirty = 1;
static int running = 1, exit_code = 0;
static int current_asset = -1;
static double progress = 0.0, dl_progress = 0.0;
static int dl_error = 0;
static double mouse_x = 400.0, mouse_y = 300.0;
/* ---- salida de estado por ttyS0 ---- */
static void mark(const char *s) {
 FILE *f = fopen("/dev/ttyS0", "w");
 if (!f) return;
 fprintf(f, "UI:%s\n", s);
 fclose(f);
}
static void mark_focus(void) {
 if (menu_mode) {
  char b[24];
  snprintf(b, sizeof b, "FOCUS:M%d", focus);
  mark(b);
 } else mark(focus == 0 ? "FOCUS:PRI" : "FOCUS:SEC");
}
static void finish(int code) { exit_code = code; running = 0; }

/* ---- dibujo sobre canvas ---- */
static inline void px(int x, int y, uint32_t c) {
 if (x >= 0 && x < UI_W && y >= 0 && y < UI_H) canvas[y * UI_W + x] = c;
}
static void fill_rect(int x0, int y0, int x1, int y1, uint32_t c) {
 for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) px(x, y, c);
}
static void rect_border(int x0, int y0, int x1, int y1, int t, uint32_t c) {
 fill_rect(x0, y0, x1, y0 + t - 1, c);
 fill_rect(x0, y1 - t + 1, x1, y1, c);
 fill_rect(x0, y0, x0 + t - 1, y1, c);
 fill_rect(x1 - t + 1, y0, x1, y1, c);
}
static const unsigned char font5x7[10][7] = {
 {0x0E,0x11,0x13,0x15,0x19,0x11,0x0E}, {0x04,0x0C,0x04,0x04,0x04,0x04,0x0E},
 {0x0E,0x11,0x01,0x02,0x04,0x08,0x1F}, {0x1F,0x02,0x04,0x02,0x01,0x11,0x0E},
 {0x02,0x06,0x0A,0x12,0x1F,0x02,0x02}, {0x1F,0x10,0x1E,0x01,0x01,0x11,0x0E},
 {0x06,0x08,0x10,0x1E,0x11,0x11,0x0E}, {0x1F,0x01,0x02,0x04,0x08,0x08,0x08},
 {0x0E,0x11,0x11,0x0E,0x11,0x11,0x0E}, {0x0E,0x11,0x11,0x0F,0x01,0x02,0x0C}
};
static const unsigned char pct5x7[7] = {0x18,0x19,0x02,0x04,0x08,0x13,0x03};
static void draw_percent(int cx, int top, int val, uint32_t c) {
 char buf[8];
 int n = snprintf(buf, sizeof buf, "%d", val);
 int scale = 2, adv = 7 * scale;
 int total = n * 5 * scale + (n - 1) * 2 * scale + 3 * scale + 5 * scale;
 int x0 = cx - total / 2;
 int x = x0;
 for (int i = 0; i < n; i++) {
  int d = buf[i] - '0';
  for (int r = 0; r < 7; r++) for (int col = 0; col < 5; col++)
   if (font5x7[d][r] & (1 << (4 - col)))
    fill_rect(x + col * scale, top + r * scale, x + col * scale + scale - 1, top + r * scale + scale - 1, c);
  x += adv;
 }
 x = x0 + n * 5 * scale + (n - 1) * 2 * scale + 3 * scale;
 for (int r = 0; r < 7; r++) for (int col = 0; col < 5; col++)
  if (pct5x7[r] & (1 << (4 - col)))
   fill_rect(x + col * scale, top + r * scale, x + col * scale + scale - 1, top + r * scale + scale - 1, c);
}
static const char *cursor_bmp[18] = {
 "X...........", "XX..........", "X.X.........", "X..X........", "X...X.......",
 "X....X......", "X.....X.....", "X......X....", "X.......X...", "X........X..",
 "X.........X.", "X..........X", "X.....XXXXX.", "X..X..X.....", "X...X..X....",
 "X....X..X...", "X.....X..X..", "X......XX..."
};
static void draw_cursor(int cx, int cy) {
 for (int y = 0; y < 18; y++) for (int x = 0; x < 12; x++) {
  if (cursor_bmp[y][x] != 'X') continue;
  /* borde negro en vecinos */
  static const int dx[4] = {-1, 1, 0, 0}, dy[4] = {0, 0, -1, 1};
  for (int k = 0; k < 4; k++) {
   int nx = x + dx[k], ny = y + dy[k];
   if (nx >= 0 && nx < 12 && ny >= 0 && ny < 18 && cursor_bmp[ny][nx] == 'X') continue;
   px(cx + nx, cy + ny, 0xFF000000u);
  }
 }
 for (int y = 0; y < 18; y++) for (int x = 0; x < 12; x++)
  if (cursor_bmp[y][x] == 'X') px(cx + x, cy + y, 0xFFFFFFFFu);
}

static const char *asset_name(int s) {
 switch (s) {
  case S_DESCARGA: return "descarga";
  case S_DESCARGA_ERR: return "descarga_error";
  case S_LISTO: return "listo";
  case S_PROGRESO: return "progreso";
  case S_OK: return "ok";
  case S_ERROR: return "error";
  case S_SIGUIENTE: return "siguiente";
  case S_MENU: return "inicio";
  case S_DISCO_CONF: return "disco_conf";
  case S_DISCO_PROG: return "disco_progreso";
  case S_DISCO_OK: return "disco_ok";
  case S_DISCO_ERR: return "disco_error";
  default: return "sin_medio";
 }
}
static int has_secondary(int s) {
 return !(s == S_PROGRESO || s == S_SIN_MEDIO || s == S_MENU || s == S_DISCO_PROG || s == S_DISCO_OK);
}
static int buttons_count(int s) {
 if (menu_mode) return 4;
 if (s == S_DISCO_PROG) return 0;
 return has_secondary(s) ? 2 : 1;
}
static void state_marker(int s) {
 const char *m = "LISTO";
 switch (s) {
  case S_DESCARGA: m = "DESCARGA"; break;
  case S_DESCARGA_ERR: m = "DESCARGA_ERROR"; break;
  case S_LISTO: m = "LISTO"; break;
  case S_PROGRESO: m = "PROGRESO"; break;
  case S_OK: m = "OK"; break;
  case S_ERROR: m = "ERROR"; break;
  case S_SIGUIENTE: m = "SIGUIENTE"; break;
  case S_SIN_MEDIO: m = "SIN_MEDIO"; break;
  case S_MENU: m = "MENU"; break;
  case S_DISCO_CONF: m = "DISCO_CONF"; break;
  case S_DISCO_PROG: m = "DISCO_PROGRESO"; break;
  case S_DISCO_OK: m = "DISCO_OK"; break;
  case S_DISCO_ERR: m = "DISCO_ERROR"; break;
 }
 mark(m);
}
static void enter_state(int s) {
 state = s;
 focus = 0;
 dirty = 1;
 state_marker(s);
 mark_focus();
}

/* ---- medio de Apple ---- */
static int find_medium(char *dev, size_t n) {
 for (char c = 'a'; c <= 'z'; c++) {
  char p[64];
  snprintf(p, sizeof p, "/sys/block/vd%c/serial", c);
  FILE *f = fopen(p, "r");
  if (!f) continue;
  char b[64] = {0};
  if (fgets(b, sizeof b, f)) {
   char *nl = strchr(b, '\n'); if (nl) *nl = 0;
   if (strcmp(b, "MBAPPLE14") == 0) {
    fclose(f);
    snprintf(p, sizeof p, "/sys/block/vd%c/ro", c);
    f = fopen(p, "r");
    if (f) {
     int ro = 0; if (fscanf(f, "%d", &ro) == 1 && ro == 1) {
      fclose(f);
      snprintf(dev, n, "/dev/vd%c", c);
      return 0;
     }
     fclose(f);
    }
    continue;
   }
  }
  fclose(f);
 }
 return -1;
}

/* ---- verificacion incremental ---- */
struct Entry { unsigned long long off, len; unsigned char sha[20]; };
struct Verif {
 int active, fd, entries, idx, failed;
 unsigned long long done, total, pos, remaining;
 struct Entry e[8];
 SHA_CTX ctx;
};
static struct Verif vf;
static unsigned char *vbuf = NULL;
#define VCHUNK (16u << 20)

static int hexval(int c) {
 if (c >= '0' && c <= '9') return c - '0';
 if (c >= 'a' && c <= 'f') return c - 'a' + 10;
 if (c >= 'A' && c <= 'F') return c - 'A' + 10;
 return -1;
}
static int load_manifest(void) {
 FILE *f = fopen("/gui/manifest", "r");
 if (!f) return -1;
 vf.entries = 0;
 unsigned long long off, len;
 char hex[64];
 while (fscanf(f, "%llu %llu %63s", &off, &len, hex) == 3 && vf.entries < 8) {
  if (strlen(hex) != 40) { fclose(f); return -1; }
  struct Entry *e = &vf.e[vf.entries];
  e->off = off; e->len = len;
  for (int i = 0; i < 20; i++) {
   int a = hexval(hex[2*i]), b = hexval(hex[2*i+1]);
   if (a < 0 || b < 0) { fclose(f); return -1; }
   e->sha[i] = (unsigned char)((a << 4) | b);
  }
  vf.entries++;
 }
 fclose(f);
 return vf.entries == 6 ? 0 : -1;
}
static void verify_abort(void) {
 if (vf.fd >= 0) close(vf.fd);
 vf.fd = -1;
 vf.active = 0;
 progress = 0;
}
static int verify_start(void) {
 verify_abort();
 memset(&vf, 0, sizeof vf);
 vf.fd = -1;
 char dev[64];
 if (find_medium(dev, sizeof dev) != 0) { mark("ERROR_SIN_MEDIO"); return -1; }
 vf.fd = open(dev, O_RDONLY);
 if (vf.fd < 0) { mark("ERROR_ABRIR"); return -1; }
 unsigned long long size = 0;
 if (ioctl(vf.fd, BLKGETSIZE64, &size) != 0 || size < PKG_SIZE || size > PKG_ROUNDED) {
  close(vf.fd); vf.fd = -1; mark("ERROR_TAMANO"); return -1;
 }
 if (load_manifest() != 0) { close(vf.fd); vf.fd = -1; mark("ERROR_MANIFIESTO"); return -1; }
 if (!vbuf) {
  vbuf = malloc(VCHUNK);
  if (!vbuf) { close(vf.fd); vf.fd = -1; mark("ERROR_MEMORIA"); return -1; }
 }
 vf.total = 0;
 for (int i = 0; i < vf.entries; i++) vf.total += vf.e[i].len;
 vf.idx = 0; vf.done = 0; vf.pos = vf.e[0].off; vf.remaining = vf.e[0].len; vf.failed = 0;
 SHA1_Init(&vf.ctx);
 vf.active = 1;
 progress = 0;
 return 0;
}
static void verify_fail(const char *why) {
 mark(why);
 mark("ERROR");
 verify_abort();
 enter_state(S_ERROR);
}
static void verify_step(void) {
 if (!vf.active) return;
 unsigned long long budget = VCHUNK;
 while (budget && vf.active) {
  if (vf.remaining == 0) {
   unsigned char d[20];
   SHA1_Final(d, &vf.ctx);
   if (memcmp(d, vf.e[vf.idx].sha, 20) != 0) { verify_fail("ERROR_HUELLA"); return; }
   vf.idx++;
   if (vf.idx >= vf.entries) {
    vf.active = 0;
    progress = 1.0;
    if (vf.fd >= 0) close(vf.fd);
    vf.fd = -1;
    mark("OK");
    enter_state(S_OK);
    return;
   }
   vf.pos = vf.e[vf.idx].off;
   vf.remaining = vf.e[vf.idx].len;
   SHA1_Init(&vf.ctx);
   continue;
  }
  size_t want = vf.remaining < budget ? (size_t)vf.remaining : (size_t)budget;
  ssize_t n = pread(vf.fd, vbuf, want, (off_t)vf.pos);
  if (n <= 0) { verify_fail("ERROR_LECTURA"); return; }
  SHA1_Update(&vf.ctx, vbuf, (size_t)n);
  vf.pos += (unsigned long long)n;
  vf.remaining -= (unsigned long long)n;
  vf.done += (unsigned long long)n;
  budget -= (unsigned long long)n;
 }
 progress = vf.total ? (double)vf.done / (double)vf.total : 0;
 dirty = 1;
}

/* ---- acciones de botones ---- */
static pid_t disco_pid = -1;
static int disco_lanzar(void) {
 mark("DISCO_INICIO");
 pid_t p = fork();
 if (p < 0) return -1;
 if (p == 0) {
  int fd = open("/run/disco.log", O_WRONLY | O_CREAT | O_TRUNC, 0600);
  if (fd >= 0) { dup2(fd, 1); dup2(fd, 2); close(fd); }
  execl("/bin/preparar-disco", "preparar-disco", (char *)NULL);
  _exit(127);
 }
 disco_pid = p;
 return 0;
}
static void disco_poll(void) {
 if (disco_pid <= 0) return;
 int st; pid_t r = waitpid(disco_pid, &st, WNOHANG);
 if (r == disco_pid) {
  disco_pid = -1;
  if (WIFEXITED(st) && WEXITSTATUS(st) == 0) enter_state(S_DISCO_OK);
  else enter_state(S_DISCO_ERR);
 }
}
static int hit_button(double ux, double uy) {
 if (menu_mode) {
  for (int i = 0; i < 4; i++) {
   const struct Rect *r = &menu_rects[i];
   if (ux >= r->x && ux <= r->x + r->w && uy >= r->y && uy <= r->y + r->h) return i;
  }
  return -1;
 }
 if (buttons_count(state) == 0) return -1;
 if (uy < UIB_Y || uy > UIB_Y + UIB_H) return -1;
 if (ux >= UIB_PRI_X && ux <= UIB_PRI_X + UIB_PRI_W) return 0;
 if (has_secondary(state) && ux >= UIB_SEC_X && ux <= UIB_SEC_X + UIB_SEC_W) return 1;
 return -1;
}
static void activate(int btn) {
 if (menu_mode) {
  mark("CLICK");
  if (btn == 0) { mark("ELEGIR:INSTALAR"); finish(0); }
  else if (btn == 1) { mark("ELEGIR:VERIFICAR"); finish(1); }
  else if (btn == 2) { mark("ELEGIR:PREPARAR"); finish(2); }
  else { mark("ELEGIR:APAGAR"); finish(4); }
  return;
 }
 mark(btn == 0 ? "CLICK:PRI" : "CLICK:SEC");
 switch (state) {
  case S_DESCARGA:
   if (btn == 0) { mark("VOLVER_RED"); finish(2); }
   else { mark("APAGAR"); finish(4); }
   break;
  case S_DESCARGA_ERR:
   if (btn == 0) { dl_error = 0; dl_progress = 0; mark("REINTENTAR"); enter_state(S_DESCARGA); }
   else { mark("VOLVER_RED"); finish(2); }
   break;
  case S_LISTO:
   if (btn == 0) {
    if (verify_start() == 0) enter_state(S_PROGRESO);
    else enter_state(S_ERROR);
   } else { mark("VOLVER_RED"); finish(2); }
   break;
  case S_PROGRESO:
   if (btn == 0) { verify_abort(); mark("CANCEL_VERIF"); enter_state(S_LISTO); }
   break;
  case S_OK:
   if (btn == 0) enter_state(S_SIGUIENTE);
   else enter_state(S_LISTO);
   break;
  case S_ERROR:
   if (btn == 0) {
    if (verify_start() == 0) enter_state(S_PROGRESO);
    else enter_state(S_ERROR);
   } else enter_state(S_LISTO);
   break;
  case S_SIGUIENTE:
   if (btn == 0) { mark("FIN"); finish(0); }
   else enter_state(S_LISTO);
   break;
  case S_SIN_MEDIO:
   mark("FIN"); finish(0);
   break;
  case S_DISCO_CONF:
   if (btn == 0) {
    if (disco_lanzar() == 0) enter_state(S_DISCO_PROG);
    else enter_state(S_DISCO_ERR);
   } else { mark("VOLVER"); finish(0); }
   break;
  case S_DISCO_OK:
   mark("VOLVER"); finish(0);
   break;
  case S_DISCO_ERR:
   if (btn == 0) {
    if (disco_lanzar() == 0) enter_state(S_DISCO_PROG);
    else enter_state(S_DISCO_ERR);
   } else { mark("VOLVER"); finish(0); }
   break;
  case S_DISCO_PROG:
   break;
 }
}
static void escape_action(void) {
 switch (state) {
  case S_DESCARGA:
  case S_DESCARGA_ERR:
  case S_LISTO:
   mark("VOLVER_RED"); finish(2); break;
  case S_PROGRESO:
   verify_abort(); mark("CANCEL_VERIF"); enter_state(S_LISTO); break;
  case S_OK:
  case S_ERROR:
  case S_SIGUIENTE:
   enter_state(S_LISTO); break;
  case S_SIN_MEDIO:
   mark("FIN"); finish(0); break;
  case S_DISCO_CONF:
  case S_DISCO_OK:
  case S_DISCO_ERR:
   mark("VOLVER"); finish(0); break;
  case S_DISCO_PROG:
   break;
 }
}
/* ---- teclado y puntero (evdev) ---- */
static int kb_fd[8], nkb = 0;
struct Ptr { int fd, absolute, minx, maxx, miny, maxy, last_ax, last_ay, has_ax, has_ay; };
static struct Ptr ptr[4];
static int nptr = 0;
static int testbit(const unsigned long *b, int bit) {
 return (int)((b[bit / (8 * sizeof(unsigned long))] >> (bit % (8 * sizeof(unsigned long)))) & 1UL);
}
static void update_cursor_from_abs(struct Ptr *q);
static void add_inputs(void) {
 for (int i = 0; i < 32; i++) {
  char p[32];
  snprintf(p, sizeof p, "/dev/input/event%d", i);
  int fd = open(p, O_RDONLY | O_NONBLOCK);
  if (fd < 0) continue;
  unsigned long ev[4] = {0}, keys[(KEY_MAX / (8 * sizeof(long))) + 2] = {0};
  if (ioctl(fd, EVIOCGBIT(0, sizeof ev), ev) < 0) { close(fd); continue; }
  ioctl(fd, EVIOCGBIT(EV_KEY, sizeof keys), keys);
  int has_key = testbit(ev, EV_KEY), has_rel = testbit(ev, EV_REL), has_abs = testbit(ev, EV_ABS);
  int keyboard = has_key && (testbit(keys, KEY_A) || testbit(keys, KEY_ENTER)) && !has_rel && !has_abs;
  if (keyboard) {
   if (nkb < 8) { kb_fd[nkb++] = fd; mark("DEV:KEYBOARD"); continue; }
   close(fd); continue;
  }
  if ((has_rel || has_abs) && (testbit(keys, BTN_LEFT) || testbit(keys, BTN_TOUCH))) {
   if (nptr < 4) {
    struct Ptr *q = &ptr[nptr++];
    memset(q, 0, sizeof *q);
    q->fd = fd; q->absolute = has_abs;
    if (has_abs) {
     struct input_absinfo ai;
     if (ioctl(fd, EVIOCGABS(ABS_X), &ai) == 0) {
      q->minx = ai.minimum; q->maxx = ai.maximum;
      q->last_ax = ai.value; q->has_ax = 1;
     }
     if (ioctl(fd, EVIOCGABS(ABS_Y), &ai) == 0) {
      q->miny = ai.minimum; q->maxy = ai.maximum;
      q->last_ay = ai.value; q->has_ay = 1;
     }
     if (q->maxx <= q->minx) q->maxx = 32767;
     if (q->maxy <= q->miny) q->maxy = 32767;
    }
    mark("DEV:MOUSE");
    continue;
   }
  }
  close(fd);
 }
}
static void update_cursor_from_abs(struct Ptr *q) {
 if (!q->has_ax || !q->has_ay) return;
 double fx = (double)(q->last_ax - q->minx) / (double)(q->maxx - q->minx) * fb_w;
 double fy = (double)(q->last_ay - q->miny) / (double)(q->maxy - q->miny) * fb_h;
 mouse_x = (fx - fb_offx) * UI_W / fb_cw;
 mouse_y = (fy - fb_offy) * UI_H / fb_ch;
 if (mouse_x < 0) mouse_x = 0; if (mouse_x > UI_W - 1) mouse_x = UI_W - 1;
 if (mouse_y < 0) mouse_y = 0; if (mouse_y > UI_H - 1) mouse_y = UI_H - 1;
}
static void pointer_moved(void) {
 int h = hit_button(mouse_x, mouse_y);
 if (h >= 0 && h != focus) { focus = h; mark_focus(); }
 dirty = 1;
}
static void handle_key(int code) {
 if (code == KEY_LEFT || code == KEY_RIGHT || code == KEY_UP || code == KEY_DOWN || code == KEY_TAB) {
  if (menu_mode) {
   if (code == KEY_UP || code == KEY_LEFT) focus = (focus + 3) % 4;
   else focus = (focus + 1) % 4;
   mark_focus();
  } else if (buttons_count(state) == 2) {
   focus = focus ? 0 : 1;
   mark_focus();
  }
  dirty = 1;
 } else if (code == KEY_ENTER || code == KEY_KPENTER || code == KEY_SPACE) {
  if (buttons_count(state) > 0) activate(focus);
 } else if (code == KEY_ESC) {
  if (!menu_mode) escape_action();
 }
}
static void handle_event(struct input_event *ev, int is_kb, struct Ptr *q) {
 if (is_kb) {
  if (ev->type == EV_KEY && ev->value == 1) handle_key(ev->code);
  return;
 }
 if (!q) return;
 if (ev->type == EV_ABS) {
  if (ev->code == ABS_X) { q->last_ax = ev->value; q->has_ax = 1; }
  if (ev->code == ABS_Y) { q->last_ay = ev->value; q->has_ay = 1; }
  if (q->absolute && (ev->code == ABS_X || ev->code == ABS_Y)) { update_cursor_from_abs(q); pointer_moved(); }
 } else if (ev->type == EV_REL) {
  if (ev->code == REL_X) { mouse_x += ev->value * 0.75; }
  if (ev->code == REL_Y) { mouse_y += ev->value * 0.75; }
  if (mouse_x < 0) mouse_x = 0; if (mouse_x > UI_W - 1) mouse_x = UI_W - 1;
  if (mouse_y < 0) mouse_y = 0; if (mouse_y > UI_H - 1) mouse_y = UI_H - 1;
  pointer_moved();
 } else if (ev->type == EV_KEY && (ev->code == BTN_LEFT || ev->code == BTN_TOUCH) && ev->value == 1) {
  int h = hit_button(mouse_x, mouse_y);
  if (h >= 0) {
   if (h != focus) { focus = h; mark_focus(); }
   dirty = 1;
   activate(h);
  } else mark("CLICK:NINGUNO");
 }
}
static void read_devices(void) {
 struct input_event ev;
 for (int i = 0; i < nkb; i++)
  while (read(kb_fd[i], &ev, sizeof ev) == (ssize_t)sizeof ev) handle_event(&ev, 1, NULL);
 for (int i = 0; i < nptr; i++)
  while (read(ptr[i].fd, &ev, sizeof ev) == (ssize_t)sizeof ev) handle_event(&ev, 0, &ptr[i]);
}

/* ---- progreso desde /run/serie (lo escribe un lector de ttyS1 en segundo plano) ---- */
static void read_tty1(void) {
 int fd = open("/run/serie", O_RDONLY);
 if (fd < 0) return;
 char b[128];
 ssize_t n = read(fd, b, sizeof b - 1);
 close(fd);
 unlink("/run/serie");
 if (n <= 0) return;
 b[n] = 0;
 while (n > 0 && (b[n-1] == '\n' || b[n-1] == '\r')) b[--n] = 0;
 if (strcmp(b, "READY") == 0) return;
 if (strcmp(b, "ERROR") == 0) {
  if (state == S_DESCARGA) { dl_error = 1; enter_state(S_DESCARGA_ERR); }
  return;
 }
 int ok = 1;
 for (int k = 0; k < n; k++) if (!isdigit((unsigned char)b[k])) { ok = 0; break; }
 if (ok) {
  int v = atoi(b);
  if (v >= 0 && v <= 100) { dl_progress = v / 100.0; dirty = 1; }
 }
}

/* ---- framebuffer ---- */
static int fb_init(void) {
 fb_fd = open("/dev/fb0", O_RDWR);
 if (fb_fd < 0) return -1;
 struct fb_var_screeninfo v; struct fb_fix_screeninfo s;
 if (ioctl(fb_fd, FBIOGET_VSCREENINFO, &v) || ioctl(fb_fd, FBIOGET_FSCREENINFO, &s) || v.bits_per_pixel != 32) return -1;
 fb_w = (int)v.xres; fb_h = (int)v.yres; fb_pitch = (int)s.line_length;
 v.activate = FB_ACTIVATE_NOW | FB_ACTIVATE_FORCE;
 ioctl(fb_fd, FBIOPUT_VSCREENINFO, &v);
 fb_map = mmap(NULL, (size_t)s.smem_len ? (size_t)s.smem_len : (size_t)fb_pitch * (size_t)fb_h,
               PROT_READ | PROT_WRITE, MAP_SHARED, fb_fd, 0);
 if (fb_map == MAP_FAILED) { fb_map = NULL; return -1; }
 fb_cw = fb_w * 3 > fb_h * 4 ? fb_h * 4 / 3 : fb_w;
 fb_ch = fb_cw * 3 / 4;
 fb_offx = (fb_w - fb_cw) / 2;
 fb_offy = (fb_h - fb_ch) / 2;
 return 0;
}
static void fb_blit(void) {
 if (fb_fd < 0 || !fb_map) return;
 static uint32_t *row = NULL;
 if (!row) row = malloc((size_t)fb_w * 4);
 if (!row) return;
 for (int y = 0; y < fb_h; y++) {
  int b = y - fb_offy;
  for (int x = 0; x < fb_w; x++) {
   int a = x - fb_offx;
   if (a >= 0 && a < fb_cw && b >= 0 && b < fb_ch) {
    int sx = (int)((long long)a * UI_W / fb_cw);
    int sy = (int)((long long)b * UI_H / fb_ch);
    if (sx >= UI_W) sx = UI_W - 1;
    if (sy >= UI_H) sy = UI_H - 1;
    row[x] = canvas[sy * UI_W + sx];
   } else row[x] = 0xFFf6f7faU;
  }
  memcpy(fb_map + (size_t)y * (size_t)fb_pitch, row, (size_t)fb_w * 4);
 }
}
static int load_asset(int s) {
 if (s == current_asset) return 0;
 char p[64];
 snprintf(p, sizeof p, "/gui/%s", asset_name(s));
 int fd = open(p, O_RDONLY);
 if (fd < 0) return -1;
 size_t need = sizeof base, got = 0;
 while (got < need) {
  ssize_t n = read(fd, (char *)base + got, need - got);
  if (n <= 0) { close(fd); return -1; }
  got += (size_t)n;
 }
 close(fd);
 current_asset = s;
 return 0;
}
static void render(void) {
 if (load_asset(state) != 0) return;
 memcpy(canvas, base, sizeof canvas);
 if (state == S_DESCARGA || state == S_PROGRESO || state == S_DISCO_PROG) {
  double f;
  if (state == S_DESCARGA) f = dl_progress;
  else if (state == S_PROGRESO) f = progress;
  else {
   int v = 0; FILE *pf = fopen("/run/disco.estado", "r");
   if (pf) { if (fscanf(pf, "%d", &v) != 1) v = 0; fclose(pf); }
   if (v < 0) v = 0; if (v > 100) v = 100;
   f = v / 100.0;
  }
  if (f < 0) f = 0; if (f > 1) f = 1;
  int w = (int)(BAR_W * f + 0.5);
  if (w > 0) fill_rect(BAR_X, BAR_Y, BAR_X + w - 1, BAR_Y + BAR_H - 1, C_BLUE);
  draw_percent(400, 469, (int)(f * 100 + 0.5), C_BLUE);
 }
 if (buttons_count(state) > 0) {
  if (menu_mode) {
   const struct Rect *r = &menu_rects[focus];
   rect_border(r->x - 4, r->y - 4, r->x + r->w + 3, r->y + r->h + 3, 3, C_RING);
  } else {
   int bx, bw;
   if (focus == 0 || buttons_count(state) == 1) { bx = UIB_PRI_X; bw = UIB_PRI_W; }
   else { bx = UIB_SEC_X; bw = UIB_SEC_W; }
   rect_border(bx - 4, UIB_Y - 4, bx + bw + 3, UIB_Y + UIB_H + 3, 3, C_RING);
  }
 }
 draw_cursor((int)mouse_x, (int)mouse_y);
 fb_blit();
 dirty = 0;
}

static long ms_between(struct timespec *a, struct timespec *b) {
 return (long)(b->tv_sec - a->tv_sec) * 1000L + (long)(b->tv_nsec - a->tv_nsec) / 1000000L;
}

int main(int argc, char **argv) {
 int revisar = (argc > 1 && strcmp(argv[1], "revisar") == 0);
 int disco_mode = (argc > 1 && strcmp(argv[1], "disco") == 0);
 menu_mode = (argc > 1 && strcmp(argv[1], "menu") == 0);
 if (fb_init() != 0) return 1;
 add_inputs();
 char dev[64];
 if (menu_mode) {
  mark("MODO:MENU");
  enter_state(S_MENU);
 } else if (disco_mode) {
  mark("MODO:DISCO");
  enter_state(S_DISCO_CONF);
 } else {
  mark(revisar ? "MODO:REVISAR" : "MODO:FLUJO");
  int hay = (find_medium(dev, sizeof dev) == 0);
  if (revisar) enter_state(hay ? S_LISTO : S_SIN_MEDIO);
  else enter_state(hay ? S_LISTO : S_DESCARGA);
 }
 struct timespec last_media = {0, 0}, last_draw = {0, 0};
 while (running) {
  struct timespec now; clock_gettime(CLOCK_MONOTONIC, &now);
  if (state == S_PROGRESO) verify_step();
  if (state == S_DISCO_PROG) { disco_poll(); dirty = 1; }
  if (state == S_DESCARGA && ms_between(&last_media, &now) >= 300) {
   last_media = now;
   if (find_medium(dev, sizeof dev) == 0) enter_state(S_LISTO);
  }
  struct pollfd fds[16]; int nf = 0;
  for (int i = 0; i < nkb; i++) { fds[nf].fd = kb_fd[i]; fds[nf].events = POLLIN; nf++; }
  for (int i = 0; i < nptr; i++) { fds[nf].fd = ptr[i].fd; fds[nf].events = POLLIN; nf++; }
  poll(fds, nf, state == S_PROGRESO ? 2 : 30);
  read_devices();
  if (!running) break;
  if (state == S_DESCARGA) read_tty1();
  if (dirty) {
   clock_gettime(CLOCK_MONOTONIC, &now);
   long ms = ms_between(&last_draw, &now);
   if ((state != S_PROGRESO && state != S_DISCO_PROG) || ms >= 50) {
    render();
    last_draw = now;
   }
  }
 }
 if (vf.fd >= 0) close(vf.fd);
 _exit(exit_code);
}
