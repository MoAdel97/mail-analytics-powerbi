"""Synthetic data generator for the Mail Analytics portfolio report.

Every row is invented: names and addresses come from Faker, all numbers from seeded random draws.
No real data is read or used. Patterns are built in on purpose so the report pages tell a story.

Usage:
    python generate.py --summary            # print aggregate stats only, write nothing
    python generate.py --out ../data        # write one CSV per table
    python generate.py --seed 7 --out ...   # different (still reproducible) data set
"""
import argparse
import math
import os
from datetime import date, timedelta

import numpy as np
import pandas as pd
from faker import Faker

AS_OF = date(2024, 12, 31)          # report "as of" date (freshness is measured from here)
CUTOFF = date(2024, 12, 26)         # last day of loaded data (latest reply); ~5 days before AS_OF
FIRST_INHOME = date(2023, 1, 9)
LAST_INHOME = date(2024, 12, 23)

# ------------------------------------------------------------------ built-in story (relative reply propensity)
TARGET_RATE = 0.0041                # long-run reply probability per letter (before time adjustment)
REPLY_MEDIAN_DAYS, REPLY_SIGMA, REPLY_MAX_DAYS = 9.0, 1.45, 220

CASE_TYPES = [  # key, code, label, trace_method, sort, share of properties, multiplier
    (1, "PRB", "Probate", "Heir search", 1, 0.65, 1.20),
    (2, "PFC", "Pre-foreclosure", "Owner search", 2, 0.20, 0.75),
    (3, "FCL", "Foreclosure", "Owner search", 3, 0.13, 0.62),
    (4, "DIV", "Divorce", "Owner search", 4, 0.01, 0.80),
    (5, "TXL", "Tax lien", "Owner search", 5, 0.01, 0.80),
    (0, "UNK", "Unknown", "None", 9, 0.00, 1.00),
]
PHONE_GROUPS = [  # phone_count range, share, multiplier
    ((0, 0), 0.30, 0.45), ((1, 1), 0.15, 0.75), ((2, 3), 0.20, 1.00), ((4, 6), 0.20, 1.30), ((7, 10), 0.15, 2.10),
]
STATES = [  # state, share, multiplier
    ("TX", 0.25, 0.50), ("OH", 0.15, 1.90), ("AZ", 0.15, 1.00), ("MI", 0.12, 1.00), ("VA", 0.10, 1.00),
    ("IN", 0.04, 1.0), ("MO", 0.04, 1.0), ("KY", 0.03, 1.0), ("AL", 0.03, 1.0), ("SC", 0.03, 1.0),
    ("WI", 0.02, 1.0), ("OK", 0.02, 1.0), ("NM", 0.02, 1.0),
]
PROPERTY_TYPES = [  # property_type value, share, multiplier
    ("", 0.40, 1.0), ("Unknown", 0.05, 1.0), ("Single Family Residential", 0.45, 1.0),
    ("Mobile home", 0.03, 0.6), ("Condominium", 0.02, 0.8), ("Townhouse", 0.01, 0.8),
    ("Vacant Land", 0.02, 0.8), ("Duplex", 0.02, 0.8),
]
FORMULAS = [  # pricing_era, first in-home date, multiplier   (C runs briefly and stands out)
    ("Formula A", date(2023, 1, 1), 1.0), ("Formula B", date(2023, 9, 1), 1.0),
    ("Formula C", date(2024, 3, 1), 1.9), ("Formula D", date(2024, 6, 1), 1.0),
]
EVENT_TYPES = [("Voicemail", 0.55), ("Received", 0.22), ("Missed", 0.15), ("Text", 0.08)]
MATCH_METHODS = [("phone", 0.45), ("vm_address", 0.30), ("vm_caller_phone", 0.13), ("vm_caller_name", 0.10), ("vm_callback_phone", 0.02)]
EXCLUDED_STATES = {"NC", "GA", "FL", "TN", "PA"}


def lognorm_cdf(d):
    if d <= 0:
        return 0.0
    return 0.5 * (1 + math.erf((math.log(d) - math.log(REPLY_MEDIAN_DAYS)) / (REPLY_SIGMA * math.sqrt(2))))


def expected_pct(days):
    """Share of a drop's eventual (60-day) replies expected by `days` since in-home; 1 when mature."""
    if days is None:
        return 0.0
    if days >= 60:
        return 1.0
    return round(lognorm_cdf(days + 0.5) / lognorm_cdf(60.5), 3)


def maturity(days):
    if days is None:
        return "Not delivered"
    if days >= 60:
        return "Mature"
    return "Mostly in" if days >= 30 else "Early"


def dkey(d):
    return int(d.strftime("%Y%m%d")) if d else -1


def pick(rng, items, n, weight_index=1):
    w = np.array([it[weight_index] for it in items], dtype=float)
    return rng.choice(len(items), size=n, p=w / w.sum())


def build(seed=42):
    rng = np.random.default_rng(seed)
    fake = Faker("en_US")
    Faker.seed(seed)

    # ---------------------------------------------------------------- drops (about 60) and batches
    inhome = []
    d = FIRST_INHOME
    while d <= LAST_INHOME:
        inhome.append(d)
        d += timedelta(days=int(rng.integers(9, 15)))
    if inhome[-1] != LAST_INHOME:
        inhome.append(LAST_INHOME)
    n_drops = len(inhome) + 1                       # + one drop mailed but not yet delivered
    drops = []
    for i in range(n_drops):
        if i < len(inhome):
            ih = inhome[i]
            appr = ih - timedelta(days=int(rng.integers(3, 7)))
        else:
            ih = None
            appr = CUTOFF - timedelta(days=1)
        drops.append(dict(drop_key=i + 1, approval_date=appr, inhome_50=ih))
    for i, dr in enumerate(drops):
        seq = sum(1 for x in drops[: i + 1] if x["approval_date"].year == dr["approval_date"].year)
        dr["drop_id"] = f"DRP-{dr['approval_date'].year}-{seq:03d}"
        dr["stream"] = "S1" if rng.random() < 0.7 else "S2"
        dr["first_scan"] = dr["approval_date"] + timedelta(days=1) if dr["inhome_50"] else None
        dr["tracking_job"] = f"TJ{rng.integers(100000, 999999)}"
        dr["date_confidence"] = rng.choice(["high", "medium", "low"], p=[0.6, 0.3, 0.1]) if dr["inhome_50"] else "unknown"
        dr["days_since_inhome"] = (CUTOFF - dr["inhome_50"]).days if dr["inhome_50"] else None
        dr["maturity"] = maturity(dr["days_since_inhome"])
        dr["expected_response_pct"] = expected_pct(dr["days_since_inhome"])
        dr["pricing_era"] = next(f for f, start, _ in reversed(FORMULAS) if (dr["inhome_50"] or CUTOFF) >= start)
    # batches: consecutive pairs of drops within the same formula period
    batches, bkey = [], 0
    for i, dr in enumerate(drops):
        if i == 0 or i % 2 == 0 or drops[i - 1]["pricing_era"] != dr["pricing_era"]:
            bkey += 1
            batches.append(dict(batch_key=bkey, batch_no=f"B{200 + bkey}", batch_int=200 + bkey, pricing_era=dr["pricing_era"]))
        dr["batch_key"] = bkey

    # delivery: normal 86-97%; 3 low (<80%, one of them in market); 2 recording more deliveries than pieces
    delivered_idx = [i for i, dr in enumerate(drops) if dr["inhome_50"]]
    in_market_idx = [i for i in delivered_idx if drops[i]["maturity"] != "Mature"]
    mature_idx = [i for i in delivered_idx if drops[i]["maturity"] == "Mature"]
    low = list(rng.choice(mature_idx, size=2, replace=False)) + [in_market_idx[len(in_market_idx) // 2]]
    over = list(rng.choice([i for i in mature_idx if i not in low], size=2, replace=False))
    for i, dr in enumerate(drops):
        dr["pieces"] = int(rng.integers(450, 1900))
        if dr["inhome_50"] is None:
            ratio = None
        elif i in low:
            ratio = float(rng.uniform(0.70, 0.78))
        elif i in over:
            ratio = float(rng.uniform(1.04, 1.12))
        else:
            ratio = float(rng.uniform(0.86, 0.97))
        dr["ratio"] = ratio
    scale = 60000 / sum(dr["pieces"] for dr in drops)
    for dr in drops:
        dr["pieces"] = max(300, int(round(dr["pieces"] * scale)))

    # ---------------------------------------------------------------- properties, leads (one owner lead per property)
    n_letters = sum(dr["pieces"] for dr in drops)
    n_props = int(n_letters / 1.28)
    ct_i = pick(rng, CASE_TYPES, n_props, 5)
    st_i = pick(rng, STATES, n_props)
    pt_i = pick(rng, PROPERTY_TYPES, n_props)
    ph_i = pick(rng, PHONE_GROUPS, n_props)
    props, leads = [], []
    for k in range(n_props):
        st = STATES[st_i[k]][0]
        ct = CASE_TYPES[ct_i[k]]
        lo, hi = PHONE_GROUPS[ph_i[k]][0]
        pc = int(rng.integers(lo, hi + 1))
        props.append(dict(property_key=k + 1, property_id=f"P{k + 1:07d}", address=fake.street_address(), city=fake.city(),
                          state=st, zip=fake.zipcode_in_state(st), county=f"{fake.last_name()} County",
                          property_type=PROPERTY_TYPES[pt_i[k]][0], case_type_count=1, case_type_combo=ct[2],
                          _ct=ct[0], _m=ct[6] * STATES[st_i[k]][2] * PROPERTY_TYPES[pt_i[k]][2] * PHONE_GROUPS[ph_i[k]][2]))
        first, last = fake.first_name(), fake.last_name()
        lead_state = st if rng.random() < 0.8 else rng.choice([s for s, _, _ in STATES])
        leads.append(dict(lead_key=k + 1, lead_id=f"L{k + 1:07d}", first_name=first, last_name=last, full_name=f"{first} {last}",
                          decedent_name=fake.name() if ct[0] == 1 else "", mailing_city=fake.city(), mailing_state=lead_state,
                          mailing_zip=fake.zipcode_in_state(lead_state), phone_count=pc,
                          has_mobile=int(pc > 0 and rng.random() < 0.7),
                          is_reachable="Reachable" if pc > 0 else rng.choice(["Unknown", "Unreachable"]),
                          mailing_state_clean=lead_state))

    # ---------------------------------------------------------------- mail flags
    flags = []
    for fk, (src, vs, ls, rule, known) in enumerate([
            ("List vendor 1", "AVM", "Lien data", "Standard", "Yes"), ("List vendor 1", "Assessor", "Lien data", "Standard", "Yes"),
            ("List vendor 2", "AVM", "None", "Standard", "Yes"), ("List vendor 2", "AVM", "Lien data", "Rounded", "Yes"),
            ("County records", "Assessor", "None", "Standard", "No"), ("County records", "AVM", "Lien data", "Rounded", "Yes")], start=1):
        flags.append(dict(flags_key=fk, source=src, value_source=vs, loans_source=ls, pricing_rule=rule, mail_status="Mailed", case_type_known=known))

    # ---------------------------------------------------------------- letters (fact_mailing)
    letters = []
    mailed_before = []           # property keys already mailed (re-mails pick from these)
    next_new = 0
    order = rng.permutation(n_props)
    for dr in drops:
        for _ in range(dr["pieces"]):
            if mailed_before and (rng.random() < 0.22 or next_new >= n_props):
                pk = int(mailed_before[rng.integers(len(mailed_before))])
            else:
                pk = int(order[next_new]) + 1
                next_new += 1
                mailed_before.append(pk)
            letters.append((dr["drop_key"], pk))
    mail = pd.DataFrame(letters, columns=["drop_key", "property_key"])
    mail["mailing_id"] = [f"M{i + 1:08d}" for i in range(len(mail))]
    dr_df = pd.DataFrame(drops).set_index("drop_key")
    pr_df = pd.DataFrame(props).set_index("property_key")
    mail["batch_key"] = mail["drop_key"].map(dr_df["batch_key"])
    mail["lead_key"] = mail["property_key"]
    mail["case_type_key"] = mail["property_key"].map(pr_df["_ct"])
    mail["flags_key"] = rng.integers(1, len(flags) + 1, size=len(mail))
    appr = mail["drop_key"].map(dr_df["approval_date"])
    ih = mail["drop_key"].map(dr_df["inhome_50"])
    mail["mail_date_key"] = [dkey(a + timedelta(days=1)) for a in appr]
    mail["inhome_date_key"] = [dkey(x) for x in ih]
    mail["letters"] = 1
    value = np.round(np.exp(rng.normal(math.log(290000), 0.50, len(mail))), -2)
    era = mail["drop_key"].map(dr_df["pricing_era"])
    factor = era.map({"Formula A": 0.62, "Formula B": 0.58, "Formula C": 0.60, "Formula D": 0.64}).to_numpy()
    offer = value * factor * rng.uniform(0.95, 1.05, len(mail))
    offer = np.where(era == "Formula C", np.round(offer, -3), np.round(offer, 0))
    no_offer = rng.random(len(mail)) < 0.001
    mail["offer"] = np.where(no_offer, np.nan, offer)
    mail["value_used"] = value
    mail["value_propstream"] = np.round(value * rng.uniform(0.9, 1.1, len(mail)), -2)
    owes = mail["case_type_key"].isin([2, 3]).to_numpy() | (rng.random(len(mail)) < 0.2)
    mail["loans_owed"] = np.where(owes, np.round(value * rng.uniform(0.3, 0.8, len(mail)), -2), 0.0)
    mail["offer_above_loans"] = mail["offer"] - mail["loans_owed"]
    mail["offer_calculated_date"] = [a - timedelta(days=2) for a in appr]

    # ---------------------------------------------------------------- replies (fact_response)
    m = mail["property_key"].map(pr_df["_m"]).to_numpy()
    m = m * mail["drop_key"].map(era.groupby(mail["drop_key"]).first().map({f: mu for f, _, mu in FORMULAS})).to_numpy()
    deliv = mail["drop_key"].map(dr_df["ratio"]).fillna(0).clip(upper=1.0).to_numpy()
    p = TARGET_RATE * m / m[deliv > 0].mean() * deliv
    # one in-market drop runs low on purpose
    low_inm = drops[in_market_idx[0]]["drop_key"]
    p = np.where(mail["drop_key"] == low_inm, p * 0.35, p)
    replied = rng.random(len(mail)) < p
    t = np.minimum(np.floor(np.exp(rng.normal(math.log(REPLY_MEDIAN_DAYS), REPLY_SIGMA, len(mail)))), REPLY_MAX_DAYS).astype(int)
    rows = []
    rid = 0
    ihd = mail["drop_key"].map(dr_df["inhome_50"]).to_numpy()
    for i in np.nonzero(replied)[0]:
        if ihd[i] is None:
            continue
        n_ev = 1 + rng.poisson(0.25)
        day = int(t[i])
        for e in range(n_ev):
            ev_day = day + (0 if e == 0 else int(rng.integers(0, 10)))
            rdate = ihd[i] + timedelta(days=ev_day)
            if rdate > CUTOFF:
                continue
            rid += 1
            et = EVENT_TYPES[pick(rng, EVENT_TYPES, 1)[0]][0]
            rows.append(dict(response_id=f"R{rid:09d}", idx=i, response_date_key=dkey(rdate), days_to_respond=ev_day,
                             match_method=MATCH_METHODS[pick(rng, MATCH_METHODS, 1)[0]][0], event_type=et,
                             direction="outbound" if et == "Missed" and rng.random() < 0.1 else "inbound",
                             duration_sec=int(rng.integers(5, 400)) if et in ("Voicemail", "Received") else None, is_spam=0))
    # spam events on letters that did not reply (excluded by the report)
    for i in rng.choice(np.nonzero(~replied & (deliv > 0))[0], size=25, replace=False):
        day = int(rng.integers(1, 90))
        rdate = ihd[i] + timedelta(days=day)
        if rdate > CUTOFF:
            continue
        rid += 1
        rows.append(dict(response_id=f"R{rid:09d}", idx=i, response_date_key=dkey(rdate), days_to_respond=day,
                         match_method="phone", event_type="Missed", direction="inbound", duration_sec=None, is_spam=1))
    resp = pd.DataFrame(rows)
    for c in ["mailing_id", "batch_key", "drop_key", "property_key", "lead_key", "case_type_key"]:
        resp[c] = mail[c].to_numpy()[resp["idx"].to_numpy()]
    resp["responses"] = 1
    # make sure the latest loaded reply falls on the cutoff day (freshness box reads it)
    if resp.loc[resp.is_spam == 0, "response_date_key"].max() < dkey(CUTOFF):
        j = resp.index[(resp.is_spam == 0)][-1]
        resp.loc[j, "response_date_key"] = dkey(CUTOFF)
    resp = resp.drop(columns="idx")

    # ---------------------------------------------------------------- tables in schema order
    dim_drop = pd.DataFrame([dict(drop_key=dr["drop_key"], drop_id=dr["drop_id"], stream=dr["stream"],
                                  approval_date=dr["approval_date"], inhome_50=dr["inhome_50"], first_scan=dr["first_scan"],
                                  piece_count=dr["pieces"],
                                  delivered=None if dr["ratio"] is None else int(round(dr["pieces"] * dr["ratio"])),
                                  tracking_job=dr["tracking_job"], date_confidence=dr["date_confidence"],
                                  days_since_inhome=dr["days_since_inhome"], maturity=dr["maturity"],
                                  expected_response_pct=dr["expected_response_pct"]) for dr in drops])
    dim_drop["delivered"] = dim_drop["delivered"].astype("Int64")
    dim_drop["days_since_inhome"] = dim_drop["days_since_inhome"].astype("Int64")
    days = pd.date_range("2022-01-01", "2025-12-31")
    dim_date = pd.DataFrame(dict(date_key=days.strftime("%Y%m%d").astype(int), full_date=days.date, day_num=days.day,
                                 month_num=days.month, month_name=days.strftime("%B"), year_num=days.year,
                                 quarter_num=days.quarter, year_month=days.strftime("%Y-%m"), week_day=days.strftime("%A"),
                                 is_weekend=(days.weekday >= 5).astype(int)))
    dim_date = pd.concat([pd.DataFrame([dict(date_key=-1)]), dim_date], ignore_index=True)
    for c in ["day_num", "month_num", "year_num", "quarter_num", "is_weekend"]:
        dim_date[c] = dim_date[c].astype("Int64")
    tables = {
        "dim_batch": pd.DataFrame(batches),
        "dim_case_type": pd.DataFrame([dict(case_type_key=k, case_type_code=c, case_type_label=l, trace_method=tm, sort_order=s)
                                       for k, c, l, tm, s, _, _ in CASE_TYPES]),
        "dim_date": dim_date,
        "dim_drop": dim_drop,
        "dim_lead": pd.DataFrame(leads),
        "dim_mail_flags": pd.DataFrame(flags),
        "dim_property": pd.DataFrame(props).drop(columns=["_ct", "_m"]),
        "fact_mailing": mail[["mailing_id", "mail_date_key", "inhome_date_key", "batch_key", "drop_key", "property_key", "lead_key",
                              "case_type_key", "flags_key", "letters", "offer", "value_used", "value_propstream", "loans_owed",
                              "offer_above_loans", "offer_calculated_date"]],
        "fact_response": resp[["response_id", "mailing_id", "response_date_key", "batch_key", "drop_key", "property_key", "lead_key",
                               "case_type_key", "responses", "days_to_respond", "match_method", "event_type", "direction",
                               "duration_sec", "is_spam"]],
    }
    tables["fact_response"]["duration_sec"] = tables["fact_response"]["duration_sec"].astype("Int64")
    assert not (set(tables["dim_property"]["state"]) | set(tables["dim_lead"]["mailing_state"])) & EXCLUDED_STATES
    return tables


# ---------------------------------------------------------------------- summary (same definitions as the report)
def wilson(x, n, z=1.96):
    if n <= 0:
        return float("nan"), float("nan")
    p = x / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - h), mid + h


def summary(t):
    mail, resp, drop = t["fact_mailing"], t["fact_response"], t["dim_drop"].set_index("drop_key")
    prop, lead, ct = t["dim_property"].set_index("property_key"), t["dim_lead"].set_index("lead_key"), t["dim_case_type"].set_index("case_type_key")
    batch = t["dim_batch"].set_index("batch_key")
    real = resp[resp.is_spam == 0]
    first = real.groupby("mailing_id")["days_to_respond"].min()
    m = mail.copy()
    m["lm"] = m["drop_key"].map(drop["expected_response_pct"])
    m["rep"] = m["mailing_id"].isin(first.index).astype(int)
    pc = m["lead_key"].map(lead["phone_count"])
    m["Case type"] = m["case_type_key"].map(ct["case_type_label"])
    m["Phone numbers found"] = pd.cut(pc, [-1, 0, 1, 3, 6, 99], labels=["None found", "1", "2-3", "4-6", "7 or more"])
    st = m["property_key"].map(prop["state"])
    top5 = st.value_counts().index[:5]
    m["State"] = np.where(st.isin(top5), st, "All other")
    m["Offer formula"] = m["batch_key"].map(batch["pricing_era"])
    m["Offer size"] = pd.cut(m["offer"], [0, 1e5, 1.5e5, 2e5, 3e5, 5e5, 1e12],
                             labels=["Under $100k", "$100k-150k", "$150k-200k", "$200k-300k", "$300k-500k", "$500k+"])
    L, R, LM = len(m), int(m["rep"].sum()), m["lm"].sum()
    overall = R / LM
    lo, hi = wilson(R, LM)
    print(f"Letters {L:,} | replies {R:,} | letters matured {LM:,.0f} | overall rate {overall:.3%} (95% {lo:.3%}-{hi:.3%})")
    print(f"Properties {len(t['dim_property']):,} | drops {t['dim_drop'].shape[0]} | events {len(resp):,} (spam {int(resp.is_spam.sum())})")
    for g in ["Case type", "Phone numbers found", "State", "Offer formula", "Offer size"]:
        print(f"\n{g}:")
        a = m.groupby(g, observed=True).agg(letters=("rep", "size"), replies=("rep", "sum"), lm=("lm", "sum")).sort_values("letters", ascending=False)
        for k, r in a.iterrows():
            x, n = int(r.replies), r.lm
            rate = x / n if n else float("nan")
            l, h = wilson(x, n)
            flag = "too few (<10)" if x < 10 else ("ABOVE" if l > overall else ("below" if h < overall else "in line"))
            print(f"  {str(k):<18}{int(r.letters):>8,}{x:>6}  {rate:7.3%}  ({l:.3%}-{h:.3%})  {flag}")
    print(f"\nMedian days to reply (first reply): {first.median():.0f} | within 60 days {(first <= 60).mean():.1%} | late 60+ {int((first > 60).sum())}")
    inm = drop[(drop["maturity"] != "Mature") & (drop["expected_response_pct"] > 0)]
    mature_rate = m.loc[m["drop_key"].map(drop["maturity"]) == "Mature", "rep"].sum() / m.loc[m["drop_key"].map(drop["maturity"]) == "Mature", "lm"].sum()
    mi = m[m["drop_key"].isin(inm.index)]
    print(f"Drops in market: {len(inm)} ({len(mi):,} letters) | replies {int(mi.rep.sum())} vs expected {mi.lm.sum() * mature_rate:.1f}")
    d = t["dim_drop"]
    ratio = d["delivered"] / d["piece_count"]
    print(f"Delivery: overall {d['delivered'].sum() / d.loc[d['delivered'].notna(), 'piece_count'].sum():.1%} | under 80%: {int((ratio < 0.8).sum())} drops "
          f"| delivered > pieces: {int((ratio > 1).sum())} | no in-home date: {int(d['inhome_50'].isna().sum())}")
    print(f"Latest drop {d['inhome_50'].dropna().max()} | latest reply {pd.to_datetime(str(real['response_date_key'].max())).date()} | as-of {AS_OF}")
    ev = real.groupby("event_type")["mailing_id"].nunique().sort_values(ascending=False)
    mm = real.groupby("match_method")["mailing_id"].nunique().sort_values(ascending=False)
    print("Contacts by type:", dict(ev), "| match methods:", dict(mm))
    print("Property type missing:", f"{(m['property_key'].map(prop['property_type']).isin(['', 'Unknown'])).mean():.0%} of letters")


def write(t, out):
    os.makedirs(out, exist_ok=True)
    for name, df in t.items():
        df.to_csv(os.path.join(out, f"{name}.csv"), index=False, encoding="utf-8", lineterminator="\n", date_format="%Y-%m-%d")
        print(f"wrote {name}.csv ({len(df):,} rows)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--summary", action="store_true", help="print aggregate stats only")
    ap.add_argument("--out", help="folder to write the CSV files to")
    a = ap.parse_args()
    tables = build(a.seed)
    summary(tables)
    if a.out and not a.summary:
        write(tables, a.out)
