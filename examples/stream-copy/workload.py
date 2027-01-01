"""Independent expected bytes and ordinary commands for a full disk transfer."""
from pathlib import Path
import hashlib,sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
from font.layout import ORDINARY, slots
install=(root/'examples/file-api/relay.txt').read_text()
binary=(root/'examples/file-api/relay.rfx').read_bytes()
assert hashlib.sha256(binary).hexdigest()=='baae476882c5aea298145e3330c35c4aec8b69c7bb566c79680744a240bd1e21'
lines=[str(i)+('aB9zX7cQ4m'*8)[:46 if i%2 else 78] for i in range(4)]
data=(('\n'.join(lines)+'\n')*32).encode()[:-4]+b'END\n'
assert len(data)==8192
setup=['rm pkg.b64','mkdir data','mkdir tmp']
setup+=['echo '+s+(' >> s' if i else ' > s') for i,s in enumerate(lines)]
setup+=['cp s t','append t s']*2+['cp s /data/big']+['append s /data/big']*7
setup+=['truncate /data/big 8188','echo END > e','append e /data/big','stat /data/big']
relay='./relay big'
compare='cmp /data/big /tmp/big'
run=[relay,'status','stat /tmp/big',compare,'fsck']
head=['$ fsck','OK','$ '+compare,'SAME','$ stat /tmp/big','big 8192 43','$ status','0','$ '+relay,'/tmp/big bytes 8192']
body=install+';'.join(setup+run)+';'
assert slots(body)+17<=ORDINARY
