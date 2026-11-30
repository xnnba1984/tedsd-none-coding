"""Locations of inputs and outputs. Set TEDSD_DATA, TEDSD_WORK or TEDSD_RESULTS to use other folders."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get('TEDSD_DATA', ROOT / 'data'))
WORK = Path(os.environ.get('TEDSD_WORK', ROOT / 'work'))           # episode-level files built from the source data
RESULTS = Path(os.environ.get('TEDSD_RESULTS', ROOT / 'results'))  # aggregate results
MANIFEST = ROOT / 'data' / 'MANIFEST.csv'

TEDSD_DIR = DATA / 'teds_d'
NJ_DIR = DATA / 'nj_block_grant'
COHORT = WORK / 'teds_cohort_2015_2024.parquet'

# TEDS-D public-use data files, one per discharge year, as unpacked from the SAMHSA bundles.
# 2015 to 2017 come from the delimited bundles and 2021 from the Stata bundle (its CSV bundle stores labels, not codes).
TEDSD = {2015: 'tedsd_2015_puf.csv', 2016: 'tedsd_2016_puf.csv', 2017: 'tedsd_puf_2017.csv',
         2018: 'tedsd_puf_2018.csv', 2019: 'tedsd_puf_2019.csv', 2020: 'tedsd_puf_2020.csv',
         2021: 'tedsd_puf_2021_Stata.dta', 2022: 'tedsd_puf_2022.csv', 2023: 'tedsd_puf_2023.csv',
         2024: 'tedsd_puf_2024.csv'}

# New Jersey SUPTRS block grant implementation reports; Table 18 of FY 2024 to FY 2026 covers calendar years 2022 to 2024.
NJ_REPORTS = {'FY2026': 'SUPTRS-BG-FY-2026-Implementation-Report.pdf',
              'FY2025': 'SUPTRS-BG-FY-2025-Implementation-Report.pdf',
              'FY2024': 'SUPTRS-BG-FY-2024-Implementation-Report.pdf'}
