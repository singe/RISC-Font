"""Read dot centres from the Qt test capture."""
from repo_paths import CARBON, TESTS
import json
from PIL import Image
from pathlib import Path
from carbon.run_results import reports
im=Image.open(reports('carbon',CARBON/'evidence')/'editor.png').convert('L')
print(json.dumps([[f'{x},{y}' for col in range(32)
                   for k in range(5) for r in range(7)
                   for x,y in [(1+col*24+k*4,3+r*4)]
                   if im.getpixel((x+5,y+5+line*40))<128]
                  for line in range(14)]))
