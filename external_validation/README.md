# External validation and costing update (deposit v1.2.0, 20 December 2026)

This folder adds the analyses prepared for the IJPM submission: external construct
validity of the three-component supply composite against WHO physiotherapist
density, costing with the expanded WHO workforce series, rank intervals across
index specifications, and the structured search record.

## Run

From the repository root:

```
python external_validation/external_workforce_validation.py
```

It reads `inputs/` and `../data/gap_yearly_15.csv` and rewrites the CSV, JSON and
Markdown outputs listed below. The copy in this repository was rerun inside the
deposit and reproduced all seven output files byte for byte. Requires Python 3
with numpy, pandas and scipy. `structured_search.py` queries the live PubMed
(E-utilities) and Europe PMC (REST) endpoints and rewrites
`structured_search_log.json`; the log shipped here is the record of the
20 December 2026 run.

## Inputs (`inputs/`, retrieved 20 December 2026)

- WHO Global Health Observatory (GHO) API: `hwf21.json` (HWF_0021, physiotherapists,
  number); `GHED_CHEGDP_SHA2011.json` (current health expenditure, % of GDP);
  `GHED_GGHE-DGDP_SHA2011.json` (domestic general government health expenditure,
  % of GDP); `UHC_INDEX_REPORTED.json` (UHC service coverage index).
- World Bank API: `wb_pop.json` (SP.POP.TOTL, population); `wb_gdppc.json`
  (NY.GDP.PCAP.CD, GDP per capita, current US$).
- GBD 2023 exports: `IHME-GBD_2023_DATA-2a9ffd8c-1.csv` (stroke and other cause
  rates, both sexes, all ages) and `IHME-GBD_2023_DATA-570cf9eb-1.csv` (diabetes,
  cardiovascular disease, all non-communicable diseases).
- `08a_main_table.csv` - anchor-year Gap of the 15 economies (reproduces
  `manuscript Table 1`).

## Outputs

- `external_workforce_validation.py` - rebuilds the validation cross-sections,
  the within-country panel, Table S7, Table S9 and Table S10.
- `structured_search.py`, `structured_search_log.json` - PubMed (E-utilities) and
  Europe PMC (REST) queries, counts and recorded titles.
- `table_s7_workforce_costing.csv` - workforce requirement and budget rule for all
  15 economies (US$85,000 per physiotherapist-year; United States benchmark 71.5
  per 100,000; six economies report a 2023 density; Japan latest 2011).
- `table_s9_external_validation.csv` - 85-country 2023 cross-section listing.
- `table_s10_rank_intervals.csv` - rank ranges across 14 index specifications.
- `external_pt_cross_2023.csv`, `external_pt_panel_2010_2023.csv` - derived panels.
- `validation_results.json`, `validation_report.md` - summary statistics.

## Key results (for checking)

- 2023 cross-section, n = 85: Pearson r = 0.717, Spearman rho = 0.845; partial
  r = 0.372 (p = 4.6e-4) and partial rho = 0.571 controlling log GDP per capita.
- 2022 (n = 99): r = 0.710, rho = 0.819. 2020 (n = 95): r = 0.691, rho = 0.832.
- Panel 2010-2023, within-country demeaned: 1,109 country-years, 135 countries;
  r = 0.320, rho = 0.392.
- Indonesia: 188,853 additional physiotherapists; US$16.05 billion a year; 1.2% of
  2023 GDP; 1.2 percentage points of CHE; 7.3% of the 0.381 gap under the 0.0237
  slope.

## Note on the supply index

In the validation samples the supply index is rebuilt with the same three
components and equal weights, z-standardised within each validation sample. It is
therefore the same index specification, not the 15-country normalised values used
for the priority ranking.
