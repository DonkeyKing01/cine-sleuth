# Then and now: reading the comparison and writing the ledger

`thennow.py` works in two modes:

1. **Street-view mode** (`--pose align.json`): renders the solved camera pose from two street-view captures —
   the capture closest to the filming year ("then") and the latest ("now"). Both are re-aligned around the
   solved pose (with automatic zoom step-down and black-padding trimming for legacy 2008–2013 Google
   captures, and Baidu timeline support inside mainland China).
2. **Reference-photo mode** (`--now-photo today.jpg --now-date YYYY-MM --now-source "..."`): when street
   view does not cover the spot (pedestrian steps, gardens, courtyards, viewpoints), aligns a modern ground
   photo directly to the still via RootSIFT + RANSAC homography (or displays them side-by-side unwarped if
   inliers < 10).

## What the sheet tells you

- **still | then | now** — the frame, the capture nearest the filming year, the latest capture. Each panel
  carries its capture date, year gap from the film, and its inlier count against the still.
- **still over then / still over now** — a 50/50 blend. Where the blend is sharp, the structure is the
  same; where it ghosts, something moved, was rebuilt or was removed.
- **change map** — edges that differ between the two captures, drawn on the newer one. It is only drawn
  when the two captures align to each other (`change_map_reliable` in the JSON, ≥ 15 inliers); otherwise
  the panel stays desaturated so no misleading heatmap is shown.

## Dates discipline

- "Then" is the capture nearest the filming year, not the filming year. Print the gap in years.
- A capture taken decades after the film is a comparison with the intervening history, not with the
  film's own day. Say what the gap is.
- If the oldest capture is still years after the film, the comparison is "the place since the film",
  and the ledger should say so.
- Satellite imagery, street view and modern user photos are from different dates; do not mix them in one claim.

## The ledger (what to write in notes.md)

Go through the frame in a fixed order and write one line each: what was there in the film, what is
there in the capture, and what that means for a visitor.

- Ground: road surface, kerbs, paving, steps, railings.
- Buildings: façade, roofline, windows, doors, signage, shopfronts.
- Vegetation: trees grown, removed, replaced.
- Street furniture: poles, lamps, benches, bins, bus stops, signage.
- Sky and horizon: new towers, cranes, bridges, removed chimneys.
- Access: gates, fences, ticket desks, private signs, construction.

Keep it to what the images show. "The trees are bigger" is a finding; "the café from the film is gone"
needs a source beyond the two images.

## When the comparison cannot be made

- One capture only: say the place has a single capture and give its date.
- The "then" capture does not show the still's view (`verdict` in the JSON): report that the older
  capture at this spot looks different, and read the best-match heading the script prints — it often
  points at what changed.
- No street view at all (pedestrian zones, private sites, backlots): supply a modern ground photograph
  with `--now-photo`, `--now-date`, and `--now-source`, and label the source and its date.
