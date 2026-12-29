// Single-face, left-to-right paragraph renderer. One instance per document.
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <ft2build.h>
#include FT_FREETYPE_H
#include "hb.h"
#include "hb-ot.h"

typedef struct {int left,top,w,h; uint8_t *mask;} Image;
typedef struct {unsigned gid; int x,y;} Placement;
static FT_Library library;
static FT_Face face;
static hb_font_t *font;
static hb_buffer_t *buf;
static Image **cache;
static uint16_t *text;
static unsigned capacity,width,line,asc;
static Placement *old;
static unsigned *old_starts,old_lines,bufsize;
static int equal_line(Placement *now,unsigned *starts,unsigned a,unsigned b){
 unsigned n=starts[a+1]-starts[a];
 return n==old_starts[b+1]-old_starts[b]&&
   !memcmp(now+starts[a],old+old_starts[b],n*sizeof(Placement));
}
static uint32_t *pixels;
static unsigned meta[9];
unsigned *info(void){return meta;}
void *reserve(unsigned size){return malloc(size);}
uint16_t *setup(char *bytes,unsigned len,unsigned px,unsigned w,unsigned limit){
 if(!bytes||!len||!w||w>4096||!px||px>256||!limit||limit>65536)return NULL;
 if(FT_Init_FreeType(&library)||FT_New_Memory_Face(library,(FT_Byte*)bytes,len,0,&face)||
    FT_Set_Pixel_Sizes(face,0,px))return NULL;
 hb_blob_t *blob=hb_blob_create(bytes,len,HB_MEMORY_MODE_READONLY,NULL,NULL);
 hb_face_t *hf=hb_face_create(blob,0);
 font=hb_font_create(hf);
 hb_ot_font_set_funcs(font);
 hb_font_set_scale(font,px*64,px*64);
 hb_font_set_ppem(font,px,px);
 hb_face_destroy(hf);hb_blob_destroy(blob);
 buf=hb_buffer_create();
 cache=calloc(face->num_glyphs,sizeof(*cache));
 width=w;capacity=limit;
 asc=(face->size->metrics.ascender+32)>>6;
 line=(face->size->metrics.height+32)>>6;
 if(!line||!cache)return NULL;
 text=malloc(limit*sizeof(*text));
 return text;
}
static int glyph(unsigned id){
 if(id>=(unsigned)face->num_glyphs)return -1;
 if(cache[id])return 0;
 FT_Error err=FT_Load_Glyph(face,id,FT_LOAD_NO_AUTOHINT|FT_LOAD_NO_BITMAP);
 if(err)return err;
 FT_GlyphSlot slot=face->glyph;
 err=FT_Render_Glyph(slot,FT_RENDER_MODE_NORMAL);
 if(err)return err;
 FT_Bitmap *b=&slot->bitmap;
 if(b->pixel_mode!=FT_PIXEL_MODE_GRAY||b->width>8192||b->rows>8192)return -2;
 Image *im=calloc(1,sizeof(Image));
 if(!im)return -3;
 im->left=slot->bitmap_left;im->top=slot->bitmap_top;
 im->w=b->width;im->h=b->rows;
 if(im->w&&im->h){
  im->mask=malloc(im->w*im->h);
  if(!im->mask)return -3;
  for(int y=0;y<im->h;y++)memcpy(im->mask+y*im->w,b->buffer+y*b->pitch,im->w);
 }
 cache[id]=im;meta[8]++;
 return 0;
}
static void paint(Placement p,int row){
 Image *im=cache[p.gid];
 if(!im->mask)return;
 int left=p.x+im->left,top=row*line+asc-p.y-im->top;
 int lo=row*line,hi=lo+line;
 for(int y=0;y<im->h;y++){
  int yy=top+y;
  if(yy<lo||yy>=hi)continue;
  for(int x=0;x<im->w;x++){
   int xx=left+x;
   if((unsigned)xx>=width)continue;
   unsigned a=im->mask[y*im->w+x];
   if(a){
    uint32_t *dst=pixels+yy*width+xx;
    unsigned alpha=a+((*dst>>24)*(255-a)+127)/255;
    *dst=(alpha<<24)|0xffffff;
   }
  }
 }
}
int draw(unsigned n,unsigned caret){
 if(n>capacity||caret>n)return -4;
 hb_buffer_reset(buf);
 hb_buffer_add_utf16(buf,text,n,0,n);
 hb_buffer_set_direction(buf,HB_DIRECTION_LTR);
 hb_buffer_guess_segment_properties(buf);
 if(!hb_shape_full(font,buf,NULL,0,NULL))return -5;
 unsigned count=hb_buffer_get_length(buf);
 hb_glyph_info_t *ids=hb_buffer_get_glyph_infos(buf,NULL);
 hb_glyph_position_t *pos=hb_buffer_get_glyph_positions(buf,NULL);
 Placement *now=calloc(count+1,sizeof(Placement));
 unsigned *starts=calloc(count+2,sizeof(unsigned));
 if(!now||!starts)return -3;
 int x=0,found=0;
 unsigned r=0;
 for(unsigned i=0;i<count;i++){
  int advance=pos[i].x_advance;
  if(x>0&&x+advance>(int)width*64){starts[++r]=i;x=0;}
  if(!found&&ids[i].cluster>=caret){meta[5]=(x+32)/64;meta[6]=r*line;found=1;}
  now[i]=(Placement){ids[i].codepoint,(x+pos[i].x_offset+32)>>6,(pos[i].y_offset+32)>>6};
  x+=advance;
  int err=glyph(ids[i].codepoint);
  if(err)return err;
 }
 if(!found){meta[5]=(x+32)/64;meta[6]=r*line;}
 starts[r+1]=count;
 unsigned h=(r+1)*line;
 if(h>16384||h*width>16777216)return -6;
 // Keep unchanged leading and trailing lines, even across soft wraps.
 unsigned lines=r+1,first=0,tail=0;
 while(first<lines&&first<old_lines&&equal_line(now,starts,first,first))first++;
 while(first+tail<lines&&first+tail<old_lines&&
       equal_line(now,starts,lines-1-tail,old_lines-1-tail))tail++;
 unsigned changed=lines-first-tail;
 if(changed*line>bufsize){
  free(pixels);bufsize=changed*line;
  pixels=malloc(bufsize*width*4);
  if(!pixels)return -3;
 }
 if(changed)memset(pixels,0,changed*line*width*4);
 for(unsigned row=first;row<lines-tail;row++)
  for(unsigned j=starts[row];j<starts[row+1];j++)paint(now[j],row-first);
 free(old);free(old_starts);old=now;old_starts=starts;old_lines=lines;
 meta[0]=(uintptr_t)pixels;meta[1]=width;meta[2]=h;meta[3]=first*line;
 meta[4]=changed*line;meta[7]=line;
 return 0;
}
