# makefun-news-image-20261128

[![make.fun · news-image-20261128](https://make.fun/badge/news-image-20261128.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![rank](https://make.fun/badge/news-image-20261128/skipperchen0224/makefun-news-image-20261128/rank.svg)](https://make.fun/bounty/news-image-20261128/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![reward](https://make.fun/badge/news-image-20261128/skipperchen0224/makefun-news-image-20261128/reward.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)

MakeFun news-image-20261128 entry: sum up 28 November 2026 world news in one
image — a 1024×1024 newspaper front page.

## What it is

- Headline: Netanyahu offers rival Eisenkot the first turn as premier in a
  rotation government — no bloc reaches 61 of 120 Knesset seats.
- Seat chart: the 120-seat Knesset as a semicircle (Netanyahu bloc 53,
  Eisenkot bloc 48, Arab parties 19), with seat 61 ringed in red.
- World map: Natural Earth 110m land data (public domain), with 10 red
  numbered markers for the places in the news.
- Three sub-stories: Myanmar wedding airstrike (21 killed), Afghanistan
  school blast (10 pupils killed), Taiwan local elections (DPP 9 of 22).
- Footer: 6 "ALSO TODAY" briefs (Albania, Falklands, Ukraine, Los Angeles,
  Peru, Spain) plus sources.

## Run

Requires Node 22 (standard library only, no network):

```sh
node main.ts
```

This copies `images/entry.png` to `/output/entry.png`, byte for byte.
Run it twice and the SHA-256 of `/output/entry.png` is identical.

## Regenerate the image

Requires Python 3 with Pillow, and system fonts only (DejaVu):

```sh
python3 scripts/generate.py
```

This re-renders `images/entry.png` from `scripts/generate.py` using the
Natural Earth land data in `data/ne_110m_land.geojson` (public domain,
110m resolution). The script is deterministic — no timestamps, no
randomness, no network — and asserts that no text overflows its box
(overflow fails the run instead of silently clipping).
