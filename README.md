# Buzzword

A daily word hive in two languages. No ads, no premium nagging, works offline once loaded.

- **English (Buzzword):** seven letters.
- **Magyar (Szóbanforgó):** nine letters (from 2026-12-17 each day is randomly 9, 8 or 6 letters), every accented vowel is its own letter (á ≠ a, ő ≠ ö), digraphs like *cs* and *sz* are just two letters. Switch on the Profile page; each language keeps its own progress.

Play: https://nemez71.github.io/buzzword/

- `index.html` is the whole game (puzzles are generated from the date, progress stays in the browser).
- `words.json` is the answer list, `defs/` the built-in dictionary (WordNet).
- `sw.js` + `manifest.webmanifest` make it installable and offline. Bump `V` in `sw.js` when `words.json` or `defs/` change.
- `tools/` rebuilds the word list (ENABLE + wordfreq + WordNet filters).
- `hu/words.json` is the Hungarian answer list: common headwords plus their plurals, dictionary compounds of two common words (ártér), and prefixed verbs people use (kitép, áttér, kiér); `hu/lemma.json` maps each plural to its headword for the dictionary links (Wikiszótár, A magyar nyelv értelmező szótára, English Wiktionary).
  `hu/words.json` is frozen because the daily hives are picked from it. New words go to `hu/extra.json`, which only adds answers to the same hives, and words found to be junk go to `hu/remove.json`, which takes them out of the answers (rarer headwords like *redő*, and participles like *eredő*).
  Rebuild with `tools/mk_hu.py` from [Magyar Ispell](https://github.com/laszlonemeth/magyarispell) (npm `dictionary-hu`, GPL/LGPL/MPL), [wordfreq](https://github.com/rspeer/wordfreq) and the OpenSubtitles 2018 Hungarian list from [FrequencyWords](https://github.com/hermitdave/FrequencyWords) (CC BY-SA 4.0).
