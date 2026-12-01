# Case study: MailAnalytics

All numbers here come from the synthetic data in this repo (seed 42). See the
[README](../README.md#all-data-is-synthetic).

## The problem

A direct mail program sends letters in drops of a few hundred to about 1,500. Owners reply by phone,
voicemail or text. Most replies come in the first two weeks, but some arrive months later.

That makes simple questions hard to answer:

- **Is the mail working?** A raw "replies ÷ letters" rate is wrong for recent drops. Their replies
  haven't arrived yet, so the rate looks low.
- **Is a recent drop behind?** A drop that is 17 days old with 1 reply might be fine or might be failing.
  You need to know what to expect by day 17.
- **Who replies?** Some groups are small. A group with 3 replies can show a high rate by chance.

The data has the usual problems too: spam calls, letters with no in-home date, missing property
types, and drops that record more deliveries than letters mailed.

## Design decisions

**One response rate, adjusted for time in market.** Each drop carries the share of its eventual
replies that should have arrived by now (`expected_response_pct`). `Letters Matured` sums that share
over letters, and the rate is replies ÷ letters matured. A drop mailed last week counts for little; a
drop from last year counts in full. The same rate is used on every page, so numbers never disagree.

**Spam is excluded everywhere.** A reply counts only if it has at least one non-spam contact.
Replies count letters, not contacts: one letter with three voicemails is one reply.

**Expected replies per drop.** Expected = letters matured × the rate of mature drops. A drop is
"Below expected" when a Poisson test says its reply count would happen less than 5% of the time.
Drops expecting fewer than 3 replies are "Too few to call", because no test can judge them yet. In
the current data, 5 drops are still in market with 7 replies against about 16 expected.

**A range on every rate.** Each rate shows a 95% Wilson interval. If two ranges overlap, the
difference isn't established. Groups with fewer than 10 replies are drawn hollow and grey. This stops
a small group like Divorce (570 letters, 0.73%) from being read as the best case type.

**A 60-day judging window, taken from the data.** 89% of replies arrive within 60 days, and 90% on
drops at least 150 days old (where late replies have had time to arrive). So a drop is "mature" at 60
days.

**A data notes page.** Definitions, data freshness and known gaps sit on their own page, so the
other pages stay short and the caveats aren't lost.

**Custom tiles as SVG images.** KPI tiles, dot plots and the reply curve are SVG images built in DAX
measures. This gives exact control over layout and colour that native visuals didn't.

**Files as plain text.** The project is saved as PBIP, so the model (TMDL) and report (PBIR JSON) are
text files in git. Every fix below is a readable diff.

## Main bug: median days to reply counted spam-only letters as 0 days

### What was wrong

The "When replies arrive" page showed **8 days** as the median time to reply. The true median is
**10 days**.

The measure took the median over every letter in `Fact_response`. For each letter it found the
earliest non-spam reply:

```dax
'Median Days to Respond' =
MEDIANX (
    VALUES ( 'Fact_response'[mailing_id] ),
    CALCULATE ( MIN ( 'Fact_response'[days_to_respond] ), 'Fact_response'[is_spam] = FALSE () )
)
```

`Fact_response` holds 258 letters. 235 have a real reply. **23 have only spam.** For those 23, the
inner `MIN` finds nothing and returns BLANK. `MEDIANX` counted each BLANK as 0, which added 23 fake
"0 days" replies and pulled the median down from 10 to 8.

### How to spot it

The reply curve on the same page already filtered out spam, so it gives a quick visual check. A
median should sit on the 50% line. Before the fix, the median marker sat at 8 days, where the curve
was only at 46%. That gap confirms the median measure and the curve disagree.

Checking against the CSV in Python gives the same answer:

| Letters included | Median |
|---|---|
| 235 letters with a real reply | 10 days |
| Same, plus 23 spam-only letters as 0 | 8 days (the value shown) |

### The fix

Filter the list of letters to non-spam replies before taking the median:

```diff
- MEDIANX ( VALUES ( 'Fact_response'[mailing_id] ),
+ MEDIANX ( CALCULATETABLE ( VALUES ( 'Fact_response'[mailing_id] ), 'Fact_response'[is_spam] = FALSE () ),
      CALCULATE ( MIN ( 'Fact_response'[days_to_respond] ), 'Fact_response'[is_spam] = FALSE () ) )
```

`Late Responses` had the same pattern. Its result was right by luck: BLANK > 60 is false, so
spam-only letters never counted as late. It got the same filter, so all timing measures treat spam
the same way.

### Before and after

| | Before | After |
|---|---|---|
| Median days to reply | 8 days | 10 days |
| Summary tile | "median 8 days" | "median 10 days" |
| Median marker on the curve | 8 days, at 46% | 10 days, at 53% |
| Replies within 60 days | 89% | 89% (unchanged) |
| Late replies, 60+ days | 25 | 25 (unchanged) |

Every title and subtitle that quotes the median uses the same measure, so they all updated together.

**Lesson:** when a measure filters inside `CALCULATE`, check that the table being iterated has the
same filter. Otherwise the rows that the filter removes come back as BLANKs.

## Issues hit while building this report design

**Garbled symbols.** Measures written by a script showed "Â·" and "Ã—" instead of "·" and "×". The
script and Power BI read the text with different encodings. Fix: build every symbol in DAX with
`UNICHAR()`: `UNICHAR ( 183 )` for "·", `UNICHAR ( 215 )` for "×", `UNICHAR ( 8212 )` for "—". The
measures now contain no non-ASCII symbols that can be garbled.

**Rounded headlines.** Automatic display units turned the letters total, 60,001, into "60K". A format
string bug printed the peak month label with a stray comma and a doubled "k". Fix: exact number
formats. `Letters` uses `#,0`, KPI tiles use `FORMAT ( [Letters], "#,0" )`, and the month chart's
display units are set to none. The one short label, the busiest month, divides by 1,000 itself and
uses the format `0.0"k"`, so it reads "4.0k". Headlines now match the source exactly.

**KPI cards.** Text boxes layered on top of native cards overlapped the numbers when the cards were
resized. Fix: each tile is one image visual showing one SVG measure. The SVG's `viewBox` matches the
visual's size (245.5 × 88), so text sits where it was placed at any zoom.

**Month labels wrapping.** Axis labels like "Jan 24" broke onto two lines. Fix: the label column joins
month and year with a narrow no-break space, `UNICHAR ( 8239 )`, so each label stays on one line.

## What I'd do next

- **Test offers properly.** Each offer formula ran in a different period, so formula and season are
  mixed. Running two formulas side by side in the same drops would separate them.
- **Fix missing property types at the source.** 27,053 letters have none, which weakens the property
  type comparison.
- **Check the two drops with over 100% delivery.** They inflate the overall delivery rate (89.9%) slightly.
- **Make the data path portable.** Replace the absolute `DataFolder` path, or load from a database
  or the Power BI service.
- **Publish and schedule refresh** in the Power BI service, with the "as of" date taken from the data
  instead of a fixed parameter.
