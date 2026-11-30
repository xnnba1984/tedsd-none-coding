"""Discharges remaining after each main-population criterion, 2018 to 2024 (eMethods). Aggregate counts only.
Writes RESULTS/flow_counts_2018_2024.txt."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import COHORT, RESULTS
from tedsd_io import read_tedsd

COLS = ['AGE', 'SUB1', 'FREQ1', 'REASON', 'LOS']
lines = ['Main-population flow, TEDS-D discharges 2018 to 2024',
         'year  all  adult(AGE>=3)  drug4(SUB1 in 3,5,7,10)  daily(FREQ1==3)  not_death(REASON!=6)  LOS>=31']
tot = dict(all=0, adult=0, drug4=0, daily=0, alive=0, los31=0)
for y in range(2018, 2025):
    d, _ = read_tedsd(y, COLS)
    a = d[d.AGE >= 3]
    b = a[a.SUB1.isin([3, 5, 7, 10])]
    c = b[b.FREQ1 == 3]
    e = c[c.REASON != 6]
    f = e[e.LOS >= 31]
    for k, v in zip(tot, (d, a, b, c, e, f)):
        tot[k] += len(v)
    lines.append(f'{y} {len(d)} {len(a)} {len(b)} {len(c)} {len(e)} {len(f)}')
    print(lines[-1], flush=True)
lines.append('TOTAL ' + ' '.join(str(v) for v in tot.values()))
coh = pd.read_parquet(COHORT, columns=['year', 'LOS'])
n = int((coh.year.between(2018, 2024) & (coh.LOS >= 31)).sum())
lines.append(f'Check: cohort 2018-2024 with LOS>=31 = {n} ({"matches" if n == tot["los31"] else "DOES NOT MATCH"}).')
RESULTS.mkdir(parents=True, exist_ok=True)
(RESULTS / 'flow_counts_2018_2024.txt').write_text('\n'.join(lines) + '\n')
print('\n'.join(lines[-2:]))
