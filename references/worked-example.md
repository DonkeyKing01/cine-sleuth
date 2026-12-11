# Worked example: one still, every step, real commands and outputs

This is a complete run of the flow in `SKILL.md` on one real still, with what each step actually printed.
The frame is from *Roman Holiday* (1953): the Spanish Steps scene, a colourised copy with a channel
watermark. It ends the way many real cases end — the place is certain and the card is useful, and the
camera position is honestly reported as unsolved.

Case directory: `validation/demo/case/`

## 0. What the user hands over

A 1024×768 still. Nothing else: no title, no hint.

## 1. Clean the frame and read it

```bash
uv run scripts/still.py clean still.jpg --out-dir still/
```

```
- Original 1024×768; bars removed: top 0, bottom 0, left 0, right 0 px → frame 1024×768
- Aspect 1.3333 → Academy 1.37 (or a 4:3 video transfer) (1930s–1950s studio era, or a 4:3 TV transfer)
- Colour: muted colour (aged print, bleach-bypass, or a desaturated grade) (mean saturation 0.15)
- Grain: strong grain or texture (film scan; sharpening and compression also raise this) (sigma 6.22)
- Subtitle band: none detected
```

The aspect ratio is the one reading that survives cropping and scaling: 1.33 points at the Academy
ratio, which is what *Roman Holiday* was shot in. The colour reading says the copy is not the original
black-and-white print — it is a colourised version, which matters for matching.

## 2. Identify the film

```bash
uv run vendor/geo-sleuth/scripts/intake.py still/frame.jpg --out-dir intake/
```

```
Total time 74s; per step: exif 0.1s, variants 0.2s, edges 0.4s, ocr 2.3s, rev-yandex 17.1s, rev-baidu 71.8s
- baidu: ok
- yandex: ok
- Items the engine refused or failed: frame/yandex: upload input not found (possibly asked for verification)
- City level 罗马假日: 1 votes (baidu)
```

Yandex refused the upload; Baidu answered, and its labels name the film. The "city level" vote is the
film title, not a city — a label the upstream vote counter cannot tell apart from a place name, so read
the labels themselves rather than the tier.

```bash
uv run scripts/film.py id --title '罗马假日' --title 'Roman Holiday' --year 1953 --out film.json
```

```
best: Roman Holiday (1953) https://en.wikipedia.org/wiki/Roman_Holiday
  wikidata: Q201293 film-type=True directors=Q51495 colour=黑白 ids={'imdb': 'tt0046250', 'douban': '1293839', 'tmdb': '804'}
  filming location (Wikidata P915): 罗马 [41.89306, 12.48278]
  filming sentences: 10 (sections: Production, Filming locations)
    · The film was shot at the Cinecittà studios and on location around Rome during the "Hollywood on the Tiber" era.
    · Once the matter was resolved, filming took place entirely in Rome and in the studios of Cinecittà.
    · Mouth of Truth, Piazza Bocca della Verità, Church of Santa Maria in Cosmedin
    · Caffè Rocca, Piazza della Rotonda and Pantheon
requests: {'requests': 1, 'cache_hits': 2}
```

One request for a run that had already been done once: the replies are cached for a week, and the titles
are looked up directly before any search is issued. The facts confirm the film (black and white, IMDb
tt0046250, Douban 1293839) and give the production's own account: shot in Rome and at Cinecittà.

## 3. Name the candidate place

The frame shows a staircase between baroque buildings with a church and an obelisk at the top. That is
the Spanish Steps, with Trinità dei Monti above them — one of the locations the film's own account
implies. The candidate coordinate is the middle of the steps, 41.9059, 12.4827.

## 4. Solve the camera pose

```bash
uv run scripts/reframe.py align still/frame.jpg --at 41.9059,12.4827 --radius 90 --panos 16 \
    --still-json still/still.json --skip 0.86,0.89,1.0,1.0 --out align.json
```

```
16 Google Street View panoramas within 90 m; preparing …
  1 panorama(s) could not be calibrated reliably and are left out
engine Google Street View  panoramas 15  coarse 4050  refined 1125  373.4s
 #    eff  inl match  head pitch  hfov focal  zoom  roll  position
 1      8    9    41   148   -12    57    33  0.96    -2  41.90601,12.48289
position spread 44.5 m; captures seen: 2014-07, 2026-08
no confident pose. What that usually means, in order of likelihood:
  1. no Google Street View panorama stands where the camera stood (pedestrian areas, interiors, private grounds)
  2. the frame is a set or effects work: run setgate.py before spending more search
  3. the frame is a long lens or a steep angle: try --fov 20,35,50 and --pitch 0,10,20
  4. the place is wrong: go back to the candidate list
```

The search covered 15 panoramas, 30 headings, three fields of view and three pitches — 4,050 coarse
combinations — and the best pose has 9 inliers. The camera in the film stood on the steps, which is a
pedestrian area; the panoramas are on the piazza below and on the upper terrace, and none of them has
the church in view from where the camera was. The `--skip` box keeps the channel watermark out of the
matching.

A first run with a level-only coarse sweep (pitch 0) found 7 inliers; the default now also tries
looking up, which matters whenever the subject is above the horizon.

## 5. Confirm with your own eyes

`align.jpg` shows the still beside the best view and a blend: the best view is a street front below the
steps, nothing like the frame. The pose is rejected, and the reason is recorded rather than smoothed over.

## 6. The gate

```bash
uv run scripts/setgate.py --film film.json --align align.json \
    --cue "画面中能认出西班牙台阶：阶梯、两侧的巴洛克式建筑、台阶顶端的圣三一教堂与方尖碑" --cue-side location --cue-weight 3 \
    --cue "台阶与建筑的石材、路灯样式与今天一致，没有棚拍痕迹" --cue-side location --cue-weight 2 \
    --cue "画面为彩色上色版本，颗粒与锐化较重，可能影响匹配" --cue-side set --cue-weight 1 \
    --access public --out setgate.json
```

```
verdict: location  scores {'set': 3, 'location': 8, 'vfx': 0}
  - the film's own account and the frame point to a real place
  - no street-view panorama covers the camera position, so geometry neither confirms nor denies
  film sentences: 2 set, 4 location, 0 effects
  geometry: uncovered — best pose 9 inliers over 15 panoramas; median of the sweep 6; position spread 44.5 m
  access: public; visitable: True
```

The film used studios as well as locations, and the frame itself reads as a real place; the gate keeps
those apart and reports the geometry as *uncovered* rather than as a contradiction.

## 7. Then and now

```bash
uv run scripts/thennow.py still/frame.jpg --pose align.json --film-year 1953 --out thennow.json
```

```
the pose in align.json is not confident (9 inliers, floor 15): a then/now comparison at a pose nobody
trusts would be a picture of the wrong place. Reconsider the spot, widen the search, or run setgate.py first.
```

The comparison is refused on purpose. A then/now sheet at a wrong pose is worse than none.

## 8. Light and card

```bash
uv run scripts/lightmatch.py --at 41.9059,12.4827 --heading 56 --tz Europe/Rome --out light.json
uv run scripts/card.py --film film.json --still still/still.json --pose align.json --setgate setgate.json \
    --light light.json --notes notes.md --scene "西班牙台阶（安妮与乔走下台阶）" --out card.png
```

The card states the place, the film facts, the confidence tiers and the light for the spot, and prints
"未给出：最佳位姿只有 9 个内点（门槛 15）" instead of a coordinate. Its notes carry what a visitor needs:
the steps are public and free, the camera stood on the steps around the middle looking up at the church,
and the still is a colourised copy whose grain makes an exact re-match hard.

## What this case shows

- The film layer works from the still alone: reverse search, then one cached request to Wikipedia.
- The pose step says "no" when the camera stood somewhere street view does not cover, and says why.
- The gate separates a film's studio work from the frame in front of you, and separates missing coverage
  from a contradicted place.
- The card is still useful without a coordinate: place, access, light, and what to look for on site.

## The same flow when the pose does solve

`validation/demo/case3/` is the same eight steps on a frame from *The Dark Knight* (a man with a bag
crossing a Chicago street). The candidate spot is West Van Buren Street & South Franklin Street, one of
the film's documented street corners.

```bash
uv run scripts/reframe.py align still/frame.jpg --at 41.8771,-87.6352 --radius 80 --panos 12 --pitch 0,10 \
    --still-json still/still.json --out align.json
```

```
engine Google Street View  panoramas 12  coarse 2160  refined 1125  222.4s
 #    eff  inl match  head pitch  hfov focal  zoom  roll  position
 1     28   29    73    82     1    35    57  0.99   -14  41.87684,-87.63532
position spread 30.8 m; captures seen: 2009-05, 2011-10, 2012-08, 2013-09, 2014-06, 2015-08, 2016-01,
2016-08, 2017-08, 2018-10, 2019-08, 2021-06, 2024-08, 2025-08, 2026-10
```

29 inliers, and the sheet shows why: the green "P / SELF PARK" sign, both façades and the elevated rail
structure line up in the blend. The pose is heading 82°, pitch +1°, field of view 35° (57 mm
equivalent), with a −14° tilt in the frame. The gate returns `location` with the geometry rated *weak*
(29 inliers against a sweep median of 8), and the card prints the coordinate, the lens, the tilt, the
engine, the navigation links and the standing instructions.

The place has fifteen captures from 2009 to 2026, so `thennow.py --film-year 2008` has a "then" image
from the year after the film. In the session that produced this example the metadata endpoint throttled
before that step could run; the solve now records the captures, so a rerun needs no second lookup.
