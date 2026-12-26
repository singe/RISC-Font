/* Thin browser bridge. No RISC-V CPU or command interpreter outside the TTF. */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <ft2build.h>
#include FT_FREETYPE_H
#include FT_MULTIPLE_MASTERS_H

enum { AXES=4287, PIXELS=4480, CHECKPOINT=6336, POINTS=24258, SCREEN_POINTS=17920 };
static FT_Library library;
static FT_Long font_length;
static unsigned char font_data[1048576], screen[PIXELS], checkpoint[CHECKPOINT], bitmap[1048576];
static FT_Fixed coordinates[AXES];
static int committed,width,height,major,minor,patch;
unsigned char *font_ptr(void){ return font_data; }
FT_Fixed *coords_ptr(void){ return coordinates; }
unsigned char *screen_ptr(void){ return screen; }
unsigned char *state_ptr(void){ return checkpoint; }
unsigned char *bitmap_ptr(void){ return bitmap; }
int get_committed(void){ return committed; }
int get_width(void){ return width; }
int get_height(void){ return height; }
int get_major(void){ return major; }
int get_minor(void){ return minor; }
int get_patch(void){ return patch; }
int boot(int len){
 if(len<1||len>(int)sizeof(font_data))return -1;
 font_length=len;
 if(!library){
  FT_Error e=FT_Init_FreeType(&library);if(e)return e;
  FT_Library_Version(library,&major,&minor,&patch);
 }
 return 0;
}
int draw_font(int hint){
 FT_Face face=NULL; FT_Error err;
 committed=width=height=0;
 if(!library||font_length<=0)return -1;
 err=FT_New_Memory_Face(library,font_data,font_length,0,&face);if(err)return err;
 err=FT_Set_Pixel_Sizes(face,0,40);if(err)goto out;
 err=FT_Set_Var_Design_Coordinates(face,AXES,coordinates);if(err)goto out;
 err=FT_Load_Char(face,0xe000,FT_LOAD_NO_BITMAP|(hint?0:FT_LOAD_NO_HINTING));if(err)goto out;
 FT_Outline *o=&face->glyph->outline;
 if(o->n_points!=POINTS){err=-2;goto out;}
 for(int i=0;i<PIXELS;i++){
  FT_Pos lo=o->points[i*4].y,hi=lo;
  for(int j=1;j<4;j++){FT_Pos y=o->points[i*4+j].y;if(y<lo)lo=y;if(y>hi)hi=y;}
  screen[i]=hi>lo;
 }
 if(hint&&o->points[SCREEN_POINTS].y==173&&(o->points[SCREEN_POINTS+1].y==82||o->points[SCREEN_POINTS+1].y==83)){
  for(int i=0;i<CHECKPOINT;i++){
   FT_Pos v=o->points[SCREEN_POINTS+2+i].y;
   if(v<0||v>255){err=-3;goto out;}
   checkpoint[i]=(unsigned char)v;
  }
  committed=(o->points[SCREEN_POINTS+1].y==83)?2:1;
 }
 err=FT_Render_Glyph(face->glyph,FT_RENDER_MODE_NORMAL);if(err)goto out;
 FT_Bitmap *b=&face->glyph->bitmap;
 if(b->width>2048||b->rows>512||b->width*b->rows>sizeof(bitmap)||b->pixel_mode!=FT_PIXEL_MODE_GRAY){err=-4;goto out;}
 width=b->width;height=b->rows;
 for(int y=0;y<height;y++){
  const unsigned char *row=b->pitch>=0?b->buffer+y*b->pitch:b->buffer+(height-1-y)*(-b->pitch);
  memcpy(bitmap+y*width,row,width);
 }
out:
 FT_Done_Face(face);
 if(err)committed=width=height=0;
 return err;
}
