"""Read the dot centers in the Qt editor capture at the native 40 px scale."""
import json
from PIL import Image
im=Image.open('evidence/editor.png').convert('L')
print(json.dumps([[f'{x},{y}' for row in range(5) for col in range(32)
                   for k in range(5) for r in range(7)
                   for x,y in [(1+col*24+k*4,7+row*32+r*4)]
                   if im.getpixel((x+6, y+7+block*172))<128]
                  for block in range(4)]))
