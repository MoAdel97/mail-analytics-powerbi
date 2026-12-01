# MailAnalytics

A Power BI report for a direct mail program. Letters go out in drops. Owners reply by phone, voicemail
or text, sometimes months later. The report answers three questions: is the mail working, who replies,
and which recent drops are behind. It is built on synthetic data: 60,001 letters in 63 drops over
2023–2024, and 235 letters with a real reply.

> **All data is synthetic.** See [below](#all-data-is-synthetic).

## Pages

**1. Summary: is the mail working?** Letters, replies, one response rate with a 95% range, and whether
drops still in market are on pace.

![Summary page](images/1-summary.png)

**2. Who replies: where should we mail?** Response rate by case type, phone numbers found, state, offer
formula, offer size and property type, each with a 95% range against the overall rate.

![Who replies page](images/2-who-replies.png)

**3. Drops in market: which drops need a look?** Each drop's replies so far against what we'd expect
by now, with a status: on track, below expected, low delivery, or too early to call.

![Drops in market page](images/3-drops-in-market.png)

**4. When replies arrive: how long should we wait before judging a drop?** How many days replies take,
the share within 60 days, and how owners make contact.

![When replies arrive page](images/4-when-replies-arrive.png)

**5. Data notes: how are the numbers counted?** Definitions, data freshness, and known gaps in the data.

![Data notes page](images/5-data-notes.png)

## Data model

A star schema: two fact tables share seven dimension tables. The two facts are not joined directly.
Measures pass the letter filter to replies with `TREATAS` on `mailing_id`.

```mermaid
erDiagram
    Fact_mailing }o--|| Dim_drop : drop_key
    Fact_mailing }o--|| Dim_batch : batch_key
    Fact_mailing }o--|| Dim_property : property_key
    Fact_mailing }o--|| Dim_lead : lead_key
    Fact_mailing }o--|| Dim_case_type : case_type_key
    Fact_mailing }o--|| Dim_mail_flags : flags_key
    Fact_mailing }o--|| Dim_date : "inhome_date_key (mail_date_key inactive)"
    Fact_response }o--|| Dim_drop : drop_key
    Fact_response }o--|| Dim_batch : batch_key
    Fact_response }o--|| Dim_property : property_key
    Fact_response }o--|| Dim_lead : lead_key
    Fact_response }o--|| Dim_case_type : case_type_key
    Fact_response }o--|| Dim_date : response_date_key

    Fact_mailing {
        string mailing_id
        int letters
        float offer
    }
    Fact_response {
        string response_id
        string mailing_id
        int days_to_respond
        string event_type
        bool is_spam
    }
```

`Fact_mailing` has one row per letter. `Fact_response` has one row per contact; a letter can have
several, and some are spam.

## How to run

You need Power BI Desktop. Python is only needed to rebuild the data.

1. Clone the repo.
2. Optional: rebuild the CSVs. The output is the same as the committed files.
   ```
   cd generator
   pip install -r requirements.txt
   python generate.py --out ../data
   ```
   `python generate.py --summary` prints the totals without writing files. `--seed` gives a different data set.
3. Open `report/MailAnalytics.pbip` in Power BI Desktop.
4. Set the `DataFolder` parameter to the full path of your `data\` folder, ending in `\`.
   (Transform data → Edit parameters.) It is set to `D:\Portfolio\MailAnalytics\data\`.
5. Click Refresh.

`sql/create_tables.sql` is an optional SQL Server version of the same tables, with `BULK INSERT`
statements to load the CSVs. The report does not use it; it reads the CSVs directly.

## Techniques used

- **PBIP format.** The model is TMDL and the report is PBIR JSON, so every change is a readable diff in git.
- **Star schema** with a second, inactive date relationship for mail date. In-home date is the active one.
- **One time-adjusted response rate.** A letter only counts toward the rate in proportion to how long
  it has been in market (`Letters Matured`), so recent drops don't drag the rate down.
- **95% ranges** on every rate (Wilson interval). Groups with fewer than 10 replies are shown hollow and grey.
- **Expected replies per drop.** A drop is "Below expected" when a Poisson test puts its reply count
  under a 5% chance. Drops expecting fewer than 3 replies are "Too few to call".
- **`TREATAS`** to apply letter-level filters to replies without joining the two fact tables.
- **SVG images built in DAX measures** for KPI tiles, dot plots and the reply curve.
- **Power Query CSV import** with a `DataFolder` parameter.
- **Python generator** (Faker, numpy, pandas) with a fixed seed (42).

## All data is synthetic

Every row comes from `generator/generate.py`. Names and addresses come from the Faker library. Every
number comes from seeded random draws. No real data is read or used, and no real company, person,
property or campaign is described.

The patterns are built in on purpose so the report has something to find. For example, some case
types and states are set to reply more often than others. The findings show what
the report can do. They are not facts about real direct mail.

## Known limits

- The patterns are planted by the generator, so the findings say nothing about real mail.
- Each offer formula ran in a different period, so formula and season can't be separated.
- No randomized tests were run. Groups differ in more than one way, so differences are associations, not causes.
- 797 letters in one drop have no in-home date. They count in totals but not in timing or maturity.
- Two drops record more deliveries than letters mailed. The report flags them instead of hiding them.
- `DataFolder` is an absolute path and must be changed on another machine.
- The report has been built and tested in Power BI Desktop only, not published to the Power BI service.
- The "as of" date is fixed at 31 Dec 2024, so "Data is 5 days old" doesn't change over time.

More detail: [docs/case-study.md](docs/case-study.md).

Built by Muhammed Adel Ahmed · [LinkedIn](https://linkedin.com/in/muhammed-adel97)
