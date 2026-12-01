# Mail Analytics report: design system

Look: a navy navigation rail, a soft blue-grey canvas, white cards, and four accent colours
that each mean something. Colourful, but every colour has a job.

## Avoid
- Rainbow charts (every bar a different colour), donuts and pies, 3D, gradients, icons
- Raw field names (vm_address, batch_no); ALL-CAPS everywhere
- The same number repeated on every page; more than one "response rate"
- Data labels on every bar AND an axis

## Canvas and layout (1280 x 720)
- Navigation rail: x 0, width 208, full height, fill #16233F
- Content area: x 232 to 1256 (24 margin), cards separated by 14 gaps
- Header: title y 20, subtitle y 52. KPI row y 84, height 88
- Cards: white, corner radius 10, soft shadow (#16233F, ~94% transparent, small), no border
- Every page uses the same rail, the same header position and the same KPI-row height

## Navigation rail (same on every page)
- App name "Mail Analytics" 17 Semibold white; "Direct mail analytics" 11 #8FA0BF
- Page navigator (vertical): text 12.5 #AEB9D0; selected page white on #22345C with a
  3px #14A098 bar on the left
- "FILTERS" label 10 #7183A6, then dropdown slicers: fill #1F2F52, border #2C3F69,
  text #DCE3F0, label 9.5 #7F90B2. Slicers synced across all pages
- Bottom: data freshness box. Amber (#F2A93B text, amber 10% fill, amber 35% border)
  with "⚠ Data is N days old" when the latest reply is more than 14 days old;
  otherwise the same box in muted rail colours

## Colour
Canvas            #EEF2F7
Card              #FFFFFF
Ink (titles)      #16233F
Secondary text    #5D6B85
Tertiary text     #7A869C
Gridlines         #EEF1F5
Axis line         #DDE3EC

Accents (each has a meaning):
Blue   #2563A6  the main data series; letters / volume
Teal   #14A098  good news: above the overall rate, on track, replies
Amber  #F2A93B  attention / third finding; stale data
Coral  #E4605E  below expected, needs a look
Context blue-grey  #B9C7DD  still in market, comparison series
Range (interval)   #D7DFEB  (teal range #BDE7E3 behind a teal dot)
Too few to judge   hollow dot, stroke #AAB4C4

## Type (Segoe UI only)
Page title 22 Semibold #16233F · subtitle 12 #5D6B85 (one sentence: the answer)
Card title 13 Semibold #16233F (states the finding) · card subtitle 10.5 #7A869C
KPI label 11 #5D6B85 · KPI value 28 Semibold #16233F · KPI context 10.5 #7A869C
Axis labels 9.5 #5D6B85

## Components
- KPI tiles: white card, 4px accent bar on the LEFT edge in the tile's accent colour.
  One hero tile per page filled #16233F with white value (the page's key number).
  Status pill inside a tile: coral #E4605E on #FDE8E7, or teal #0E8077 on #DDF3F1.
- Finding chips: a 64x44 coloured block (blue / teal / amber) with the big number in white
  bold, headline 11.5 Semibold to the right, supporting numbers 10.5 grey below.
- Rate charts: dot + interval bar; colour the dot teal when clearly above the overall rate,
  coral when clearly below, blue otherwise; hollow when fewer than 10 replies. Dashed ink
  reference line labelled "Overall x%".
- Column charts: blue columns ~64% of slot width, small rounded tops, no gridlines,
  no y-axis; label only the peak; short month labels ("Sep 24", "Nov", "Jan 25"),
  every other month; blue-grey for still-in-market months; legend top right.
- Tables: hairline rows #EEF1F5, right-aligned numbers, header 9.5 #7A869C,
  status column uses the pill colours.

## Numbers and writing
Counts 12,345 · rates 0.40% · money $234k · dates 26 Dec 2024.
One response rate everywhere: replies / letters matured (time-adjusted), spam excluded.
Page title = the question; subtitle = the answer. Card titles state the finding,
measure-driven where practical.
