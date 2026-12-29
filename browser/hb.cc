#include "harfbuzz.cc"
static hb_font_t *font;
static hb_buffer_t *buf;
static uint16_t input[4096];
extern "C" {
void *start(unsigned); uint16_t *setup(const char *,unsigned); hb_glyph_info_t *shape(unsigned); unsigned count();
void *start(unsigned size){
  return malloc(size);
}
uint16_t *setup(const char *data,unsigned size){
  auto blob=hb_blob_create(data,size,HB_MEMORY_MODE_READONLY,NULL,NULL);
  auto face=hb_face_create(blob,0);
  font=hb_font_create(face);
  hb_ot_font_set_funcs(font);
  hb_face_destroy(face);hb_blob_destroy(blob);
  buf=hb_buffer_create();
  return input;
}
hb_glyph_info_t *shape(unsigned n){
  if(n>4096)return nullptr;
  hb_buffer_reset(buf);
  hb_buffer_add_utf16(buf,input,n,0,n);
  hb_buffer_set_direction(buf,HB_DIRECTION_LTR);
  hb_buffer_set_script(buf,HB_SCRIPT_LATIN);
  hb_buffer_set_language(buf,hb_language_from_string("en",-1));
  if(!hb_shape_full(font,buf,nullptr,0,nullptr))return nullptr;
  return hb_buffer_get_glyph_infos(buf,nullptr);
}
unsigned count(){return hb_buffer_get_length(buf);}
}
