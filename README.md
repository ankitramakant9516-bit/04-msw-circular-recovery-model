# Municipal Solid Waste (MSW) Circular Recovery & IPCC Methane-Abatement Model

Ward-level municipal waste composition, material-recovery mass balance, and IPCC 2006 methane-abatement model calibrated to Indian Tier-1 urban waste streams across 16 Ahmedabad Municipal Corporation (AMC) wards.

## Engineering Scope

- **Ahmedabad 16-Ward Geo-Referenced Inventory (`src/ward_data.py`, `data/ahmedabad_wards_msw.csv`)**: Models 16 representative AMC wards across Central, North, South, East, West, New West, and South West zones (`1,712.3 TPD` / `624,990 tonnes/yr`) with real geographic coordinates and six-fraction wet-weight composition (organic `48–55%`, paper `7–13%`, plastic `9–13%`, glass `2–3%`, metal `1–2%`, inert/dust `21–26%`).
- **IPCC 2006 Volume 5 Methane Engine (`src/ipcc_waste.py`)**:
  - Implements both **Tier-1 Default Steady-State Methane Potential** (`DOC_organic = 0.15`, `DOC_paper = 0.40`, `DOCf = 0.50`, `F = 0.50`, `CH4/C = 16/12`, IPCC AR6 biogenic `GWP100 = 27.0`) and **Tier-2 First-Order Decay (FOD)** 20-year continuous deposition curves (`k_organic = 0.185 yr^-1`, `k_paper = 0.060 yr^-1`).
  - Benchmarks three waste management pathways:
    1. **Baseline — Deep Unmanaged Open Dump (BAU)**: Representative of legacy deep dumpsites (`MCF = 0.80`, `R = 0%`, `OX = 0%`, informal picking only).
    2. **Sanitary Landfill + Active LFG Capture**: Engineered anaerobic cells (`MCF = 1.00`, `R = 65%` LFG capture, `OX = 10%` soil cover).
    3. **Circular Recovery (Composting/Biomethanation + MRF + RDF/WtE)**: `78%` source-segregated organic diversion (including IPCC Ch. 4 biological treatment fugitive CH4 factor of `0.002 tCH4/t`), high-capture dry MRF sorting, cement-kiln RDF co-processing, and C&D inert aggregate recovery.
- **Interactive Geo-Spatial Planner (`app.py`)**: Streamlit + Plotly dashboard with interactive diversion/MRF/LFG/carbon-price sliders, 20-year FOD trajectories, circular mass-balance breakdown, and an Ahmedabad ward-level OpenStreetMap scatter map.

## Data Transparency

IPCC 2006 DOC, MCF, decay constants (`k`), oxidation factors, and AR6 GWP100 follow published IPCC guidelines. Ward coordinates correspond to real Ahmedabad Municipal Corporation wards; ward-level daily tonnages, six-fraction waste splits, and Indian secondary MRF/RDF/compost realization benchmarks are **calibrated urban-waste engineering profiles** grounded in CPCB and Swachh Survekshan Tier-1 city statistics.

## Computed Abatement & Recovery Results (`python main.py`)

Evaluated across 16 Ahmedabad wards (`1,712.3 TPD`, `624,990 tonnes/yr`) at a voluntary/compliance carbon realization of `INR 1,100 / tCO2e`.

| Management Pathway | Landfill Diversion (%) | Annual Net CH4 (tCO2e/yr) | Annual Avoided (tCO2e/yr) | Methane Abatement (%) | 20-Yr FOD Cumulative (tCO2e) | Carbon Credit Rev (INR Cr/yr) | Material Sales Rev (INR Cr/yr) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline: Deep Unmanaged Open Dump (BAU) | 6.04 | 489,514.0 | 0.0 | 0.00 | 6,419,135.5 | 0.00 | 32.45 |
| Sanitary Landfill + Active LFG Capture | 17.33 | 170,005.0 | 319,509.0 | 65.27 | 2,266,198.0 | 35.15 | 55.72 |
| Circular: Compost/Biomethanation + MRF + RDF | 70.14 | 65,439.9 | 424,074.1 | 86.63 | 974,925.7 | 46.65 | 152.90 |

- **Circular Mass Recovery**: Diverts `438,363 tonnes/yr` (`70.14%`) from landfill, generating **`INR 199.55 Cr/yr`** combined circular revenue (`INR 46.65 Cr/yr` carbon credits + `INR 152.90 Cr/yr` compost/MRF recyclables/RDF/C&D sales).
- **Top Abatement Ward**: `Satellite` (New West Zone) avoids `34,436.0 tCO2e/yr` at `71.1%` landfill diversion.

### Repository Structure

```text
04-msw-circular-recovery-model/
|-- data/
|   `-- ahmedabad_wards_msw.csv           # 16 geo-referenced AMC wards & waste splits
|-- src/
|   |-- ward_data.py                      # Ward inventory builder
|   `-- ipcc_waste.py                     # IPCC 2006 Default + FOD model & chart export
|-- outputs/
|   |-- pathway_comparison.csv
|   |-- ward_recovery_summary.csv
|   |-- fod_methane_20yr_curve.csv
|   `-- msw_abatement_analysis.png
|-- tests/
|   `-- test_msw_model.py
|-- main.py
|-- app.py
|-- pytest.ini
`-- requirements.txt
```

## Quickstart

```bash
pip install -r requirements.txt
python main.py
pytest -q
streamlit run app.py
```

## Author

Ankit Prajapati (`ankitramakant9516-bit`) — M.Tech Sustainable Energy Engineering, IIT Kanpur.
