"""Build hu/words.json: common Hungarian headwords plus their plurals.
- Headwords: Magyar Ispell (npm package dictionary-hu, GPL/LGPL/MPL), lowercase entries only,
  minus the inflected forms it lists on their own (ettem, megyek, rájuk).
- How common: wordfreq ('hu', zipf >= 3, about the floor of its list) or at least 80 hits in the
  OpenSubtitles 2018 list from github.com/hermitdave/FrequencyWords (content CC BY-SA 4.0).
- Plurals: every plausible ending (-k, -ák/-ék, -ok/-ak/-ek/-ök, stored irregulars like lovak,
  kövek, madarak), and the one people actually use wins, if it shows up at least 15 times.
Usage: python3 mk_hu.py <dictionary-hu package dir> <hu_full.txt> <out dir>/words.json [frozen hu/words.json]
(also writes lemma.json next to it; with the frozen list it writes extra.json instead of words.json)"""
import re, sys, json
from wordfreq import zipf_frequency

ALPHA = 'aábcdeéfghiíjklmnoóöőprstuúüűvyz'   # 32 letters, one bit each; q w x left out
OK = re.compile('[' + ALPHA + ']+$')
VOW = set('aáeéiíoóöőuúüű')
BLOCK = set('''basz baszik baszás baszó fasz faszok faszt geci gecik kurva kurvák pina pinák picsa picsák
segg seggek seggel szar szarok szaros szarság szarságok buzi buzik buzis cigány cigányok nigger niggerek
köcsög köcsögök ribanc ribancok kúrás dugás dugni hugy hugyozik fing fingik fingás pöcs pöcsök csöcs
csöcsök anyád seggfej seggfejek faszfej faszfejek faszság geciség kefél kefélés ribi ribik kurvás
faszi faszik baszd baszódj buzeráns szajha szajhák hiszek labdarugó elné baszogat baszogató elbaszó kúró megbasz
coki kiki kimi kini kino komi mámi beel bela besz bizi dirr disz kord
mora rossa self estet partikon léptetem anyasámán atyagatya blablablabla dokidoki'''.split())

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
# a dictionary noun (case flags Yc) or a frequent indeclinable word isn't a verb form even if it
# looks like one: most (not mos+t), torta (not tor+ta)
def safe_head(w):
    fl = entries.get(w, [])
    return any('Yc' in f.split('\t')[0] for f in fl) or (fl and all(f == '' for f in fl) and zf(w) >= 3.0)
common = {w for w in common if safe_head(w) or not past_form(w)}

# compounds the dictionary lists whose two halves are both common words (ártér, vízpart),
# even when the compound itself is rare in the corpora
def compound(w):
    return any(w[:i] in bases and w[i:] in bases for i in range(2, len(w) - 1))
compounds = {w for w in heads - common if (SUB.get(w, 0) >= 3 or zf(w) > 0) and compound(w)
             and not past_form(w) and not verb_form(w)}
common |= compounds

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

# verbs with a prefix (kitép, áttér, kiér, megold, elalszik): the dictionary leaves most out,
# so build them from common verbs and keep the ones whose infinitive or own form people use
PREFIXES = ('ki be le fel föl el meg át rá rá oda ide össze szét vissza alá fölé túl végig körül ellen szembe közre tovább körbe '
            'keresztül agyon bele utána közbe abba újra haza félre hozzá neki elő hátra előre').split()
# short words that look like verb stems but aren't (ki+ni, mi+ni, el+ni...): never prefix them
FUNC = set(PREFIXES) | set('mi ti ni ki sz la ma ez az és is se sem ne de ha még már csak vagy van nem igen jó '
                           'ott itt majd most úgy így no na ja jaj hé hú ó ő ön te én kis kevés sok'.split())
SHORT_VERBS = set('ad ér ül öl űz ír ás ró lő nő fő óv él ég dől fon fúj fut hat hív húz kap ken köt lát lép lök mar '
                  'mos nyit nyom old rak rúg sír tép tér tol tud ug un üt vág vet vív visz vesz tesz eszik '
                  'iszik alszik hisz'.split())
real_verb = lambda v: v not in FUNC and (len(v) > 2 or v in SHORT_VERBS)
all_verbs = {v for v in verbs if real_verb(v)}
for w in heads:
    base = w[:-2] if w.endswith('ik') else w
    if len(base) > 1 and not (base[-1] in VOW and len(base) > 2) and \
       max(SUB.get(base + e, 0) for e in ('ni', 'ani', 'eni')) >= 20 and real_verb(w): all_verbs.add(w)
prefixed = set()
for v in all_verbs:
    base = v[:-2] if v.endswith('ik') else v
    for pf in set(PREFIXES):
        f = pf + v
        if f in words: continue
        if max(SUB.get(pf + base + e, 0) for e in ('ni', 'ani', 'eni')) >= 3 or SUB.get(f, 0) >= 10:
            prefixed.add(f)
VULGAR = ('basz', 'baszik', 'cseszik', 'kúr', 'fingik', 'fing', 'hugyozik', 'szarik', 'szar', 'dug', 'kefél', 'pisál', 'hugyoz')
prefixed = {f for f in prefixed if not any(f.endswith(v) and f[:-len(v)] in PREFIXES for v in VULGAR)}
words |= prefixed

# rarer dictionary headwords (redő, dőre, delej, kérődző): fine if people use them at all
RARE_MIN = 5
rare = {w for w in heads - common if len(w) >= 4 and SUB.get(w, 0) >= RARE_MIN
        and not past_form(w) and not verb_form(w)}
words |= rare

# present participles used as words (eredő, kérdő, őrlődő, vezető): verb + ó/ő
def harm(w):
    for c in reversed(w):
        if c in 'aáoóuú': return 'ó'
        if c in 'eéiíöőüű': return 'ő'
    return 'ő'
part_verbs = set(all_verbs) | prefixed
for w in heads:
    base = w[:-2] if w.endswith('ik') else w
    if len(base) > 1 and max(SUB.get(base + e, 0) for e in ('ni', 'ani', 'eni')) >= 3 and real_verb(w): part_verbs.add(w)
participles = set()
for v in part_verbs:
    base = v[:-2] if v.endswith('ik') else v
    if base[-1] in VOW: continue
    f = base + harm(base)
    if len(f) >= 4 and (SUB.get(f, 0) >= 3 or zf(f) > 0 or f in heads): participles.add(f)
words |= participles

# -ság/-ség nouns (magasság, makacsság, nyakasság, barátság): headword + ság/ség by vowel harmony.
# From a common adjective (dictionary flag Î or ą) they're always fine; otherwise people must use them.
def back(w):
    for c in reversed(w):          # last vowel decides; i/í are see-through (papír -> papírság)
        if c in 'aáoóuú': return True
        if c in 'eéöőüű': return False
    return False
adjective = lambda w: any('Î' in f.split('\t')[0] or 'ą' in f.split('\t')[0] for f in entries.get(w, []))
sag = set()
for b in (common | rare) - verbs:
    if len(b) < 3 or b in FUNC: continue
    f = b + ('ság' if back(b) else 'ség')
    if f in words: continue
    if SUB.get(f, 0) >= 3 or zf(f) > 0 or (b in common and adjective(b) and not b.endswith(('i', 'ó', 'ő'))):
        sag.add(f)
words |= sag

# verbs the dictionary lists whose 3rd-person form is rare but the infinitive isn't (tagol, olajoz)
verb_heads = set()
for w in heads - words:
    base = w[:-2] if w.endswith('ik') else w
    if len(w) >= 4 and real_verb(w) and not base[-1] in VOW and \
       max(SUB.get(base + e, 0) for e in ('ni', 'ani', 'eni')) >= 3 and any('X' in f or 'O' in f or 'E' in f for f in entries[w]):
        verb_heads.add(w)
words |= verb_heads
part_verbs |= verb_heads

# -ás/-és nouns from verbs (szolgáltatás, gázolás, tanulás) when people use them
def harm_as(b):
    for c in reversed(b):
        if c in 'aáoóuú': return 'ás'
        if c in 'eéöőüű': return 'és'
    return 'és'
as_nouns = set()
for v in part_verbs:
    base = v[:-2] if v.endswith('ik') else v
    if base[-1] in VOW: continue
    f = base + harm_as(base)
    if f not in words and len(f) >= 5 and (SUB.get(f, 0) >= 3 or zf(f) > 0): as_nouns.add(f)
words |= as_nouns

# compounds the dictionary doesn't list (halolaj): two dictionary nouns of 3+ letters, and the
# compound itself shows up in the subtitles
noun = lambda w: any('Yc' in f.split('\t')[0] for f in entries.get(w, []))
nouns = {w for w in common if noun(w) and len(w) >= 3 and w not in FUNC}
# the second noun must be 4+ letters and not look like a case ending (gyerek+ének, zenek+arát)
SUFFIX_LIKE = set('ének ának karát adat alak ital ára ere eme ében ában'.split())
CASE_END = ('ének', 'ának', 'ével', 'ával', 'ából', 'éből', 'ának', 'ékor', 'ákor', 'ért', 'nak', 'nek',
            'ban', 'ben', 'ból', 'ből', 'val', 'vel', 'dal', 'del', 'kor', 'hoz', 'hez', 'höz', 'tól', 'től')
# a second part that is also an inflected form of another word (fánk = fa+nk, szelet = szel+et)
INFL_END = ('t', 'et', 'at', 'ot', 'öt', 'm', 'em', 'om', 'öm', 'nk', 'unk', 'ünk', 'tok', 'tek', 'ol', 'el', 'öl', 'd', 'ed', 'od')
def infl_like(p):
    if p in AMBIG: return True
    for e in INFL_END:
        x = p[:-len(e)]
        if len(x) >= 2 and len(p) > len(e):
            for y in (x, x[:-1] + {'á': 'a', 'é': 'e'}.get(x[-1], x[-1])):
                if y in common or y in verbs: return True
    return False
AMBIG = set('követ termet szer szol átok szem eset alom tem kon atom kert'.split())
free_comp = set()
for w, c in SUB.items():
    if c < 10 or len(w) < 7 or w in words or not OK.match(w) or w.endswith(CASE_END): continue
    if re.search(r'(.{2,})\1', w): continue  # reduplications: dokidoki, blablabla
    for i in range(3, len(w) - 3):
        if w[:i] in nouns and w[i:] in nouns and w[i:] not in SUFFIX_LIKE and not infl_like(w[i:]):
            free_comp.add(w); break
words |= free_comp
words = {w for w in words if not any(v in w and w.split(v)[0] in PREFIXES + [''] and w.endswith(v) for v in VULGAR)}
words = {w for w in words if w in plurals or w in verbs or w in prefixed or safe_head(w) or not verb_form(w)}

# second check, strictest on 4-letter words (Zoltan found coki, kiki, kimi, bela, besz...):
# - a word the dictionary lists with no inflection flags (dirr, coki) needs wordfreq to know it too
# - a 4-letter word must be a real dictionary entry, a plural, a participle or a prefix + real verb
#   (kiad, leül), and must be in wordfreq or have 10+ subtitle hits; short names and fragments fall out here
KEEP = set('redő dőre megvan odavan hátravan bravó odább ideát efelé tova künn zokon orvul untig cirka nosza izző áldó'.split())  # redő, dőre: asked for by Zoltan
bare = {w for w, fl in entries.items() if all(f == '' for f in fl)}
def checked(w):
    if w in KEEP: return True
    if w in bare and len(w) <= 5 and zf(w) < 3.0: return False
    if len(w) == 4:
        if not (w in heads or w in plurals or w in prefixed or w in participles): return False
        if w in prefixed and SUB.get(w, 0) + max(SUB.get(w[:-2] + 'ni' if w.endswith('ik') else w + e, 0) for e in ('ni', 'ani', 'eni')) >= 20:
            return True                  # kiír, átír, leül: the infinitive is common
        if w in heads and w not in bare: return zf(w) > 0 or SUB.get(w, 0) >= 3   # akol, rojt, savó: real nouns
        if zf(w) <= 0 and SUB.get(w, 0) < 10: return False
    return True
before = set(words)
words = {w for w in words if checked(w)} | KEEP
print('second check removed', len(before - words), 'of which 4-letter', sum(len(w) == 4 for w in before - words))
words = sorted((w for w in words if w not in BLOCK), key=lambda w: [ALPHA.index(c) for c in w])
# hu/words.json is frozen: daily hives are picked from it, so changing it would reshuffle every
# puzzle. Anything new goes to hu/extra.json, which only adds answers to the same hives.
core_path = sys.argv[4] if len(sys.argv) > 4 else None
if core_path:
    core = set(json.load(open(core_path, encoding='utf-8')))
    lost = core - set(words)
    # the frozen list can't shrink without reshuffling hives, so dropped words go to remove.json:
    # they stay hive material but are no longer answers
    json.dump(sorted(lost, key=lambda w: [ALPHA.index(c) for c in w]), open(out.replace('words.json', 'remove.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    print('removed from the frozen list (remove.json):', len(lost))
    extra = [w for w in words if w not in core]
    json.dump(extra, open(out.replace('words.json', 'extra.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('extra', len(extra))
else:
    json.dump(words, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
keep = set(words)   # plural -> headword, so the dictionary links can open the right entry
json.dump({p: l for p, l in sorted(lemma.items()) if p in keep and p not in common},
          open(out.replace('words.json', 'lemma.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('verb heads', len(verb_heads), '-ás/-és', len(as_nouns), 'free compounds', len(free_comp), 'ság/ség', len(sag), 'rare', len(rare), 'participles', len(participles), 'compounds', len(compounds), 'prefixed verbs', len(prefixed), 'headwords', len(common), 'verbs', len(verbs), 'plurals', len(plurals), 'total', len(words))
