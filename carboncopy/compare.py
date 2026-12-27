"""Read all 34 cells, including the prompt, in six lines of native Qt pixels."""
import json
from PIL import Image
im=Image.open('evidence/editor.png').convert('L')
print(json.dumps([[f'{x},{y}' for col in range(34)
                   for k in range(5) for r in range(7)
                   for x,y in [(1+col*24+k*4,(4 if not col and line in [2,5] else 3)+r*4)]
                   if im.getpixel((x+5,y+5+line*40))<128]
                  for line in range(6)]))
