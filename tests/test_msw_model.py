"""Verification suite for Ahmedabad MSW circular recovery and IPCC 2006 methane model."""

from __future__ import annotations

from pathlib import Path
import pytest

from src.ward_data import generate_ahmedabad_wards_csv
from src.ipcc_waste import (
    CH4_TO_C_RATIO,
    DEFAULT_PATHWAYS,
    IPCC_DOCF,
    IPCC_F_CH4,
    compare_all_pathways,
    compute_ipcc_default_ch4_tonnes,
    compute_waste_doc,
)


def test_ward_composition_and_coordinates(tmp_path: Path) -> None:
    df = generate_ahmedabad_wards_csv(tmp_path / "wards.csv")
    assert len(df) == 16
    frac_cols = ["organic_frac", "paper_frac", "plastic_frac", "glass_frac", "metal_frac", "inert_frac"]
    row_sums = df[frac_cols].sum(axis=1)
    assert all(pytest.approx(1.0, abs=1e-6) == s for s in row_sums)
    # Ahmedabad bounding box sanity check.
    assert df["lat"].between(22.90, 23.20).all()
    assert df["lon"].between(72.40, 72.75).all()


def test_ipcc_2006_methane_equation_exact() -> None:
    doc = compute_waste_doc(organic_frac=0.50, paper_frac=0.10)
    assert doc == pytest.approx(0.50 * 0.15 + 0.10 * 0.40, abs=1e-9)

    # 1,000 t organic + 200 t paper at MCF=0.80, R=0, OX=0 -> DDOCm = (150 + 80)*0.5*0.8 = 92 t C.
    expected_ch4 = 92.0 * IPCC_F_CH4 * CH4_TO_C_RATIO
    actual_ch4 = compute_ipcc_default_ch4_tonnes(1000.0, 200.0, mcf=0.80, lfg_capture_eff=0.0, oxidation_factor=0.0)
    assert actual_ch4 == pytest.approx(expected_ch4, rel=1e-6)

    # Verify oxidation and LFG recovery attenuate methane multiplicatively.
    with_capture = compute_ipcc_default_ch4_tonnes(1000.0, 200.0, mcf=0.80, lfg_capture_eff=0.60, oxidation_factor=0.10)
    assert with_capture == pytest.approx(expected_ch4 * 0.40 * 0.90, rel=1e-6)


def test_pathway_hierarchy_and_mass_conservation(tmp_path: Path) -> None:
    wards = generate_ahmedabad_wards_csv(tmp_path / "wards.csv")
    summary, circ_wards, fod = compare_all_pathways(wards, carbon_price_inr_per_tco2e=1100.0)

    by_id = summary.set_index("pathway_id")
    assert by_id.loc["circular_recovery", "annual_net_tco2e"] < by_id.loc["sanitary_landfill_lfg", "annual_net_tco2e"]
    assert by_id.loc["sanitary_landfill_lfg", "annual_net_tco2e"] < by_id.loc["baseline_open_dump", "annual_net_tco2e"]
    assert by_id.loc["circular_recovery", "landfill_diversion_pct"] > 65.0
    assert by_id.loc["circular_recovery", "carbon_credit_revenue_inr_cr"] > 0.0

    # Mass conservation across every ward under circular recovery.
    reconstructed = (
        circ_wards["organic_compost_biogas_t"]
        + circ_wards["mrf_recyclables_t"]
        + circ_wards["rdf_wte_t"]
        + circ_wards["inert_recovered_t"]
        + circ_wards["residual_landfill_t"]
    )
    assert (reconstructed - circ_wards["annual_msw_tonnes"]).abs().max() < 1.0

    # FOD 20-year output has 20 annual steps per pathway and grows monotonically under steady deposition.
    assert len(fod) == 20 * len(DEFAULT_PATHWAYS)
    base_fod = fod[fod["pathway_id"] == "baseline_open_dump"].sort_values("year")
    assert base_fod["annual_tco2e"].is_monotonic_increasing
