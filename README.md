# Today's News in One Image — 6 December 2026

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1.svg)](https://make.fun/c/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/FOX0740/makefun-news-page-1206/rank.svg)](https://make.fun/c/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/FOX0740/makefun-news-page-1206/reward.svg)](https://make.fun/c/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)

A program that draws a single newspaper-style front page (1024×1024 PNG)
summing up the world news of Sunday 6 December 2026: one lead story plus
five smaller stories, each naming its source and the date 6 December 2026.

Run it with:

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

It writes `out/entry.png` (at most 1 MiB, 1024×1024, deterministic:
two runs write byte-identical output). Pure Python standard library;
the news text and the glyph atlas it draws from are inside the repository,
so it runs with no network.
