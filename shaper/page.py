from pathlib import Path
from base64 import b64encode
base=Path(__file__).parent
data=b64encode((base/'RISC-Font-v1.5.ttf').read_bytes()).decode()
(base/'RISC-Font-v1.5.html').write_text((base/'template.html').read_text().replace('FONT_DATA',data).replace('HOST_CODE',(base/'host.js').read_text()))
