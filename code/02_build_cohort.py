"""Build the episode-level cohort from the TEDS-D public-use files, discharge years 2015 to 2024.

Records kept: adults (AGE >= 3) whose primary substance at admission was cocaine, heroin, other opioids, or
methamphetamine (SUB1 in 3, 5, 7, 10), with daily use at admission (FREQ1 == 3), a discharge other than death
(REASON != 6), and a stay of at least 15 days (the analyses use stays of at least 31 days).

Use at discharge is classified for the admission primary substance: D daily use, R some use, N no use, U unknown.
Unknown records get a subtype. All-None records (subtype explicit_none) list "None" as the primary discharge
substance and no real substance in any discharge substance field.
Writes WORK/teds_cohort_2015_2024.parquet. This file holds episode-level records and is not shared.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import COHORT, TEDSD
from tedsd_io import read_tedsd

WANT = ['CASEID', 'DISYR', 'STFIPS', 'AGE', 'GENDER', 'SEX', 'RACE', 'ETHNIC', 'SERVICES', 'SERVICES_D', 'REASON', 'LOS',
        'LIVARAG', 'LIVARAG_D', 'EMPLOY', 'EMPLOY_D', 'ARRESTS', 'ARRESTS_D', 'METHUSE', 'PSYPROB', 'PSOURCE', 'NOPRIOR',
        'IDU', 'DETCRIM', 'FREQ_ATND_SELF_HELP', 'FREQ_ATND_SELF_HELP_D'] + \
       [f'{v}{k}{s}' for v in ['SUB', 'FREQ'] for k in [1, 2, 3] for s in ['', '_D']]
DRUG = {3: 'cocaine', 5: 'heroin', 7: 'other_opioid', 10: 'methamphetamine'}

frames = []
for y in sorted(TEDSD):
    df, _ = read_tedsd(y, WANT)
    d = df[df.AGE.ge(3)]
    d = d[d.SUB1.isin(list(DRUG))]
    d = d[d.FREQ1.eq(3)]
    d = d[d.REASON.ne(6)]
    d = d[d.LOS.ge(15)].copy()
    T = d[['SUB1_D', 'SUB2_D', 'SUB3_D']].to_numpy()
    G = d[['FREQ1_D', 'FREQ2_D', 'FREQ3_D']].to_numpy()
    prim = d.SUB1.to_numpy()
    match = T == prim[:, None]
    gmin = np.where(match, G, 99).min(1)
    gmax = np.where(match, G, -99).max(1)
    valid = match.any(1) & (gmin == gmax) & (gmin >= 1) & (gmin <= 3)
    grp = np.where(valid, np.select([gmin == 3, gmin == 2, gmin == 1], ['D', 'R', 'N'], 'U'), 'U')
    sub1d = d.SUB1_D.to_numpy()
    anyvalid = ((T >= 2) & (T <= 19)).any(1)       # any real substance recorded at discharge
    freqbad = match.any(1) & ~valid                 # primary recorded at discharge, frequency invalid or inconsistent
    unmatched = (~match.any(1)) & anyvalid          # substances recorded, none matches the primary
    allnone = (~anyvalid) & (sub1d == 1)            # all-None record
    missing = (~anyvalid) & (sub1d != 1)            # primary discharge substance missing and no real substance
    utype = np.select([valid, freqbad, unmatched, allnone, missing],
                      ['known', 'freq_invalid', 'unmatched', 'explicit_none', 'sub_missing'], 'other')
    other = np.zeros(len(d), bool)                  # other drug use at discharge (some or daily), excluding the primary
    for k in range(3):
        sk, fk = T[:, k], G[:, k]
        other |= (sk >= 3) & (sk <= 19) & (sk != prim) & np.isin(fk, [2, 3])
    alc = np.zeros(len(d), bool)
    for k in range(3):
        alc |= (T[:, k] == 2) & np.isin(G[:, k], [2, 3])
    d['grp'] = grp
    d['utype'] = utype
    d['other_drug_d'] = other
    d['alcohol_d'] = alc
    d['year'] = y
    d['drug'] = d.SUB1.map(DRUG)
    sexv = d['SEX'] if 'SEX' in d.columns else d.get('GENDER')
    if 'GENDER' in d.columns and 'SEX' in d.columns:
        sexv = d['SEX'].where(d['SEX'].isin([1, 2]), d['GENDER'])
    d['sex'] = pd.Series(sexv, index=d.index).map({1: 'male', 2: 'female'}).fillna('unknown')
    frames.append(d.drop(columns=[c for c in ['GENDER', 'SEX'] if c in d.columns]))
    print(y, 'records', len(df), 'kept', len(d), flush=True)

z = pd.concat(frames, ignore_index=True)
z['raceeth'] = np.select([z.ETHNIC.isin([1, 2, 3, 5]), z.ETHNIC.eq(4) & z.RACE.eq(5), z.ETHNIC.eq(4) & z.RACE.eq(4)],
                         ['hispanic', 'nh_white', 'nh_black'], 'other_unknown')
z['agegrp'] = np.select([z.AGE.le(5), z.AGE.le(8)], ['18-29', '30-44'], '45+')
z['service'] = np.select([z.SERVICES.isin([1, 2, 8]), z.SERVICES.isin([3, 4, 5]), z.SERVICES.isin([6, 7])],
                         ['detox', 'residential', 'outpatient'], 'unknown')
z['period'] = pd.cut(z.year, [2014, 2017, 2019, 2022, 2024],
                     labels=['2015-2017', '2018-2019', '2020-2022', '2023-2024']).astype(str)
COHORT.parent.mkdir(parents=True, exist_ok=True)
z.to_parquet(COHORT, index=False)
print('cohort rows', len(z), '->', COHORT)
