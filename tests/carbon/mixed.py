"""Shared 8 KiB stream for uploaded and guest-compiled programs."""
# Keep the editable document short. The first match straddles byte 64.
lines=['AbCd'*15+'XYHeLLo'+'T'*12,'other'+'Y'*42,
       'HeLLo'+'Z'*26,'Q'*30+'WoRLd'+'R'*60]
data=(('\n'.join(lines)+'\n')*32).encode()
setup=['rm pkg.b64','mkdir data','mkdir tmp']
setup+=['echo '+s+(' >> s' if i else ' > s') for i,s in enumerate(lines)]
setup+=['cp s t','append t s']*2+['cp s /data/big']+['append s /data/big']*7
