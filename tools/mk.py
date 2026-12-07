import wordfreq,json
from nltk.corpus import wordnet as wn
BLOCK=set("""fuck fucked fucker fucking cunt cunts twat twats shit shitty shitting bitch bitchy bitching cock cocks dick dicks pussy piss pissed pissing tittie titties titty tits wank wanker nigger nigga faggot fagot fagging dyke kike spic chink gook coon wetback tranny retard retarded slut sluttish whore whoring bastard arse arsehole anal anus rape raped raping rapist dildo boner jism jizz cum cumming horny porn porno penis vagina clit clitoral""".split())
ws=[w.strip() for w in open('/tmp/dl/enable.txt') if w.strip().isalpha()]
ws=[w for w in ws if len(w)>=4 and len(set(w))<=7 and w not in BLOCK]
import sys;sys.path.insert(0,'/tmp/build')
from filt import why,base,Z
KEEP=set('armpit armpits eyelash eyelashes earlobe earlobes buttocks chimp chimps termite termites antler antlers heifer heifers parakeet parakeets sundae sundaes tedium modicum gnocchi daiquiri daiquiris sepia ennui cicada cicadas corgi corgis mucus placenta proboscis cadaver cadavers'.split())
ans=[w for w in ws if wordfreq.zipf_frequency(w,'en')>=1.8 and max(Z(w),Z(base(w)))>=2.3 and (w in KEEP or not why(w))]
EXTRA='texting texted texts texter blog blogs blogger blogging selfie selfies emoji emojis emailing emailed emails online website websites podcast podcasts hashtag hashtags unfriend googled googling texter livestream vlog vlogs vlogger meme memes'.split()
ans=sorted(set(ans)|{w for w in EXTRA if len(w)>=4 and len(set(w))<=7})
POS={'n':'noun','v':'verb','a':'adj.','s':'adj.','r':'adv.'}
defs={}
for w in ans:
  out=[];seen=set()
  for s in wn.synsets(w):
    names=[l.name() for l in s.lemmas()]
    if not any(n.islower() for n in names): continue  # skip proper nouns
    if s.instance_hypernyms(): continue
    d=s.definition()
    if d in seen: continue
    seen.add(d)
    base=wn.morphy(w,s.pos()) or w
    out.append([POS[s.pos()], d, base if base!=w else ''])
    if len(out)>=3: break
  if out: defs[w]=out
json.dump(ans,open('app/words.json','w'),separators=(',',':'))
json.dump(defs,open('app/defs.json','w'),separators=(',',':'))
print(len(ans),len(defs))
