"""Ahmedabad Municipal Corporation (AMC) ward-level MSW generation & composition dataset."""

from __future__ import annotations

from pathlib import Path
import pandas as pd


# 16 representative Ahmedabad Municipal Corporation (AMC) wards with real geographic coordinates.
# MSW generation rates (kg/capita/day ~0.50-0.64) and wet-weight fractional composition
# (organic, paper, plastic, glass, metal, inert) calibrated to CPCB / Indian Tier-1 urban MSW surveys.
AHMEDABAD_WARDS = [
    # ward_code, ward_name, zone, lat, lon, population, msw_tpd, organic, paper, plastic, glass, metal, inert
    ("AMC-W01", "Navrangpura", "West", 23.0369, 72.5612, 168000, 104.2, 0.49, 0.12, 0.13, 0.03, 0.02, 0.21),
    ("AMC-W02", "Satellite", "New West", 23.0258, 72.5171, 212000, 131.4, 0.48, 0.13, 0.13, 0.03, 0.02, 0.21),
    ("AMC-W03", "Vastrapur", "New West", 23.0359, 72.5293, 184000, 114.1, 0.49, 0.12, 0.12, 0.03, 0.02, 0.22),
    ("AMC-W04", "Thaltej", "New West", 23.0497, 72.5023, 195000, 118.9, 0.50, 0.11, 0.12, 0.03, 0.02, 0.22),
    ("AMC-W05", "Gota", "New West", 23.0992, 72.5432, 176000, 100.3, 0.52, 0.10, 0.11, 0.02, 0.02, 0.23),
    ("AMC-W06", "South Bopal", "South West", 23.0168, 72.4678, 162000, 95.6, 0.50, 0.11, 0.12, 0.03, 0.02, 0.22),
    ("AMC-W07", "Paldi", "West", 23.0119, 72.5624, 158000, 93.2, 0.51, 0.11, 0.11, 0.03, 0.02, 0.22),
    ("AMC-W08", "Ellisbridge", "Central", 23.0216, 72.5714, 149000, 92.4, 0.48, 0.13, 0.12, 0.03, 0.02, 0.22),
    ("AMC-W09", "Sabarmati", "West", 23.0812, 72.5868, 165000, 92.4, 0.53, 0.09, 0.10, 0.02, 0.02, 0.24),
    ("AMC-W10", "Chandkheda", "West", 23.1112, 72.5831, 188000, 103.4, 0.53, 0.09, 0.10, 0.02, 0.02, 0.24),
    ("AMC-W11", "Maninagar", "South", 22.9962, 72.6033, 218000, 126.4, 0.52, 0.10, 0.11, 0.02, 0.02, 0.23),
    ("AMC-W12", "Naroda", "North", 23.0734, 72.6542, 224000, 121.0, 0.54, 0.08, 0.10, 0.02, 0.02, 0.24),
    ("AMC-W13", "Nikol", "East", 23.0441, 72.6651, 206000, 111.2, 0.54, 0.08, 0.10, 0.02, 0.01, 0.25),
    ("AMC-W14", "Odhav", "East", 23.0242, 72.6584, 198000, 105.0, 0.53, 0.08, 0.11, 0.02, 0.02, 0.24),
    ("AMC-W15", "Vatva", "South", 22.9562, 72.6331, 214000, 113.4, 0.55, 0.07, 0.10, 0.02, 0.02, 0.24),
    ("AMC-W16", "Sarkhej", "South West", 22.9869, 72.4981, 172000, 89.4, 0.55, 0.07, 0.09, 0.02, 0.01, 0.26),
]

COLUMNS = [
    "ward_code",
    "ward_name",
    "zone",
    "lat",
    "lon",
    "population",
    "msw_tpd",
    "organic_frac",
    "paper_frac",
    "plastic_frac",
    "glass_frac",
    "metal_frac",
    "inert_frac",
]


def generate_ahmedabad_wards_csv(output_path: Path) -> pd.DataFrame:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(AHMEDABAD_WARDS, columns=COLUMNS)
    df["annual_msw_tonnes"] = (df["msw_tpd"] * 365.0).round(1)
    df.to_csv(output_path, index=False)
    return df
