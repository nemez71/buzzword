import wordfreq,re
from nltk.corpus import wordnet as wn
Z=lambda w:wordfreq.zipf_frequency(w,'en')
LAT=re.compile(r'(ae|um|us|ia|ii|ix|ex|ora|ata|ina|ula|ica|ei|i)$')
def base(w):
  for p in ('n','v','a'):
    b=wn.morphy(w,p)
    if b and b!=w: return b
  return w
from nltk.corpus import names as _N
NAMES={n.lower() for n in _N.words()}|set('carr carle luce lowe hume ruth gaul'.split())
def why(w):
  b=base(w); zb=max(Z(w),Z(b))
  syn=wn.synsets(b)
  if not syn:
    if b in NAMES or w in NAMES: return 'name'
    return 'nodict' if zb<2.6 else None
  if not any(l.name().islower() for s in syn for l in s.lemmas()): return 'proper'
  lx={s.lexname() for s in syn}
  if lx<={'noun.animal','noun.plant'} and zb<3.0: return 'spec'
  if lx<={'noun.body','noun.animal','noun.plant'} and 'noun.body' in lx and zb<3.2: return 'anat'
  if LAT.search(b) and not b.endswith('ous') and zb<2.8 and all(s.pos()=='n' for s in syn): return 'latin'
  return None
