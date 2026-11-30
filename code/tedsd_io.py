"""Read one discharge year of the TEDS-D public-use files."""
import pandas as pd

from config import TEDSD, TEDSD_DIR


def read_tedsd(year, cols):
    """Return (data frame, path) with the columns in `cols` that exist in the file for `year`.

    Values are the numeric codes of the codebook. The 2021 CSV bundle stores value labels instead of codes,
    so 2021 is read from the Stata bundle without converting categories.
    """
    path = TEDSD_DIR / TEDSD[year]
    if path.suffix == '.dta':
        with pd.io.stata.StataReader(path, convert_categoricals=False) as reader:
            d = reader.read()
        return d[[c for c in d.columns if c in cols]], path
    with open(path) as fh:
        line = fh.readline()
    sep = '\t' if line.count('\t') > line.count(',') else ','
    return pd.read_csv(path, sep=sep, usecols=lambda c: c in cols, low_memory=False), path
