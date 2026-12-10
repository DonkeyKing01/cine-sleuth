# Film facts: what the production says, and how far to trust it

`film.py id` returns three kinds of material, and they are not equally strong.

## The three kinds

1. **Structured facts** (Wikidata): director, year, colour, aspect ratio, IMDb / Douban / TMDB ids,
   filming locations (P915) and story locations (P840). Useful for confirming that you have the right
   film and for a first list of places. P915 is thin: most films have no entry, and an entry is often
   just a city or a country.
2. **Sentences** (Wikipedia, verbatim, with URL and section): the article's own account of where and how
   the film was made. This is where "shot on location in X", "the set was built at the studio",
   "filmed on the backlot" come from. Read the section name: a sentence under *Filming* is about
   production; a sentence under *Plot* is about the story.
3. **Your own search**: interviews with the location manager, the cinematographer or the director,
   local press, studio production notes, and location databases. Search in the film's language: a
   Chinese film is documented in Chinese, an Italian one in Italian.

## Questions the facts should answer

- Was this film shot on location, on a stage, or both? Most films are both; the question is which
  scenes are which.
- Which city or region does the production name for this scene?
- Is the place a landmark, a street, a building that still exists, or something that was demolished?
- Was the scene shot at a different place from the one the story is set in? (A "New York" street shot in
  Toronto; a "Paris" flat shot on a stage.)
- Was the scene shot at a different time from the story's period, with the set dressed to look older?

## Reading the sentences

- A sentence that names a **place** is a candidate, not a conclusion. "Filmed in Bangkok" leaves the
  whole city open.
- A sentence that names a **method** is stronger: "rear projection", "matte painting", "the house was
  built on the backlot" describe how the image was made and can rule a place out.
- "Based on", "inspired by", "set in" describe the story, not the shoot.
- Two sources that copy each other are one source. Prefer the production's own words.

## When the film's title is uncertain

- Reverse image search on a film still usually returns the film's title, often with the scene. Read the
  labels, then confirm with the article's lead and the year.
- A still with burned-in subtitles can be searched with the subtitle text: a distinctive line often
  identifies the film and the scene.
- A screenshot from a streaming player may be cropped or scaled; the aspect ratio in `still.json` is
  then a weak clue.
