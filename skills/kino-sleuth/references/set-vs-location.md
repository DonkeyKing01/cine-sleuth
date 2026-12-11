# Real place, studio set, or effects

A film frame can look like a place and be nothing of the kind. The gate exists because a check-in card
that sends someone to a backlot wall is worse than no card.

## Cues in the frame (yours to read, then pass with --cue)

**Points to a set or a stage**
- No street furniture at all: no kerbs, no drain covers, no road markings, no utility poles, no parked cars.
- Lighting from above on every side, or light that does not agree with the shadows.
- A sky that does not move with the buildings: painted backdrop, matte painting, a cyclorama.
- Windows with nothing behind them, or a room with no fourth wall.
- Rear projection: a landscape behind the actors that is blurred, too large, or has a different grain.
- A floor that is continuous where a street would have a kerb.
- The same building appearing twice in a wide shot.
- Period dressing that is too clean: no modern signs, no wires, no satellite dishes, in a scene set in a
  city that always has them.

**Points to a real place**
- A skyline or a landmark that is consistent with the light direction.
- Street furniture, road markings and signage that belong to one country.
- Utility lines, balconies, shutters, roof shapes that repeat along a real street.
- Asymmetry and wear: patched road, mismatched repairs, a tree growing through a fence.
- Weather and season that match the vegetation.

**Points to effects work**
- A building that is too tall, too clean or too perfectly aligned.
- A crowd, a vehicle or a skyline that has no source in the film's production notes.
- The same shot described in the production's own account as "digital", "extended" or "CGI".

## Cues in the record (film.py gives you the sentences)

- "backlot", "soundstage", "the set was built", "matte painting", "rear projection", "miniature",
  "green screen" — a set or an effects shot.
- "on location", "filmed in", "shot at", "exteriors were shot" — a real place, but which one is still open.

## Cues in today's geometry (reframe.py)

- The frame's buildings are still there and align at a solved pose with a healthy inlier count and a
  unique peak: a real place, at least in part.
- The place named by the film shows nothing like the frame, while the frame is clearly not a set: the
  building was rebuilt, the street was redeveloped, or the film's account is about a different scene.
- No street-view coverage at all: not evidence either way. Say so.

## What a set means for a visitor

- A set that still exists (a studio backlot, a standing set on a tour) can be visited as a set. The card
  says where it stands and what a visitor sees from the public side.
- A set that was struck does not exist. The card says what the location was used for and what stands
  there now.
- Effects work has no place. The card names the real shooting site if there is one, and says plainly
  that the image was made.
