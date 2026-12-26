"""Exercise the real HarfBuzz shaper if the installed library provides it."""
import ctypes as c
from ctypes.util import find_library
from pathlib import Path
hb=c.CDLL(find_library('harfbuzz'))
P,S,U=c.c_void_p,c.c_char_p,c.c_uint
def fn(key,result,*args):
    f=getattr(hb,'hb_'+key)
    f.argtypes=args
    f.restype=result
    return f
names=fn('shape_list_shapers',c.POINTER(S))()
i=0
while names[i]:
    print(names[i].decode())
    if names[i]==b'wasm':break
    i+=1
else:
    print('SKIP: no native wasm shaper')
    raise SystemExit(77)
blob=fn('blob_create_from_file',P,S)(bytes(Path(__file__).with_name('RISC-Font-v1.5.ttf')))
face=fn('face_create',P,P,U)(blob,0)
font=fn('font_create',P,P)(face)
fn('ot_font_set_funcs',None,P)(font)
for text,expected in [(b'$echo abc def | grep bc;', 'abc def'),(b'$echo acb def | grep bc;',' ')]:
    buf=fn('buffer_create',P)()
    fn('buffer_add_utf8',None,P,S,c.c_int,U,c.c_int)(buf,text,-1,0,-1)
    fn('buffer_guess_segment_properties',None,P)(buf)
    assert fn('shape_full',c.c_int,P,P,P,U,P)(font,buf,None,0,(S*2)(b'wasm',None))
    n=U()
    info=fn('buffer_get_glyph_infos',c.POINTER(U),P,P)(buf,c.byref(n))
    actual=''.join(chr(info[j*5]+31) for j in range(n.value))
    print(text,repr(actual))
    assert actual==expected
    fn('buffer_destroy',None,P)(buf)
