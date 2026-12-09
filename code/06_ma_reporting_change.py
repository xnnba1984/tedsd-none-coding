"""Massachusetts 2021 coding change: implied use composition of all-None records (eMethods; Appendix A of the article).

Low window 2018 to 2020, high window 2021 to 2023; main population (stays of at least 31 days, all living situations).
Within each drug, the implied composition of all-None records in the high window is
    eps_g = [f_g,L - f_g,H + (o_L - o_H) * pi_g,L] / e_H,
where f_g is the share of all records in use group g, o the share of other records with unknown use, pi_g,L the
known-use composition of the low window, and e_H the share of all-None records in the high window. Drug-specific
estimates are combined in proportion to their numbers of all-None records. The reweighted estimate reweights the low
window to the covariate distribution of the high window with a logistic model for window membership.

Percentile 95% CIs come from bootstrap samples drawn within windows, with the weighting model refitted in each sample.
Version 1.1.0 draws 2,000 samples (version 1.0.0 drew 200). Each sample has its own random stream, derived from one
seed, so the results do not depend on the number of parallel jobs. Set TEDSD_BOOT to change the number of samples and
TEDSD_JOBS to run samples in parallel (default 1). Writes RESULTS/ma_reporting_change.csv.
"""
import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import COHORT, RESULTS

N_BOOT = int(os.environ.get('TEDSD_BOOT', '2000'))
N_JOBS = int(os.environ.get('TEDSD_JOBS', '1'))
SEED = 20261201
CHUNK = 50                   # bootstrap samples per parallel task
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


def boot_chunk(seeds, lo, hi):
    """Unweighted and reweighted estimates for the bootstrap samples with the given random streams."""
    warnings.filterwarnings('ignore')
    out = []
    for ss in seeds:
        rng = np.random.default_rng(ss)
        il = rng.integers(0, len(lo), len(lo))
        ih = rng.integers(0, len(hi), len(hi))
        lb, hb = lo.iloc[il].reset_index(drop=True), hi.iloc[ih].reset_index(drop=True)
        r1 = implied(lb, hb, S)
        try:
            r2 = implied(lb, hb, S, reweight(lb, hb))
        except Exception:
            r2 = None
        out.append((r1, r2))
    return out


def main():
    warnings.filterwarnings('ignore')
    z = pd.read_parquet(COHORT)
    z = z[z.LOS >= 31].copy()
    z['year'] = z.year.astype(int)
    keep = ['drug', 'grp', 'utype'] + COV
    ma = z[z.STFIPS == 25]
    lo = ma[ma.year.isin([2018, 2019, 2020])][keep].reset_index(drop=True)
    hi = ma[ma.year.isin([2021, 2022, 2023])][keep].reset_index(drop=True)
    est = {'unweighted': implied(lo, hi, S), 'reweighted': implied(lo, hi, S, reweight(lo, hi))}

    seeds = np.random.SeedSequence(SEED).spawn(N_BOOT)
    chunks = [seeds[i:i + CHUNK] for i in range(0, N_BOOT, CHUNK)]
    parts = Parallel(n_jobs=N_JOBS)(delayed(boot_chunk)(c, lo, hi) for c in chunks)
    draws = [r for part in parts for r in part]
    boot = {'unweighted': [r1 for r1, _ in draws if r1 is not None],
            'reweighted': [r2 for _, r2 in draws if r2 is not None]}

    rows = []
    for tag in ['reweighted', 'unweighted']:
        bs = np.array(boot[tag])
        for j, g in enumerate(G):
            lo95, hi95 = np.percentile(bs[:, j], [2.5, 97.5])
            rows.append({'estimate': tag, 'use_group': {'D': 'daily use', 'R': 'some use', 'N': 'no use'}[g],
                         'share_of_all_none_records': float(est[tag][j]), 'ci95_low': float(lo95),
                         'ci95_high': float(hi95), 'bootstrap_samples': len(bs)})
    out = pd.DataFrame(rows)
    RESULTS.mkdir(parents=True, exist_ok=True)
    out.to_csv(RESULTS / 'ma_reporting_change.csv', index=False)
    print(out.to_string(index=False))
    print('bootstrap samples drawn:', N_BOOT, '| usable unweighted:', len(boot['unweighted']),
          '| usable reweighted:', len(boot['reweighted']))
    print('all-None records in the high window:', int((hi.utype == S).sum()),
          '| known-use records in the low window:', int(lo.grp.isin(G).sum()))


if __name__ == '__main__':
    main()
