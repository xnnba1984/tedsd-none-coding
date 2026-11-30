"""Supporting tables built from the aggregate results. Writes CSV files to RESULTS/tables."""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import RESULTS

RD, TD = RESULTS, RESULTS / 'tables'
TD.mkdir(parents=True, exist_ok=True)
S = json.load(open(RD / 'summary.json'))
off = json.load(open(RD / 'nj_table18_official.json'))
rep = pd.read_csv(RD / 'nj_table18_replication.csv')
OFFKEY = {'Short-term residential': 'Short-term Residential(SR)', 'Long-term residential': 'Long-term Residential(LR)',
          'Intensive outpatient': 'Intensive Outpatient (IO)', 'Outpatient': 'Outpatient (OP)'}
# Discharges after exclusions in 2024, from the text of the FY 2026 report (not in the parsed table block)
AFTER24 = {'Short-term residential': 8575, 'Long-term residential': 5320, 'Outpatient': 14293, 'Intensive outpatient': 14333}


def pct(x, k=1):
    s = f'{100 * x:.{k}f}'
    return s.rstrip('0').rstrip('.') if '.' in s else s


# New Jersey block grant Table 18 compared with the public-use files, with accounting bounds
rows = []
for f, levels in off.items():
    for key, o in levels.items():
        lv = [k for k, v in OFFKEY.items() if v == key][0]
        y = int(o['CY'])
        n_o = o['after_exclusions'] if o['after_exclusions'] else AFTER24[lv]
        s_ = rep[(rep.year == y) & (rep.level == lv) & (rep.convention == 'S')].iloc[0]
        f_ = rep[(rep.year == y) & (rep.level == lv) & (rep.convention == 'F')].iloc[0]
        s2 = rep[(rep.year == y) & (rep.level == lv) & (rep.convention == 'S3')].iloc[0]
        n_p, a = int(s_.after_exclusions), int(s_.allnone)
        m = n_p - a
        extra = max(0, n_o - n_p)
        e_o, t_o = o['A_denominator'][0], o['A_abstinent_T1_T2'][1]
        lb_elig = max(0, e_o - (m + extra))
        lb_abst = max(0, t_o - (m + extra))
        rows.append({'year': y, 'level': lv, 'official_after_exclusions': n_o, 'official_eligible': e_o,
                     'official_users_T1': o['B_users_T1'], 'official_pct_abstinent_users': round(100 * o['B_abstinent_T2_among_users'][0] / o['B_users_T1'], 1),
                     'public_records': n_p, 'public_allnone': a,
                     'S3_eligible': int(s2.eligible), 'S3_users_T1': int(s2.users_T1), 'S3_pct_abstinent_users': s2.pct_T2_users,
                     'S3_minus_official_pp': round(s2.pct_T2_users - 100 * o['B_abstinent_T2_among_users'][0] / o['B_users_T1'], 1),
                     'S_eligible': int(s_.eligible), 'S_users_T1': int(s_.users_T1), 'S_pct_abstinent_users': s_.pct_T2_users,
                     'F_eligible': int(f_.eligible), 'F_users_T1': int(f_.users_T1), 'F_pct_abstinent_users': f_.pct_T2_users,
                     'lower_bound_allnone_in_official_denominator': lb_elig, 'lower_bound_allnone_counted_abstinent': lb_abst,
                     'lower_bound_share_of_allnone_counted_abstinent': round(lb_abst / a, 3)})
pd.DataFrame(rows).sort_values(['year', 'level']).to_csv(TD / 'nj_block_grant_vs_public_files.csv', index=False)

# Rates and ranks of no use at discharge in 51 jurisdictions, main population
R = pd.read_csv(RD / 'jurisdiction_rates_2018_2024.csv')
E1 = pd.DataFrame({'Jurisdiction': R.state, 'Records': R.n, 'Known use group': R.known, 'All-None records': R.allnone})
for c, lab in [('F', 'Dropped'), ('S1', 'Documented rule'), ('A', 'All records'), ('Sall', 'All-None as no use everywhere')]:
    E1[f'{lab}, % (95% CI)'] = [f'{pct(r)} ({pct(l)}–{pct(h)})' for r, l, h in zip(R[f'{c}_rate'], R[f'{c}_lo'], R[f'{c}_hi'])]
    E1[f'{lab}, rank'] = R[f'{c}_rank']
E1.sort_values('Dropped, rank').to_csv(TD / 'jurisdiction_rates_and_ranks.csv', index=False)

# Broader populations
r3 = []
for nm, lab in [('any_primary_any_stay', 'Any primary substance used at admission, any length of stay'),
                ('four_drugs_daily_any_stay', 'Four drugs, daily use, any length of stay')]:
    a7 = S['broader_populations'][nm]
    for st in ('NJ', 'MA'):
        x = a7[st]
        r3.append({'Population': lab, 'Records': a7['records'], 'All-None records': a7['allnone'],
                   'MA and NJ share of all-None': a7['MA_NJ_share_of_allnone'], 'Jurisdictions': a7['states'], 'State': st,
                   'Dropped, %': pct(x['F_rate']), 'Dropped, rank': x['F_rank'], 'Documented rule, %': pct(x['S1_rate']),
                   'Documented rule, rank': x['S1_rank'], 'All records, %': pct(x['A_rate']), 'All records, rank': x['A_rank']})
pd.DataFrame(r3).to_csv(TD / 'broader_populations.csv', index=False)

# Coding of "None" in the public-use files, 2018 to 2024
r5 = []
for y, a in S['coding_audit'].items():
    v = {str(int(float(k))): n for k, n in a['FREQ1_D_values_when_none'].items()}
    r5.append({'Year': y, 'Discharge records': a['records'], 'Primary discharge substance None': a['SUB1_D_none'],
               'Of these, frequency coded -9': v.get('-9', 0), 'All-None records': a['allnone'],
               'Primary discharge substance missing (-9)': a['SUB1_D_missing']})
pd.DataFrame(r5).to_csv(TD / 'public_file_coding_audit.csv', index=False)
print('tables written to', TD)
