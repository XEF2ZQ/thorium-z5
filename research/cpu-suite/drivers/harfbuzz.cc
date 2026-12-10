// int: HarfBuzz text shaping (Chromium's text shaper). HarfBuzz's own shaping benchmark pairs:
// English (Roboto), Persian (Amiri, Noto Nastaliq Urdu, Gulzar) and Duployan, shaped line by line.
// Checksum: glyph ids, clusters and positions of every shaped line.
#include "harness.h"
#include "hb.h"

static const char *PAIRS[][2] = {
    {"Roboto-Regular.ttf", "en-thelittleprince.txt"},  {"Roboto-Regular.ttf", "en-words.txt"},
    {"Amiri-Regular.ttf", "fa-thelittleprince.txt"},   {"NotoNastaliqUrdu-Regular.ttf", "fa-thelittleprince.txt"},
    {"NotoNastaliqUrdu-Regular.ttf", "fa-words.txt"},  {"Gulzar-Regular.ttf", "fa-thelittleprince.txt"},
    {"NotoSansDuployan-Regular.otf", "duployan.txt"},
};

static uint64_t run(const char *in, int scale) {
  char dir[1024];
  uint64_t ck = H_FNV0;
  hb_buffer_t *buf = hb_buffer_create();
  for (auto &p : PAIRS) {
    size_t fl, tl;
    snprintf(dir, sizeof dir, "%s\\fonts", in);
    unsigned char *fdata = h_read(dir, p[0], &fl);
    snprintf(dir, sizeof dir, "%s\\texts", in);
    unsigned char *text = h_read(dir, p[1], &tl);
    hb_blob_t *blob = hb_blob_create((const char *)fdata, (unsigned)fl, HB_MEMORY_MODE_READONLY, nullptr, nullptr);
    hb_face_t *face = hb_face_create(blob, 0);
    hb_font_t *font = hb_font_create(face);
    for (int rep = 0; rep < scale; rep++) {
      const char *s = (const char *)text, *end = s + tl;
      while (s < end) {
        const char *e = (const char *)memchr(s, '\n', end - s);
        if (!e) e = end;
        hb_buffer_clear_contents(buf);
        hb_buffer_add_utf8(buf, s, (int)(e - s), 0, (int)(e - s));
        hb_buffer_guess_segment_properties(buf);
        hb_shape(font, buf, nullptr, 0);
        unsigned n;
        hb_glyph_info_t *gi = hb_buffer_get_glyph_infos(buf, &n);
        hb_glyph_position_t *gp = hb_buffer_get_glyph_positions(buf, &n);
        if (rep == 0) {
          for (unsigned i = 0; i < n; i++) {
            ck = h_fnv(ck, &gi[i].codepoint, 4);
            ck = h_fnv(ck, &gi[i].cluster, 4);
          }
          ck = h_fnv(ck, gp, n * sizeof *gp);
        }
        s = e + 1;
      }
    }
    hb_font_destroy(font);
    hb_face_destroy(face);
    hb_blob_destroy(blob);
    free(fdata);
    free(text);
  }
  hb_buffer_destroy(buf);
  return ck;
}
H_MAIN("harfbuzz")
