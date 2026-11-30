"""Extract Table 18 (treatment performance measure: change in abstinence, drug use) from New Jersey's SUPTRS block
grant implementation reports. Converts each PDF with `pdftotext -layout` (Poppler) and parses the state-reported
numbers. Writes RESULTS/nj_table18_official.json."""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import NJ_DIR, NJ_REPORTS, RESULTS, WORK


def nums(s):
    return [int(x.replace(',', '')) for x in re.findall(r'\b\d{1,3}(?:,\d{3})+\b|\b\d+\b', s)]


def parse(text):
    i = text.find('Table 18 - Treatment Performance Measure')
    j = text.find('Table 19', i + 10)
    seg = text[i:j if j > 0 else None]
    # split by level-of-care headings such as "Short-term Residential(SR)"
    parts = re.split(r'\n\s*([A-Z][A-Za-z\- /]+?\((?:SR|LR|OP|IO|[A-Z]{2,3})\))\s*\n', seg)
    res = {}
    for k in range(1, len(parts) - 1, 2):
        name, body = parts[k].strip(), parts[k + 1]

        def grab(label, n=2):
            m = re.search(re.escape(label) + r'[^\n]*\n(?:[^\n]*\n){0,3}', body)
            return nums(m.group(0).split(label)[-1])[:n] if m else None

        a_num = grab('Number of clients abstinent from drugs [numerator]')
        a_den = grab('All clients with non-missing values on at least one substance/frequency of use [denominator]')
        b_num = grab('Number of clients abstinent from drugs at discharge among clients using drugs at admission [numerator]', 1)
        b_den = re.search(r'Number of clients using drugs at admission[^\n]*\n\s*([\d,]+)', body)
        linked = re.search(r'discharges linked to an admission:\s*\n\s*([\d,]+)', body)
        after = re.search(r'incarcerated\):\s*\n\s*([\d,]+)', body)
        elig = re.search(r'eligible for this calculation \(non-missing values\):\s*\n\s*([\d,]+)', body)
        cy = re.search(r'Number of CY (\d{4}) discharges submitted', body)
        res[name] = {'CY': cy.group(1) if cy else None, 'A_abstinent_T1_T2': a_num, 'A_denominator': a_den,
                     'B_abstinent_T2_among_users': b_num, 'B_users_T1': int(b_den.group(1).replace(',', '')) if b_den else None,
                     'linked': int(linked.group(1).replace(',', '')) if linked else None,
                     'after_exclusions': int(after.group(1).replace(',', '')) if after else None,
                     'eligible_nonmissing': int(elig.group(1).replace(',', '')) if elig else None}
    return res


out = {}
(WORK / 'nj_text').mkdir(parents=True, exist_ok=True)
for fy, name in NJ_REPORTS.items():
    txt = WORK / 'nj_text' / f'{fy}.txt'
    subprocess.run(['pdftotext', '-layout', str(NJ_DIR / name), str(txt)], check=True)
    out[fy] = parse(txt.read_text(encoding='utf-8', errors='ignore'))
RESULTS.mkdir(parents=True, exist_ok=True)
(RESULTS / 'nj_table18_official.json').write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
