"""Main analyses (aggregate outputs only).

Part 1 uses the cohort from 02_build_cohort.py. The main population (P1) is discharges from 2018 to 2024 with stays
of at least 31 days. Outputs: rates of no use at discharge by jurisdiction under four conventions for all-None records,
with Wilson 95% CIs and ranks; the distribution of all-None records; Massachusetts and New Jersey trends.
Part 2 reads the public-use files again: the coding audit, two broader populations, the reconstruction of a national
analysis of completed episodes (2015 to 2019), and the reproduction of New Jersey's block grant Table 18 (2022 to 2024).
Writes CSV files and summary.json to RESULTS.

Conventions for all-None records: F dropped (frequency fields only); S1 counted as no use in Massachusetts and
New Jersey, whose forms document "None" as reported no use; A as S1 with all records in the denominator;
Sall counted as no use in every jurisdiction.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import COHORT, RESULTS, TEDSD
from tedsd_io import read_tedsd

OUT = RESULTS
OUT.mkdir(parents=True, exist_ok=True)
MA, NJ = 25, 34
DRUG4 = [3, 5, 7, 10]
ABBR = {1: 'AL', 2: 'AK', 4: 'AZ', 5: 'AR', 6: 'CA', 8: 'CO', 9: 'CT', 10: 'DE', 11: 'DC', 12: 'FL', 13: 'GA', 15: 'HI', 16: 'ID',
        17: 'IL', 18: 'IN', 19: 'IA', 20: 'KS', 21: 'KY', 22: 'LA', 23: 'ME', 24: 'MD', 25: 'MA', 26: 'MI', 27: 'MN', 28: 'MS',
        29: 'MO', 30: 'MT', 31: 'NE', 32: 'NV', 33: 'NH', 34: 'NJ', 35: 'NM', 36: 'NY', 37: 'NC', 38: 'ND', 39: 'OH', 40: 'OK',
        41: 'OR', 42: 'PA', 44: 'RI', 45: 'SC', 46: 'SD', 47: 'TN', 48: 'TX', 49: 'UT', 50: 'VT', 51: 'VA', 53: 'WA', 54: 'WV',
        55: 'WI', 56: 'WY', 72: 'PR'}
RES = {}


def wilson(k, n, z=1.959963984540054):
    k = np.asarray(k, float)
    n = np.asarray(n, float)
    p = np.where(n > 0, k / np.maximum(n, 1), np.nan)
    den = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / den
    return c - h, c + h


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()[:16]


def classify(d):
    """Discharge use group for the admission primary substance (same rules as 02_build_cohort.py) and the all-None flag."""
    T = d[['SUB1_D', 'SUB2_D', 'SUB3_D']].to_numpy()
    G = d[['FREQ1_D', 'FREQ2_D', 'FREQ3_D']].to_numpy()
    prim = d.SUB1.to_numpy()
    match = T == prim[:, None]
    gmin = np.where(match, G, 99).min(1)
    gmax = np.where(match, G, -99).max(1)
    valid = match.any(1) & (gmin == gmax) & (gmin >= 1) & (gmin <= 3)
    grp = np.where(valid, np.select([gmin == 3, gmin == 2, gmin == 1], ['D', 'R', 'N'], 'U'), 'U')
    anyvalid = ((T >= 2) & (T <= 19)).any(1)
    allnone = (~anyvalid) & (d.SUB1_D.to_numpy() == 1)
    return grp, allnone


def state_rates(df, min_known=100):
    """df needs columns st, grp, allnone. Per-jurisdiction rates under F, S1, A, Sall with Wilson CIs and ranks."""
    rows = []
    for s, g in df.groupby('st'):
        N = (g.grp == 'N').sum()
        K = g.grp.isin(['D', 'R', 'N']).sum()
        E = (g.grp.eq('U') & g.allnone).sum()
        n = len(g)
        doc = s in (MA, NJ)
        rows.append({'STFIPS': s, 'state': ABBR.get(s, str(s)), 'n': n, 'known': K, 'allnone': E,
                     'F_k': N, 'F_n': K, 'S1_k': N + (E if doc else 0), 'S1_n': K + (E if doc else 0),
                     'A_k': N + (E if doc else 0), 'A_n': n, 'Sall_k': N + E, 'Sall_n': K + E})
    R = pd.DataFrame(rows)
    R = R[R.known >= min_known].copy()
    for c in ['F', 'S1', 'A', 'Sall']:
        R[f'{c}_rate'] = R[f'{c}_k'] / R[f'{c}_n']
        lo, hi = wilson(R[f'{c}_k'], R[f'{c}_n'])
        R[f'{c}_lo'] = lo
        R[f'{c}_hi'] = hi
        R[f'{c}_rank'] = R[f'{c}_rate'].rank(ascending=False, method='min').astype(int)
    return R.sort_values('S1_rate', ascending=False)


# ---------------------------------------------------------------- Part 1: cohort-based analyses (P1)
z = pd.read_parquet(COHORT, columns=['year', 'STFIPS', 'LOS', 'REASON', 'grp', 'utype', 'LIVARAG', 'LIVARAG_D', 'SERVICES_D', 'drug'])
z['st'] = z.STFIPS.astype(int)
z['allnone'] = z.utype.eq('explicit_none')
P1 = z[z.year.between(2018, 2024) & (z.LOS >= 31)].copy()
R = state_rates(P1)
R.round(5).to_csv(OUT / 'jurisdiction_rates_2018_2024.csv', index=False)
d = (R.S1_rank - R.F_rank).abs()
other = R[~R.STFIPS.isin([MA, NJ])]
summ = {'P1_records': int(len(P1)), 'P1_states_included': int(len(R)),
        'max_abs_rank_change_other_states_F_to_S1': int((other.S1_rank - other.F_rank).abs().max()),
        'median_abs_rank_change_all': float(d.median())}
for s, nm in [(NJ, 'NJ'), (MA, 'MA')]:
    r = R[R.STFIPS == s].iloc[0]
    summ[nm] = {c: (round(float(r[c]), 4) if any(t in c for t in ['rate', '_lo', '_hi']) else int(r[c])) for c in R.columns if c not in ('state',)}
RES['jurisdiction_rates'] = summ

# all-None records: distribution
E = P1[P1.allnone]
byst = E.groupby('st').size().rename('allnone').to_frame().join(P1.groupby('st').size().rename('n'))
byst['share_of_state_records'] = byst.allnone / byst.n
byst['share_of_all_allnone'] = byst.allnone / byst.allnone.sum()
byst = byst.sort_values('allnone', ascending=False)
byst.index = [ABBR.get(i, i) for i in byst.index]
byst.round(5).to_csv(OUT / 'all_none_by_jurisdiction_2018_2024.csv')
sy = z[(z.LOS >= 31)].groupby(['st', 'year']).agg(n=('allnone', 'size'), allnone=('allnone', 'mean')).reset_index()
sy['state'] = sy.st.map(ABBR)
sy.round(5).to_csv(OUT / 'all_none_share_jurisdiction_year_2015_2024.csv', index=False)
RES['all_none_records'] = {'P1_allnone_total': int(len(E)), 'P1_allnone_share_of_records': round(len(E) / len(P1), 4),
                           'MA_NJ_share_of_allnone': round(float(E.st.isin([MA, NJ]).mean()), 4),
                           'MA_allnone': int((E.st == MA).sum()), 'NJ_allnone': int((E.st == NJ).sum()),
                           'jurisdictions_with_any_allnone': int(E.st.nunique()),
                           'P1_unknown_total': int(P1.grp.eq('U').sum()), 'P1_unknown_share': round(float(P1.grp.eq('U').mean()), 4)}


# Massachusetts 2021 coding change: simple implied composition (the reweighted estimate is in 06_ma_reporting_change.py)
def implied_share(df, rng=None):
    out, wts = {}, {}
    for dr, g in df.groupby('drug'):
        pre, post = g[g.year <= 2020], g[g.year >= 2021]
        if rng is not None:
            pre = pre.iloc[rng.integers(0, len(pre), len(pre))]
            post = post.iloc[rng.integers(0, len(post), len(post))]
        kp = pre[pre.grp.isin(['D', 'R', 'N'])]
        kq = post[post.grp.isin(['D', 'R', 'N'])]
        nE = int(post.allnone.sum())
        if nE < 30 or len(kp) < 30:
            continue
        p = kp.grp.value_counts(normalize=True).reindex(['D', 'R', 'N'], fill_value=0)
        tot = len(kq) + nE
        imp = (p * tot - kq.grp.value_counts().reindex(['D', 'R', 'N'], fill_value=0)) / nE
        out[dr] = imp
        wts[dr] = nE
    W = sum(wts.values())
    return {g: float(sum(out[k][g] * wts[k] for k in out) / W) for g in ['D', 'R', 'N']}, {k: int(v) for k, v in wts.items()}


ma = z[(z.st == MA) & z.year.between(2018, 2024) & (z.LOS >= 31)]
ma_h = ma[(ma.LIVARAG == 1) & ma.LIVARAG_D.isin([1, 2, 3])]
a4 = {}
for nm, dfm in [('P1_all_living', ma), ('homeless_housing_known', ma_h)]:
    est, w = implied_share(dfm)
    rng = np.random.default_rng(20261120)
    boots = [implied_share(dfm, rng)[0]['N'] for _ in range(999)]
    a4[nm] = {'implied_composition': {k: round(v, 4) for k, v in est.items()},
              'N_share_95ci': [round(float(np.percentile(boots, 2.5)), 4), round(float(np.percentile(boots, 97.5)), 4)],
              'allnone_weights_2021_2024': w}
RES['ma_simple_implied_composition'] = a4
tr = []
for s in (MA, NJ):
    for y, g in z[(z.st == s) & (z.LOS >= 31)].groupby('year'):
        K = g.grp.isin(['D', 'R', 'N'])
        tr.append({'state': ABBR[s], 'year': y, 'n': len(g), 'known': int(K.sum()), 'allnone': int(g.allnone.sum()),
                   'N_share_of_known': round(float((g.grp == 'N')[K].mean()), 4) if K.any() else np.nan,
                   'N_plus_allnone_share_of_all': round(float(((g.grp == 'N') | g.allnone).mean()), 4),
                   'allnone_share_of_all': round(float(g.allnone.mean()), 4)})
pd.DataFrame(tr).to_csv(OUT / 'ma_nj_trend_2015_2024.csv', index=False)

# profile of all-None records in New Jersey and Massachusetts (P1)
REASONS = {1: 'completed', 2: 'dropped_out', 3: 'terminated', 4: 'transferred', 5: 'incarcerated', 7: 'other'}
SERV = {1: 'detox_hosp', 2: 'detox_res', 3: 'rehab_hosp', 4: 'res_short', 5: 'res_long', 6: 'op_intensive', 7: 'op', 8: 'detox_amb'}
a5 = {}
for s in (NJ, MA):
    g = P1[P1.st == s]
    for lab, m in [('allnone', g.allnone), ('known', g.grp.isin(['D', 'R', 'N']))]:
        h = g[m]
        a5[f'{ABBR[s]}_{lab}'] = {'n': int(len(h)), 'reason': h.REASON.map(REASONS).value_counts(normalize=True).round(4).to_dict(),
                                  'service_d': h.SERVICES_D.map(SERV).value_counts(normalize=True).round(4).to_dict()}
RES['nj_ma_record_profile'] = a5

# New Jersey and Massachusetts by year and by discharge setting
rows = []
for s in (NJ, MA):
    g = P1[P1.st == s]
    for key, grpby in [('year', g.year), ('setting', g.SERVICES_D.map(SERV))]:
        for v, h in g.groupby(grpby):
            K = h.grp.isin(['D', 'R', 'N'])
            Nn = (h.grp == 'N')
            Ee = h.allnone
            rows.append({'state': ABBR[s], 'by': key, 'value': v, 'n': len(h), 'known': int(K.sum()), 'allnone': int(Ee.sum()),
                         'F_rate': round(float(Nn[K].mean()), 4) if K.any() else np.nan,
                         'S1_rate': round(float((Nn | Ee)[K | Ee].mean()), 4) if (K | Ee).any() else np.nan})
pd.DataFrame(rows).to_csv(OUT / 'nj_ma_by_year_and_setting_2018_2024.csv', index=False)

# ---------------------------------------------------------------- Part 2: analyses of the public-use files
COLS = ['STFIPS', 'AGE', 'SERVICES_D', 'REASON', 'LOS', 'METHUSE'] + [f'SUB{k}' for k in (1, 2, 3)] + [f'FREQ{k}' for k in (1, 2, 3)] + \
       [f'SUB{k}_D' for k in (1, 2, 3)] + [f'FREQ{k}_D' for k in (1, 2, 3)]
audit, flynn, P2rows, P3rows, src = {}, [], [], [], {}
DRUG = list(range(3, 20))
LEVEL = {4: 'Short-term residential', 5: 'Long-term residential', 6: 'Intensive outpatient', 7: 'Outpatient'}
off_rows, recon = [], []


def drug_status(d, suf, conv):
    """Drug use and known status at admission (suf='') or discharge (suf='_D').
    conv S: "None" counts as a known value of no use; S2: as S, and every substance slot must be reported (not -9);
    S3: as S, with "None" counted only in the primary slot and the primary slot reported (the federal rule);
    F: frequency fields only."""
    use = np.zeros(len(d), bool)
    unk = np.zeros(len(d), bool)
    anyk = np.zeros(len(d), bool)
    slotmiss = np.zeros(len(d), bool)
    for k in (1, 2, 3):
        s = d[f'SUB{k}{suf}'].to_numpy()
        f = d[f'FREQ{k}{suf}'].to_numpy()
        isd = np.isin(s, DRUG)
        use |= isd & np.isin(f, [2, 3])
        unk |= isd & (f == -9)
        slotmiss |= (s == -9)
        none_ok = (s == 1) if (conv != 'S3' or k == 1) else np.zeros(len(d), bool)
        anyk |= (none_ok | ((s == 2) & (f != -9)) | (isd & (f != -9))) if conv in ('S', 'S2', 'S3') else (f != -9)
    known = use | (anyk & ~unk)
    if conv == 'S2':
        known = use | (anyk & ~unk & ~slotmiss)
    if conv == 'S3':
        known = use | (anyk & ~unk & (d[f'SUB1{suf}'].to_numpy() != -9))
    return use, known


for y in sorted(TEDSD):
    d, p = read_tedsd(y, COLS)
    src[y] = {'file': p.name, 'sha256_16': sha(p), 'rows': int(len(d))}
    grp, alln = classify(d)
    d['grp'] = grp
    d['allnone'] = alln
    d['st'] = d.STFIPS.astype(int)
    if 2018 <= y <= 2024:   # coding audit
        a = {'records': int(len(d)), 'allnone': int(alln.sum())}
        for k in (1, 2, 3):
            m = d[f'SUB{k}_D'] == 1
            a[f'SUB{k}_D_none'] = int(m.sum())
            a[f'FREQ{k}_D_values_when_none'] = d.loc[m, f'FREQ{k}_D'].value_counts().to_dict()
        a['SUB1_D_missing'] = int((d.SUB1_D == -9).sum())
        a['allnone_by_state_top'] = d[alln].st.map(ABBR).value_counts().head(8).to_dict()
        audit[y] = a
    if 2015 <= y <= 2019:   # reconstruction of a national analysis of completed episodes
        c = d[d.REASON == 1]
        for s in (NJ, 'US'):
            g = c if s == 'US' else c[c.st == s]
            miss = g.FREQ1_D == -9
            flynn.append({'year': y, 'scope': 'NJ' if s == NJ else 'US', 'completed': int(len(g)), 'freq1d_missing': int(miss.sum()),
                          'allnone_among_missing': int((miss & g.allnone).sum())})
    if 2018 <= y <= 2024:   # broader populations
        ad = d[(d.AGE >= 3) & (d.REASON != 6)]
        p2 = ad[ad.SUB1.between(2, 19) & ad.FREQ1.isin([2, 3])]
        P2rows.append(p2[['st', 'grp', 'allnone']].assign(year=y))
        p3 = ad[ad.SUB1.isin(DRUG4) & (ad.FREQ1 == 3)]
        P3rows.append(p3[['st', 'grp', 'allnone']].assign(year=y))
    if y in (2022, 2023, 2024):   # New Jersey block grant Table 18
        nj = d[d.st == NJ]
        zz = nj[nj.SERVICES_D.isin(list(LEVEL)) & ~nj.REASON.isin([5, 6]) & (nj.METHUSE != 1)]
        for lv, g in zz.groupby('SERVICES_D'):
            for conv in ('S3', 'S2', 'S', 'F'):
                u1, k1 = drug_status(g, '', conv)
                u2, k2 = drug_status(g, '_D', conv)
                el = k1 & k2
                us = el & u1
                off_rows.append({'year': y, 'level': LEVEL[lv], 'convention': conv, 'after_exclusions': len(g), 'allnone': int(g.allnone.sum()),
                                 'eligible': int(el.sum()), 'abstinent_T1': int((el & ~u1).sum()), 'abstinent_T2': int((el & ~u2).sum()),
                                 'users_T1': int(us.sum()), 'users_abstinent_T2': int((us & ~u2).sum())})
            u1, k1 = drug_status(g, '', 'S')
            u2, k2 = drug_status(g, '_D', 'S')
            el = k1 & k2
            for rs, h in g.assign(el=el).groupby('REASON'):
                recon.append({'year': y, 'level': LEVEL[lv], 'reason': REASONS.get(rs, rs), 'records': len(h), 'S_eligible': int(h.el.sum()),
                              'allnone': int(h.allnone.sum()), 'allnone_eligible': int((h.el & h.allnone).sum())})
    print(y, 'done', flush=True)
RES['coding_audit'] = audit
RES['sources'] = src
fl = pd.DataFrame(flynn)
fl.to_csv(OUT / 'completed_treatment_2015_2019.csv', index=False)
fs = fl.groupby('scope')[['completed', 'freq1d_missing', 'allnone_among_missing']].sum()
RES['completed_treatment'] = {sc: {'completed': int(r.completed), 'freq1d_missing': int(r.freq1d_missing),
                                   'missing_share': round(r.freq1d_missing / r.completed, 4),
                                   'allnone_share_of_missing': round(r.allnone_among_missing / max(r.freq1d_missing, 1), 4)}
                              for sc, r in fs.iterrows()}
off = pd.DataFrame(off_rows)
off['pct_T2_all'] = (100 * off.abstinent_T2 / off.eligible).round(1)
off['pct_T2_users'] = (100 * off.users_abstinent_T2 / off.users_T1).round(1)
off.to_csv(OUT / 'nj_table18_replication.csv', index=False)
pd.DataFrame(recon).to_csv(OUT / 'nj_table18_reconciliation_by_reason.csv', index=False)
a7 = {}
for nm, frames in [('any_primary_any_stay', P2rows), ('four_drugs_daily_any_stay', P3rows)]:
    Q = pd.concat(frames, ignore_index=True)
    RR = state_rates(Q)
    RR.round(5).to_csv(OUT / f'jurisdiction_rates_{nm}.csv', index=False)
    a7[nm] = {'records': int(len(Q)), 'allnone': int(Q.allnone.sum()), 'MA_NJ_share_of_allnone': round(float(Q[Q.allnone].st.isin([MA, NJ]).mean()), 4),
              'states': int(len(RR))}
    for s in (NJ, MA):
        r = RR[RR.STFIPS == s].iloc[0]
        a7[nm][ABBR[s]] = {'F_rate': round(float(r.F_rate), 4), 'F_rank': int(r.F_rank), 'S1_rate': round(float(r.S1_rate), 4), 'S1_rank': int(r.S1_rank),
                           'A_rate': round(float(r.A_rate), 4), 'A_rank': int(r.A_rank), 'known': int(r.known), 'allnone': int(r.allnone)}
RES['broader_populations'] = a7
(OUT / 'summary.json').write_text(json.dumps(RES, indent=1, default=str))
print(json.dumps({k: RES[k] for k in ['jurisdiction_rates', 'all_none_records', 'broader_populations', 'completed_treatment']}, indent=1, default=str))
