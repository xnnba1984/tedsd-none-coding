# Coding of no drug use at discharge: code and aggregate results

This repository reproduces the numbers, the Table, and the Figure of the research letter below from public source files. It also contains the aggregate results behind the article and its eMethods. Version 1.1.0 adds the figure of the full-length version of the article.

> Wang L, Brown JL, Sun D, Xi NM. Coding of no drug use at discharge from substance use treatment in public-use data and federal performance tables. medRxiv [Preprint]. 2026. doi:10.64898/2026.11.25.26368966

Archived releases on Zenodo: version 1.1.0, doi:10.5281/zenodo.25011909; version 1.0.0, doi:10.5281/zenodo.24667926. doi:10.5281/zenodo.24667925 always resolves to the latest version.

## Source data

The source files are public and are not redistributed here. Download them into `data/` as listed in `data/MANIFEST.csv`, which gives the download page and the SHA-256 checksum of each file. `code/01_check_inputs.py` compares your files with these checksums.

- **TEDS-D public-use files, discharge years 2015 to 2024**, from the Substance Abuse and Mental Health Services Administration (SAMHSA). Each year has its own page under https://www.samhsa.gov/data/data-we-collect/teds-treatment-episode-data-set/datafiles. Use the delimited data bundle for 2015 to 2017, the Stata data bundle for 2021, and the CSV data bundle for the other years. The 2021 CSV bundle stores value labels instead of numeric codes. Put the unpacked data files in `data/teds_d/`. SAMHSA limits the use of these files to research or statistical purposes. Users may not attempt to identify any person.
- **New Jersey SUPTRS block grant implementation reports, fiscal years 2024 to 2026**, from the New Jersey Division of Mental Health and Addiction Services. Table 18 of these reports gives drug abstinence at discharge for calendar years 2022 to 2024. Put the PDF files in `data/nj_block_grant/`.
- **State data crosswalks, 2020 and 2022**, from SAMHSA (https://www.samhsa.gov/data/data-we-collect/teds-treatment-episode-data-set/instructions). We read the crosswalks of the 8 jurisdictions with the most all-None records by hand. `docs/crosswalk_none_rules.csv` records how each of them maps "None" and unknown values.

## Running the analyses

The analyses used Python 3.12.7 with pandas 2.2.2, NumPy 1.26.4, scikit-learn 1.5.1, and pyarrow 16.1.0. The figures of the research letter were drawn with matplotlib 3.10.8 and the figure of the full-length article with matplotlib 3.9.2. `code/06_ma_reporting_change.py` also uses joblib, which is installed with scikit-learn. `code/04_nj_table18.py` also needs `pdftotext` from Poppler. Install the packages in `requirements.txt` and run

```
bash run_all.sh
```

The scripts write episode-level files to `work/`, which is not shared, and aggregate results to `results/`.

| Script | What it does |
|---|---|
| `01_check_inputs.py` | Compares the source files with the checksums in `data/MANIFEST.csv` |
| `02_build_cohort.py` | Builds the episode-level cohort for 2015 to 2024 and classifies use at discharge |
| `03_flow_counts.py` | Counts the discharges that remain after each main-population criterion |
| `04_nj_table18.py` | Extracts Table 18 from the New Jersey block grant reports |
| `05_analysis.py` | Computes rates and ranks by jurisdiction, the coding audit, the broader populations, the reconstruction of a national analysis, and the reproduction of Table 18 |
| `06_ma_reporting_change.py` | Estimates the share of no use among all-None records from the 2021 Massachusetts reporting change, with 2,000 bootstrap samples (set `TEDSD_JOBS` to run them in parallel) |
| `07_tables.py` | Builds the supporting tables |
| `08_figures.py` | Draws the article Figure and 2 supporting figures |
| `09_figure_two_conventions.py` | Draws the figure of the full-length article: rates with all-None records dropped or counted as no use in 51 jurisdictions, and by year in Massachusetts and New Jersey |

## Results

`results/` holds the output of `run_all.sh` for the source files listed in `data/MANIFEST.csv`. All results are aggregate.

| File | Content |
|---|---|
| `flow_counts_2018_2024.txt` | Main-population flow (eMethods) |
| `jurisdiction_rates_2018_2024.csv` | Rates of no use at discharge and ranks in 51 jurisdictions under 4 conventions for all-None records (Figure, panel A; Table) |
| `all_none_by_jurisdiction_2018_2024.csv` | All-None records by jurisdiction in the main population |
| `all_none_share_jurisdiction_year_2015_2024.csv` | Share of all-None records by jurisdiction and year |
| `ma_nj_trend_2015_2024.csv` | Massachusetts and New Jersey by year (Table) |
| `nj_ma_by_year_and_setting_2018_2024.csv` | New Jersey and Massachusetts by year and by discharge setting |
| `ma_reporting_change.csv` | Implied share of no use among all-None records after the 2021 Massachusetts change, with 95% CIs from 2,000 bootstrap samples (Table; eMethods) |
| `nj_table18_official.json` | Numbers reported in New Jersey's block grant Table 18 |
| `nj_table18_replication.csv` | Reproduction of Table 18 from the public-use files under 4 counting rules (Figure, panel B; eMethods) |
| `nj_table18_reconciliation_by_reason.csv` | Table 18 population by reason for discharge |
| `jurisdiction_rates_any_primary_any_stay.csv` | Broader population: any primary substance, any length of stay (eMethods) |
| `jurisdiction_rates_four_drugs_daily_any_stay.csv` | Broader population: the 4 drugs with daily use, any length of stay |
| `completed_treatment_2015_2019.csv` | Reconstruction of the sample of a national analysis of completed episodes |
| `summary.json` | Summary numbers cited in the article |
| `tables/` | Supporting tables |
| `figures/` | The article Figure, 2 supporting figures and the figure of the full-length article (`figure_two_conventions`) |

The main population (P1) comprises discharges from 2018 to 2024 of adults admitted with daily use of heroin, other opioids, methamphetamine, or cocaine as the primary substance who stayed at least 31 days and did not die in treatment. All-None records list "None" as the primary substance at discharge and no secondary or tertiary substance. The conventions for all-None records are F (dropped), S1 (counted as no use in Massachusetts and New Jersey, whose discharge forms and crosswalks indicate that "None" records report no use), A (as S1, with all records in the denominator), and Sall (counted as no use in every jurisdiction).

## Changes in version 1.1.0

- `06_ma_reporting_change.py` draws 2,000 bootstrap samples instead of 200. Each sample has its own random stream, so the results do not depend on the number of parallel jobs. The point estimates are unchanged. The 95% CI limits in `ma_reporting_change.csv` moved by at most 0.2 percentage points.
- `09_figure_two_conventions.py` and `results/figures/figure_two_conventions.pdf` and `.png` are new.
- The description of convention S1 follows the full-length article.

All other code and results are unchanged.

## License

The code is released under the MIT License (`LICENSE`). The aggregate results in `results/` and the documentation in `docs/` are released under the Creative Commons Attribution 4.0 International License (`LICENSE-results.md`).

## Citation

Please cite the article above and the version of this archive that you used (version 1.1.0: doi:10.5281/zenodo.25011909). `CITATION.cff` gives both.
