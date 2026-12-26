"""Frozen, content-selected inputs. No fingerprints consulted here."""
import json,random,string
r=random.Random(1600)
pairs=[('abc def','bc'),('acb def','bc'),('abc def','bd'),('abc def','bj'),
       ('banana','an'),('banana','An'),('something completely new','completely'),
       ('something completely new','Completely'),('a','a'),('a','b'),
       ('cat nap','nap'),('hot dog','nap'),('ab   cd','   c'),('ab  cd','   c'),
       ("what's next?","'s"),("whats next?","'s"),('abcXYZ','XYZ'),('abcXYZ','xyz'),
       ('C++ $5 & >',' $5'),('C++ $6 & >',' $5')]
for word in ['rain','snow','star','moon','bird','fish','frog','leaf','wind','lake']:
    pairs.extend([(word+' walk','walk'),(word+' talk','walk')])
for i in range(60):
    n=r.randint(5,24)
    s=''.join(r.choices(string.ascii_letters+string.digits+' -_',k=n)).strip()
    m=r.randint(1,min(8,len(s)))
    at=r.randint(0,len(s)-m)
    pat=s[at:at+m]
    if i%3==0:pat=pat[:-1]+'!'
    pairs.append((s,pat))
assert len(set(pairs))==len(pairs)==100
print(json.dumps(pairs,indent=1))
