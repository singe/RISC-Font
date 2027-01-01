"""Direct system FreeType renderer. No RISC-V execution occurs in this host."""
import ctypes as C
import ctypes.util
from pathlib import Path
DEFAULT_FONT=Path(__file__).resolve().with_name('RISC-Font-v10.ttf')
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
class Session:
 """A real FreeType face; sessions persist only through explicit checkpoint transport."""
 def __init__(self,font=DEFAULT_FONT,px=40):
  self.lib=P();self.face=P();check(init(C.byref(self.lib)))
  try:
   check(newface(self.lib,str(Path(font)).encode(),0,C.byref(self.face)))
   check(size(self.face,0,px))
   vs=[C.c_int() for _ in range(3)];version(self.lib,*map(C.byref,vs))
   self.version='.'.join(str(x.value) for x in vs)
  except Exception:
   self.close();raise
 def close(self):
  if self.face:done(self.face);self.face=P()
  if self.lib:donelib(self.lib);self.lib=P()
 def __enter__(self):return self
 def __exit__(self,*args):self.close()
 def draw(self,command,hint=True,payload=b""):
  return self._draw(command,hint,payload,None,False)[:4]
 def exchange(self,command,payload=b"",checkpoint=None):
  """Render one command boundary and extract the opaque committed bytes."""
  return self._draw(command,True,payload,checkpoint,True)
 def _draw(self,command,hint,payload,checkpoint,session_mode):
  self.pending=False
  raw=command.encode('ascii')
  if len(raw)>128 or b"\0" in raw:raise ValueError('transcript must be at most 128 ASCII bytes and contain no NUL')
  raw=raw.ljust(128,b'\0')
  if len(payload)>1040:raise ValueError('payload exceeds 1040 bytes')
  values=[raw[i]*128+raw[i+1] for i in range(0,128,2)]
  padded=payload.ljust(1043,b'\0')
  for i in range(0,1043,7):
   word=int.from_bytes(padded[i:i+7],'little')
   values.extend((word>>(14*j))&16383 for j in range(4))
  values.append(len(payload))
  if checkpoint is not None and len(checkpoint) not in (2304,5504,6336):raise ValueError('checkpoint must contain 6336 bytes, or 2304/5504 legacy bytes')
  opaque=bytes(checkpoint or b'').ljust(6342,b'\0')
  for i in range(0,6342,7):
   w=int.from_bytes(opaque[i:i+7],'little')
   values.extend((w>>(14*j))&16383 for j in range(4))
  values.extend((len(checkpoint or b''),int(session_mode)))
  coords=(C.c_long*len(values))(*(v*65536 for v in values))
  check(var(self.face,len(values),coords))
  t=time.perf_counter();check(load(self.face,0xe000,128 | (0 if hint else 2)));ms=(time.perf_counter()-t)*1000
  rec=C.cast(self.face,C.POINTER(FaceRec)).contents
  slot=C.cast(rec.glyph,C.POINTER(Slot)).contents
  points=slot.outline.points;n=slot.outline.n_points
  # Read outline geometry, not CPU state. A lit pixel has nonzero y span.
  if n!=24258:raise RuntimeError(f'Expected a 24258-point screen and state glyph; got {n}')
  lit=[max(points[i+j].y for j in range(4))>min(points[i+j].y for j in range(4)) for i in range(0,17920,4)]
  state=None;self.pending=False
  if session_mode and points[17920].y==173 and points[17921].y in (82,83):
   self.pending=points[17921].y==83
   state=bytes(points[i].y for i in range(17922,24258))
  check(render(rec.glyph,0));bm=slot.bitmap
  rawpixels=b''.join(C.string_at(C.addressof(bm.buffer.contents)+i*bm.pitch,bm.width) for i in range(bm.rows))
  im=Image.frombytes('L',(bm.width,bm.rows),rawpixels)
  return im,lit,ms,self.version,state

def run(command,font=DEFAULT_FONT,hint=True,px=40,payload=b''):
 with Session(font,px) as session:return session.draw(command,hint,payload)
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('command',nargs='?',default='programs;run fib 8')
 parser.add_argument('--font',default=DEFAULT_FONT)
 parser.add_argument('--out',default='render-output.png')
 parser.add_argument('--payload',type=Path,help='raw RFX image, passed as bytes without host decoding')
 parser.add_argument('--state-in',type=Path)
 parser.add_argument('--state-out',type=Path)
 parser.add_argument('--no-hint',action='store_true')
 args=parser.parse_args()
 payload=args.payload.read_bytes() if args.payload else b""
 if args.state_in or args.state_out:
  if args.no_hint:parser.error('checkpoint exchange requires hinting')
  with Session(args.font) as sess:
   im,lit,ms,ver,state=sess.exchange(args.command,payload, args.state_in.read_bytes() if args.state_in else None)
  if state is not None and args.state_out:args.state_out.write_bytes(state)
  elif state is None:print('No checkpoint committed; prior state unchanged.')
 else:im,lit,ms,ver=run(args.command,font=args.font,hint=not args.no_hint,payload=payload)
 print(f'FreeType {ver} | {ms:.2f}ms | {sum(lit)}/{len(lit)} lit pixels')
 for y in range(4):
  for r in range(7):
   print(' '.join(''.join('#' if lit[(y*32+c)*35+r*5+x] else '.' for x in range(5)) for c in range(32)))
 im.save(args.out)
