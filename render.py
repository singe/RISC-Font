"""Direct system FreeType renderer. No RISC-V execution occurs in this host."""
import ctypes as C
import ctypes.util
from pathlib import Path
from PIL import Image
import time, os
libpath=os.getenv('FT_LIBRARY') or ctypes.util.find_library('freetype')
if not libpath:
    libpath=next((str(p) for p in (Path('/opt/homebrew/lib/libfreetype.dylib'),Path('/usr/local/lib/libfreetype.dylib')) if p.exists()),None)
if not libpath:raise RuntimeError('FreeType not found; install it or set FT_LIBRARY to the library path')
L=C.CDLL(libpath);P=C.c_void_p
def fn(n,rest,*args):
 o=getattr(L,n);o.restype=rest;o.argtypes=args;return o
class Generic(C.Structure):_fields_=[('data',P),('finalizer',P)]
class BBox(C.Structure):_fields_=[(x,C.c_long) for x in ['xMin','yMin','xMax','yMax']]
class Vector(C.Structure):_fields_=[('x',C.c_long),('y',C.c_long)]
class FaceRec(C.Structure):
 _fields_=[('num_faces',C.c_long),('face_index',C.c_long),('face_flags',C.c_long),('style_flags',C.c_long),('num_glyphs',C.c_long),
           ('family_name',C.c_char_p),('style_name',C.c_char_p),('num_fixed_sizes',C.c_int),('available_sizes',P),
           ('num_charmaps',C.c_int),('charmaps',P),('generic',Generic),('bbox',BBox),('units_per_EM',C.c_ushort),
           ('ascender',C.c_short),('descender',C.c_short),('height',C.c_short),('max_advance_width',C.c_short),
           ('max_advance_height',C.c_short),('underline_position',C.c_short),('underline_thickness',C.c_short),
           ('glyph',P),('size',P),('charmap',P)]
class Metrics(C.Structure):_fields_=[(x,C.c_long) for x in ['width','height','horiBearingX','horiBearingY','horiAdvance','vertBearingX','vertBearingY','vertAdvance']]
class Bitmap(C.Structure):_fields_=[('rows',C.c_uint),('width',C.c_uint),('pitch',C.c_int),('buffer',C.POINTER(C.c_ubyte)),('num_grays',C.c_ushort),('pixel_mode',C.c_ubyte),('palette_mode',C.c_ubyte),('palette',P)]
class Outline(C.Structure):_fields_=[('n_contours',C.c_short),('n_points',C.c_short),('points',C.POINTER(Vector)),('tags',P),('contours',P),('flags',C.c_int)]
class Slot(C.Structure):_fields_=[('library',P),('face',P),('next',P),('glyph_index',C.c_uint),('generic',Generic),
                             ('metrics',Metrics),('linearHoriAdvance',C.c_long),('linearVertAdvance',C.c_long),('advance',Vector),
                             ('format',C.c_uint),('bitmap',Bitmap),('bitmap_left',C.c_int),('bitmap_top',C.c_int),('outline',Outline)]
init=fn('FT_Init_FreeType',C.c_int,C.POINTER(P));newface=fn('FT_New_Face',C.c_int,P,C.c_char_p,C.c_long,C.POINTER(P));size=fn('FT_Set_Pixel_Sizes',C.c_int,P,C.c_uint,C.c_uint)
load=fn('FT_Load_Char',C.c_int,P,C.c_ulong,C.c_int32);var=fn('FT_Set_Var_Design_Coordinates',C.c_int,P,C.c_uint,C.POINTER(C.c_long))
render=fn('FT_Render_Glyph',C.c_int,P,C.c_int);done=fn('FT_Done_Face',C.c_int,P);donelib=fn('FT_Done_FreeType',C.c_int,P)
version=fn('FT_Library_Version',None,P,C.POINTER(C.c_int),C.POINTER(C.c_int),C.POINTER(C.c_int))
def check(code):
 if code:raise RuntimeError(f'FreeType error {code:#x}')
def run(command,font='RISC-Font-PoC.ttf',hint=True,px=100):
 assert len(command.encode('ascii'))<=8 and '\x00' not in command
 lib=P();check(init(C.byref(lib)));face=P()
 try:
  check(newface(lib,str(Path(font)).encode(),0,C.byref(face)))
  vs=[C.c_int() for _ in range(3)];version(lib,*map(C.byref,vs))
  check(size(face,0,px));raw=command.encode('ascii').ljust(8,b'\0')
  coords=(C.c_long*8)(*[b*65536 for b in raw]);check(var(face,8,coords))
  t=time.perf_counter();check(load(face,65,128 | (0 if hint else 2)));ms=(time.perf_counter()-t)*1000
  rec=C.cast(face,C.POINTER(FaceRec)).contents
  slot=C.cast(rec.glyph,C.POINTER(Slot)).contents
  points=slot.outline.points; n=slot.outline.n_points
  # Read outline geometry, not CPU state. A lit pixel has nonzero y span.
  lit=[max(points[i+j].y for j in range(4))>min(points[i+j].y for j in range(4)) for i in range(0,n,4)]
  check(render(rec.glyph,0));bm=slot.bitmap
  # Copy bitmap before releasing FreeType structures.
  rawpixels=b''.join(C.string_at(C.addressof(bm.buffer.contents)+i*bm.pitch,bm.width) for i in range(bm.rows))
  im=Image.frombytes('L',(bm.width,bm.rows),rawpixels)
  # White pixels on black, as a terminal display.
  return im,lit,ms,'.'.join(str(x.value) for x in vs)
 finally:
  if face:done(face)
  donelib(lib)
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('command',nargs='?',default='sum 7')
 parser.add_argument('--font',default='RISC-Font-PoC.ttf')
 parser.add_argument('--out',default='render-output.png')
 parser.add_argument('--no-hint',action='store_true')
 args=parser.parse_args()
 im,lit,ms,ver=run(args.command,font=args.font,hint=not args.no_hint)
 print(f'FreeType {ver} | {ms:.2f}ms | {sum(lit)}/{len(lit)} lit pixels')
 for r in range(7):
  print(' '.join(''.join('#' if lit[c*35+r*5+x] else '.' for x in range(5)) for c in range(8)))
 im.save(args.out)
