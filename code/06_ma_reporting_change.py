"""Massachusetts 2021 coding change: implied use composition of all-None records (eMethods).

Low window 2018 to 2020, high window 2021 to 2023; main population (stays of at least 31 days, all living situations).
Within each drug, the implied composition of all-None records in the high window is
    eps_g = [f_g,L - f_g,H + (o_L - o_H) * pi_g,L] / e_H,
where f_g is the share of all records in use group g, o the share of other records with unknown use, pi_g,L the
known-use composition of the low window, and e_H the share of all-None records in the high window. Drug-specific
estimates are combined in proportion to their numbers of all-None records. The reweighted estimate reweights the low
window to the covariate distribution of the high window with a logistic model for window membership. Percentile 95% CIs
come from 200 bootstrap samples drawn within windows. Writes RESULTS/ma_reporting_change.csv.
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import COHORT, RESULTS

warnings.filterwarnings('ignore')
z = pd.read_parquet(COHORT)
z = z[z.LOS >= 31].copy()
z['year'] = z.year.astype(int)
COV = ['agegrp', 'sex', 'raceeth', 'service', 'PSOURCE', 'NOPRIOR', 'EMPLOY', 'LIVARAG', 'ARRESTS', 'PSYPROB']
G = ['D', 'R', 'N']          # daily use, some use, no use at discharge
S = 'explicit_none'          # all-None records


def implied(df_low, df_high, s, w_low=None):
    """Implied composition of subtype-s records in the high window, pooled over drugs (weighted by subtype counts)."""
    res, wts = [], []
    for d in sorted(df_high.drug.unique()):
        lo, hi = df_low[df_low.drug == d], df_high[df_high.drug == d]
        if len(lo) < 30 or (hi.utype == s).sum() < 10:
            continue
        wl = np.ones(len(lo)) if w_low is None else w_low[df_low.drug.to_numpy() == d]
        fL = np.array([wl[(lo.grp == g).to_numpy()].sum() for g in G]) / wl.sum()
        oL = wl[((lo.grp == 'U') & (lo.utype != s)).to_numpy()].sum() / wl.sum()
        piL = fL / fL.sum() if fL.sum() > 0 else np.full(3, 1 / 3)
        fH = np.array([(hi.grp == g).mean() for g in G])
        oH = ((hi.grp == 'U') & (hi.utype != s)).mean()
        eH = (hi.utype == s).mean()
        res.append((fL - fH + (oL - oH) * piL) / eH)
        wts.append((hi.utype == s).sum())
    if not res:
        return None
    wts = np.array(wts, float)
    return (np.array(res) * wts[:, None]).sum(0) / wts.sum()


def reweight(df_low, df_high):
    d = pd.concat([df_low.assign(_h=0), df_high.assign(_h=1)], ignore_index=True)
    Xc = OneHotEncoder(handle_unknown='ignore', min_frequency=10).fit_transform(d[COV + ['drug']].fillna(-99).astype(str))
    m = LogisticRegression(C=1.0, max_iter=2000).fit(Xc, d._h)
    p = m.predict_proba(Xc[: len(df_low)])[:, 1]
    w = p / (1 - p)
    return w / w.mean()


rng = np.random.default_rng(20261201)
# The published intervals come from a run in which this generator first drew 200 bootstrap samples for another window
# pair (Arizona, 2018 to 2020 and 2023 to 2024), which is not part of the article. Drawing the same samples keeps the
# intervals identical.
az = z[z.STFIPS == 4]
n_lo, n_hi = int(az.year.isin([2018, 2019, 2020]).sum()), int(az.year.isin([2023, 2024]).sum())
for _ in range(200):
    rng.integers(0, n_lo, n_lo)
    rng.integers(0, n_hi, n_hi)

ma = z[z.STFIPS == 25]
lo = ma[ma.year.isin([2018, 2019, 2020])].reset_index(drop=True)
hi = ma[ma.year.isin([2021, 2022, 2023])].reset_index(drop=True)
est = {'unweighted': implied(lo, hi, S), 'reweighted': implied(lo, hi, S, reweight(lo, hi))}
boot = {'unweighted': [], 'reweighted': []}
for b in range(200):
    il = rng.integers(0, len(lo), len(lo))
    ih = rng.integers(0, len(hi), len(hi))
    lb, hb = lo.iloc[il].reset_index(drop=True), hi.iloc[ih].reset_index(drop=True)
    r1 = implied(lb, hb, S)
    try:
        r2 = implied(lb, hb, S, reweight(lb, hb))
    except Exception:
        r2 = None
    if r1 is not None:
        boot['unweighted'].append(r1)
    if r2 is not None:
        boot['reweighted'].append(r2)
rows = []
for tag in ['reweighted', 'unweighted']:
    bs = np.array(boot[tag])
    for j, g in enumerate(G):
        lo95, hi95 = np.percentile(bs[:, j], [2.5, 97.5])
        rows.append({'estimate': tag, 'use_group': {'D': 'daily use', 'R': 'some use', 'N': 'no use'}[g],
                     'share_of_all_none_records': float(est[tag][j]), 'ci95_low': float(lo95), 'ci95_high': float(hi95),
                     'bootstrap_samples': len(bs)})
out = pd.DataFrame(rows)
RESULTS.mkdir(parents=True, exist_ok=True)
out.to_csv(RESULTS / 'ma_reporting_change.csv', index=False)
print(out.to_string(index=False))
print('all-None records in the high window:', int((hi.utype == S).sum()), '| known-use records in the low window:', int(lo.grp.isin(G).sum()))
