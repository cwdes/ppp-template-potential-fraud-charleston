#!/bin/bash
# ACS 2022 5-year total population (table B01003) for every geography, incl. ZCTAs (GEO_ID 860Z200US<zip>).
# Table-based summary file: no API key needed (the Census API now requires one). ~18 MB.
mkdir -p "$(dirname "$0")/../data/raw/census" && cd "$(dirname "$0")/../data/raw/census"
curl -s --retry 3 -O "https://www2.census.gov/programs-surveys/acs/summary_file/2022/table-based-SF/data/5YRData/acsdt5y2022-b01003.dat"
