"""Build hu/words.json: common Hungarian headwords plus their plurals.
- Headwords: Magyar Ispell (npm package dictionary-hu, GPL/LGPL/MPL), lowercase entries only,
  minus the inflected forms it lists on their own (ettem, megyek, rájuk).
- How common: wordfreq ('hu', zipf >= 3, about the floor of its list) or at least 80 hits in the
  OpenSubtitles 2018 list from github.com/hermitdave/FrequencyWords (content CC BY-SA 4.0).
- Plurals: every plausible ending (-k, -ák/-ék, -ok/-ak/-ek/-ök, stored irregulars like lovak,
  kövek, madarak), and the one people actually use wins, if it shows up at least 15 times.
Usage: python3 mk_hu.py <dictionary-hu package dir> <hu_full.txt> <out dir>/words.json
(also writes lemma.json next to it)"""
import re, sys, json
from wordfreq import zipf_frequency

ALPHA = 'aábcdeéfghiíjklmnoóöőprstuúüűvyz'   # 32 letters, one bit each; q w x left out
OK = re.compile('[' + ALPHA + ']+$')
VOW = set('aáeéiíoóöőuúüű')
BLOCK = set('''basz baszik baszás baszó fasz faszok faszt geci gecik kurva kurvák pina pinák picsa picsák
segg seggek seggel szar szarok szaros szarság szarságok buzi buzik buzis cigány cigányok nigger niggerek
köcsög köcsögök ribanc ribancok kúrás dugás dugni hugy hugyozik fing fingik fingás pöcs pöcsök csöcs
csöcsök anyád seggfej seggfejek faszfej faszfejek faszság geciség kefél kefélés ribi ribik kurvás
faszi faszik baszd baszódj buzeráns szajha szajhák hiszek'''.split())

pkg, freqfile, out = sys.argv[1:4]
SUB = {}
for line in open(freqfile, encoding='utf-8'):
    w, c = line.rsplit(' ', 1)
    c = int(c)
    if c < 3: break
    SUB[w] = c
zf = lambda w: zipf_frequency(w, 'hu')
common_word = lambda w: zf(w) >= 3.0 or SUB.get(w, 0) >= 80
used = lambda w: SUB.get(w, 0) + (100 if zf(w) > 0 else 0)

entries = {}
for line in open(pkg + '/index.dic', encoding='utf-8').read().split('\n')[1:]:
    w, _, flags = line.partition('/')
    w = w.split('\t')[0].strip()
    if w and OK.match(w):
        entries.setdefault(w, []).append(flags)

def inflected(flags):
    return flags in (')', 'X)') or flags.startswith(')') or ('X)' in flags and '_' not in flags)
stored = [(w, f.split('x)', 1)[1].split('\t')[0]) for w, fl in entries.items() for f in fl
          if f.startswith('Ió') and 'x)' in f]
storedset = {w for w, _ in stored}
pure_form = lambda f: f in (')', 'X)') or f.startswith(')')
heads = {w for w, fl in entries.items()
         if w not in storedset and not any(pure_form(f) for f in fl) and not all(inflected(f) for f in fl)}
common = {w for w in heads if common_word(w)}
# plural bases may be short words that also double as an inflected form (ló: 'shoots' too)
bases = {w for w, fl in entries.items() if w not in storedset and not all(inflected(f) for f in fl)
         and common_word(w)}

# verbs: their infinitive shows up in the subtitles (mondani, nézni, aludni); they get no plural,
# and their past forms (gondolt, tartott) aren't headwords
verbs = set()
for s in common:
    base = s[:-2] if s.endswith('ik') else s
    if base[-1] in VOW and len(base) > 2: continue     # monda + ni is not a verb; lő, nő, sző are
    if len(base) > 1 and max(SUB.get(base + e, 0) for e in ('ni', 'ani', 'eni')) >= 3: verbs.add(s)
def past_form(w):
    k = 3 if w[-3:] in ('ott', 'ett', 'ött') else 2 if w.endswith('tt') else 1 if w.endswith('t') else 0
    b = w[:-k] if k else None
    return bool(b) and (b in verbs or b + 'ik' in verbs or (k == 3 and (w[:-2] in verbs or w[:-2] + 'ik' in verbs)))
VERB_ENDS = ('ok ek ök sz unk ünk tok tek tök nak nek t tt ott ett ött ta te tam tem tak tek ja je jük juk ják '
             'jék ni ani eni va ve nék nánk nénk').split()
def verb_form(w):
    for e in VERB_ENDS:
        b = w[:-len(e)]
        if w.endswith(e) and len(b) > 1 and (b in verbs or b + 'ik' in verbs): return True
    return False
common = {w for w in common if not past_form(w)}

words = {w for w in common if len(w) >= 4}

# candidate plurals for each non-verb headword, the most used one wins
cands = {}
for p, tail in stored:
    for i in range(1, len(p)):
        lem = p[:i] + tail
        if lem in bases and lem != p: cands.setdefault(lem, set()).add(p)
    if tail == '' and p[:-2] in bases: cands.setdefault(p[:-2], set()).add(p)
for s in (common | {b for b in bases if len(b) <= 3}) - verbs:
    c = cands.setdefault(s, set())
    last = s[-1]
    if last == 'a': c.add(s[:-1] + 'ák')
    elif last == 'e': c.add(s[:-1] + 'ék')
    elif last in VOW: c.update({s + 'k', s + 'ak', s + 'ek'})
    else: c.update(s + e for e in ('ok', 'ak', 'ek', 'ök'))
plurals, lemma = set(), {}
for s, cs in cands.items():
    if s in verbs: cs = cs & storedset          # fal -> falak is a noun too
    if not cs: continue
    best = max(cs, key=used)
    if used(best) >= 15 and len(best) >= 4: plurals.add(best); lemma[best] = s
words |= plurals
words = {w for w in words if w in plurals or w in verbs or not verb_form(w)}

words = sorted((w for w in words if w not in BLOCK), key=lambda w: [ALPHA.index(c) for c in w])
json.dump(words, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
keep = set(words)   # plural -> headword, so the dictionary links can open the right entry
json.dump({p: l for p, l in sorted(lemma.items()) if p in keep and p not in common},
          open(out.replace('words.json', 'lemma.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('headwords', len(common), 'verbs', len(verbs), 'plurals', len(plurals), 'total', len(words))
