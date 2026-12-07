# Buzzword

A daily seven-letter word hive. No ads, no premium nagging, works offline once loaded.

Play: https://nemez71.github.io/buzzword/

- `index.html` is the whole game (puzzles are generated from the date, progress stays in the browser).
- `words.json` is the answer list, `defs/` the built-in dictionary (WordNet).
- `sw.js` + `manifest.webmanifest` make it installable and offline. Bump `V` in `sw.js` when `words.json` or `defs/` change.
- `tools/` rebuilds the word list (ENABLE + wordfreq + WordNet filters).
