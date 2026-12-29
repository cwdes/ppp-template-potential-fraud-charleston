# Data

`raw/` is gitignored: the files are large and contain personal names. Everything in it is rebuilt by scripts.

| File | Rebuild with | Notes |
|---|---|---|
| `raw/ppp_scnc_240930.csv` | `scripts/pull_ppp.sh` (~25 min, streams ~5 GB) | Same release, every loan with project OR borrower state in SC/NC. 409,241 rows. Used for validation (most DOJ defendants live outside the focus counties) and statewide template baselines. |
| `raw/ppp_local_240930.csv` | derived by `scripts/pull_ppp.sh` | SBA PPP FOIA release 2024-09-30, filtered to project county ∈ {Charleston, Berkeley, Dorchester} SC + {Mecklenburg} NC. 72,859 rows. Source files are cp1252; output is UTF-8. Rebuild verified byte-identical 2026-10-08. |
| `raw/census/acsdt5y2022-b01003.dat` | `scripts/pull_census.sh` | ACS 2022 5-yr population by geography; ZCTA rows `860Z200US<zip>`. |
| `raw/irs_eo_bmf/` | see `scripts/pull_formation_dates.py` notes | IRS Exempt Org BMF, NC + SC. |
| `ledger.duckdb` | `.venv/bin/python scripts/build_db.py` | Merged DB: loans, flags, templates, answer key, parcels. Gitignored (names). |
| `raw/parcels_mecklenburg.csv` | `python3 scripts/pull_parcels.py mecklenburg` (~15 min) | Mecklenburg CAMA, one row per building. Assessor land use + residential units. Owner names not pulled. Columns: county, state, parcel_id, situs_address/city/zip, land_use_code/desc, units, category, units_parcel, n_addr_points, n_unit_addr_points, extra. |
| `raw/parcels_charleston.csv` | `python3 scripts/pull_parcels.py charleston` (~3 min) | Charleston County parcels + CAMA property class. `units` blank (not published). |
| `raw/parcels_berkeley.csv` | `python3 scripts/pull_parcels.py berkeley` (~5 min) | Berkeley County parcels. `land_use_code` is synthetic (`SF1-MF0-MH0-C0` = building counts); `units` = SF + MF + MH counts. |
| `raw/parcels_dorchester.csv` | `python3 scripts/pull_parcels.py dorchester` (~5 min) | Dorchester County parcels. `land_use_code` is synthetic (footprint impclass counts); category basis in `extra` (`basis=address+zoning (weak)` rows are inferences). `units` blank. |
