"""IPCC 2006 MSW methane-abatement (Default + FOD) and circular material recovery model."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# IPCC 2006 Vol. 5 Ch. 2 Table 2.4 default Degradable Organic Carbon (wet-weight basis).
IPCC_DOC_BY_FRACTION: dict[str, float] = {
    "organic": 0.15,
    "paper": 0.40,
    "plastic": 0.00,
    "glass": 0.00,
    "metal": 0.00,
    "inert": 0.00,
}

# IPCC 2006 Vol. 5 Table 3.3 tropical dry/moist decay constants k (yr^-1).
IPCC_FOD_K: dict[str, float] = {
    "organic": 0.185,
    "paper": 0.060,
}

# Physical constants: IPCC AR6 GWP100 for biogenic/waste CH4 = 27.0; molecular ratio CH4/C = 16/12.
GWP100_CH4_BIOGENIC = 27.0
CH4_TO_C_RATIO = 16.0 / 12.0
IPCC_DOCF = 0.50
IPCC_F_CH4 = 0.50

# Secondary market realization benchmarks in Indian urban MRF / compost / cement-kiln RDF markets (INR / tonne).
MATERIAL_REVENUE_INR_PER_T: dict[str, float] = {
    "compost_biogas_product": 2200.0,
    "mrf_paper": 8500.0,
    "mrf_plastic": 14500.0,
    "mrf_glass": 2800.0,
    "mrf_metal": 36000.0,
    "rdf_cement_coprocessing": 1600.0,
    "inert_cd_aggregate": 450.0,
}


@dataclass(frozen=True)
class WastePathway:
    pathway_id: str
    name: str
    mcf: float
    lfg_capture_eff: float
    oxidation_factor: float
    organic_diversion_eff: float
    mrf_paper_eff: float
    mrf_plastic_eff: float
    mrf_glass_eff: float
    mrf_metal_eff: float
    rdf_reject_capture_eff: float
    inert_recovery_eff: float
    # IPCC 2006 Vol. 5 Ch. 4 biological treatment fugitive CH4 factor (tCH4 / t wet organic treated).
    bio_treatment_fugitive_tch4_per_t: float = 0.002


DEFAULT_PATHWAYS: dict[str, WastePathway] = {
    "baseline_open_dump": WastePathway(
        pathway_id="baseline_open_dump",
        name="Baseline: Deep Unmanaged Open Dump (BAU)",
        # Deep unmanaged dumpsite (>=5m, representative of Pirana legacy mound): IPCC MCF = 0.80, OX = 0.0.
        mcf=0.80,
        lfg_capture_eff=0.00,
        oxidation_factor=0.00,
        organic_diversion_eff=0.05,
        mrf_paper_eff=0.12,
        mrf_plastic_eff=0.14,
        mrf_glass_eff=0.10,
        mrf_metal_eff=0.25,
        rdf_reject_capture_eff=0.00,
        inert_recovery_eff=0.00,
    ),
    "sanitary_landfill_lfg": WastePathway(
        pathway_id="sanitary_landfill_lfg",
        name="Sanitary Landfill + Active LFG Capture",
        mcf=1.00,
        lfg_capture_eff=0.65,
        oxidation_factor=0.10,
        organic_diversion_eff=0.15,
        mrf_paper_eff=0.20,
        mrf_plastic_eff=0.22,
        mrf_glass_eff=0.18,
        mrf_metal_eff=0.40,
        rdf_reject_capture_eff=0.10,
        inert_recovery_eff=0.10,
    ),
    "circular_recovery": WastePathway(
        pathway_id="circular_recovery",
        name="Circular: Compost/Biomethanation + MRF + RDF",
        mcf=1.00,
        lfg_capture_eff=0.55,
        oxidation_factor=0.10,
        organic_diversion_eff=0.78,
        mrf_paper_eff=0.68,
        mrf_plastic_eff=0.55,
        mrf_glass_eff=0.70,
        mrf_metal_eff=0.85,
        rdf_reject_capture_eff=0.55,
        inert_recovery_eff=0.40,
    ),
}


def compute_waste_doc(organic_frac: float, paper_frac: float) -> float:
    """Weighted wet-basis Degradable Organic Carbon (DOC) per IPCC 2006 Table 2.4."""
    return organic_frac * IPCC_DOC_BY_FRACTION["organic"] + paper_frac * IPCC_DOC_BY_FRACTION["paper"]


def compute_ipcc_default_ch4_tonnes(
    organic_landfilled_t: float,
    paper_landfilled_t: float,
    mcf: float,
    lfg_capture_eff: float,
    oxidation_factor: float,
) -> float:
    """
    IPCC 2006 Tier-1 steady-state methane potential emitted per annual cohort deposited:
      DDOCm = (W_org * DOC_org + W_paper * DOC_paper) * DOCf * MCF
      CH4_net = DDOCm * F * (16/12) * (1 - R) * (1 - OX)
    """
    ddocm = (
        organic_landfilled_t * IPCC_DOC_BY_FRACTION["organic"]
        + paper_landfilled_t * IPCC_DOC_BY_FRACTION["paper"]
    ) * IPCC_DOCF * mcf
    ch4_generated = ddocm * IPCC_F_CH4 * CH4_TO_C_RATIO
    return ch4_generated * (1.0 - lfg_capture_eff) * (1.0 - oxidation_factor)


def evaluate_ward_pathway(
    wards_df: pd.DataFrame,
    pathway: WastePathway,
    carbon_price_inr_per_tco2e: float = 1100.0,
) -> pd.DataFrame:
    """Evaluate mass recovery, landfill diversion, and IPCC methane emissions per ward."""
    rows = []
    for _, w in wards_df.iterrows():
        total_t = float(w["annual_msw_tonnes"])
        w_org = total_t * float(w["organic_frac"])
        w_pap = total_t * float(w["paper_frac"])
        w_pla = total_t * float(w["plastic_frac"])
        w_gla = total_t * float(w["glass_frac"])
        w_met = total_t * float(w["metal_frac"])
        w_ine = total_t * float(w["inert_frac"])

        org_diverted = w_org * pathway.organic_diversion_eff
        org_landfilled = w_org - org_diverted

        mrf_pap = w_pap * pathway.mrf_paper_eff
        mrf_pla = w_pla * pathway.mrf_plastic_eff
        mrf_gla = w_gla * pathway.mrf_glass_eff
        mrf_met = w_met * pathway.mrf_metal_eff

        rem_pap = w_pap - mrf_pap
        rem_pla = w_pla - mrf_pla
        rdf_pap = rem_pap * pathway.rdf_reject_capture_eff
        rdf_pla = rem_pla * pathway.rdf_reject_capture_eff
        rdf_total = rdf_pap + rdf_pla

        pap_landfilled = rem_pap - rdf_pap
        pla_landfilled = rem_pla - rdf_pla
        gla_landfilled = w_gla - mrf_gla
        met_landfilled = w_met - mrf_met

        ine_recovered = w_ine * pathway.inert_recovery_eff
        ine_landfilled = w_ine - ine_recovered

        total_landfilled = org_landfilled + pap_landfilled + pla_landfilled + gla_landfilled + met_landfilled + ine_landfilled
        total_diverted = total_t - total_landfilled
        diversion_pct = (total_diverted / total_t) * 100.0

        landfill_ch4_t = compute_ipcc_default_ch4_tonnes(
            organic_landfilled_t=org_landfilled,
            paper_landfilled_t=pap_landfilled,
            mcf=pathway.mcf,
            lfg_capture_eff=pathway.lfg_capture_eff,
            oxidation_factor=pathway.oxidation_factor,
        )
        bio_fugitive_ch4_t = org_diverted * pathway.bio_treatment_fugitive_tch4_per_t
        total_ch4_t = landfill_ch4_t + bio_fugitive_ch4_t
        total_tco2e = total_ch4_t * GWP100_CH4_BIOGENIC

        # Compost output mass ~28% of wet organic input; priced in INR Cr.
        material_rev_inr = (
            (org_diverted * 0.28) * MATERIAL_REVENUE_INR_PER_T["compost_biogas_product"]
            + mrf_pap * MATERIAL_REVENUE_INR_PER_T["mrf_paper"]
            + mrf_pla * MATERIAL_REVENUE_INR_PER_T["mrf_plastic"]
            + mrf_gla * MATERIAL_REVENUE_INR_PER_T["mrf_glass"]
            + mrf_met * MATERIAL_REVENUE_INR_PER_T["mrf_metal"]
            + rdf_total * MATERIAL_REVENUE_INR_PER_T["rdf_cement_coprocessing"]
            + ine_recovered * MATERIAL_REVENUE_INR_PER_T["inert_cd_aggregate"]
        )

        rows.append(
            {
                "pathway_id": pathway.pathway_id,
                "ward_code": w["ward_code"],
                "ward_name": w["ward_name"],
                "zone": w["zone"],
                "lat": w["lat"],
                "lon": w["lon"],
                "annual_msw_tonnes": round(total_t, 1),
                "organic_compost_biogas_t": round(org_diverted, 1),
                "mrf_recyclables_t": round(mrf_pap + mrf_pla + mrf_gla + mrf_met, 1),
                "rdf_wte_t": round(rdf_total, 1),
                "inert_recovered_t": round(ine_recovered, 1),
                "residual_landfill_t": round(total_landfilled, 1),
                "landfill_diversion_pct": round(diversion_pct, 2),
                "organic_landfilled_t": round(org_landfilled, 1),
                "paper_landfilled_t": round(pap_landfilled, 1),
                "net_ch4_tonnes": round(total_ch4_t, 2),
                "net_tco2e": round(total_tco2e, 1),
                "material_revenue_inr_cr": round(material_rev_inr / 1e7, 3),
                "carbon_price_inr_per_tco2e": carbon_price_inr_per_tco2e,
            }
        )
    return pd.DataFrame(rows)


def simulate_fod_20yr_trajectory(
    wards_df: pd.DataFrame,
    pathway: WastePathway,
    horizon_years: int = 20,
) -> pd.DataFrame:
    """
    IPCC 2006 Tier-2 First-Order Decay (FOD) multi-year methane trajectory under continuous annual deposition.
    Tracks accumulated degradable organic carbon pools (DDOCma) for organic (k=0.185) and paper (k=0.060).
    """
    ward_eval = evaluate_ward_pathway(wards_df, pathway)
    ann_org_lf = float(ward_eval["organic_landfilled_t"].sum())
    ann_pap_lf = float(ward_eval["paper_landfilled_t"].sum())
    ann_org_div = float(ward_eval["organic_compost_biogas_t"].sum())

    ddocm_org_deposit = ann_org_lf * IPCC_DOC_BY_FRACTION["organic"] * IPCC_DOCF * pathway.mcf
    ddocm_pap_deposit = ann_pap_lf * IPCC_DOC_BY_FRACTION["paper"] * IPCC_DOCF * pathway.mcf

    exp_org = np.exp(-IPCC_FOD_K["organic"])
    exp_pap = np.exp(-IPCC_FOD_K["paper"])

    pool_org = 0.0
    pool_pap = 0.0
    records = []
    for yr in range(1, horizon_years + 1):
        # Continuous annual waste inflow with half-year deposition lag approximated by end-of-year addition.
        pool_org_prev = pool_org + ddocm_org_deposit
        pool_pap_prev = pool_pap + ddocm_pap_deposit

        decomp_org = pool_org_prev * (1.0 - exp_org)
        decomp_pap = pool_pap_prev * (1.0 - exp_pap)

        pool_org = pool_org_prev - decomp_org
        pool_pap = pool_pap_prev - decomp_pap

        ch4_gen = (decomp_org + decomp_pap) * IPCC_F_CH4 * CH4_TO_C_RATIO
        ch4_net = ch4_gen * (1.0 - pathway.lfg_capture_eff) * (1.0 - pathway.oxidation_factor)
        ch4_total = ch4_net + ann_org_div * pathway.bio_treatment_fugitive_tch4_per_t

        records.append(
            {
                "pathway_id": pathway.pathway_id,
                "pathway_name": pathway.name,
                "year": yr,
                "annual_ch4_tonnes": round(ch4_total, 2),
                "annual_tco2e": round(ch4_total * GWP100_CH4_BIOGENIC, 1),
            }
        )
    return pd.DataFrame(records)


def compare_all_pathways(
    wards_df: pd.DataFrame,
    carbon_price_inr_per_tco2e: float = 1100.0,
    pathways: dict[str, WastePathway] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Run all three pathways across all wards, computing baseline-relative abatement and revenue."""
    active_pathways = pathways or DEFAULT_PATHWAYS
    base_df = evaluate_ward_pathway(wards_df, active_pathways["baseline_open_dump"], carbon_price_inr_per_tco2e)
    base_total_tco2e = float(base_df["net_tco2e"].sum())

    summary_rows = []
    fod_frames = []
    ward_frames: dict[str, pd.DataFrame] = {}

    for pid, pw in active_pathways.items():
        wdf = evaluate_ward_pathway(wards_df, pw, carbon_price_inr_per_tco2e)
        wdf["baseline_tco2e"] = base_df["net_tco2e"].values
        wdf["avoided_tco2e"] = (wdf["baseline_tco2e"] - wdf["net_tco2e"]).clip(lower=0.0).round(1)
        wdf["carbon_credit_rev_inr_cr"] = ((wdf["avoided_tco2e"] * carbon_price_inr_per_tco2e) / 1e7).round(3)
        ward_frames[pid] = wdf

        fod_df = simulate_fod_20yr_trajectory(wards_df, pw, horizon_years=20)
        fod_frames.append(fod_df)

        total_msw = float(wdf["annual_msw_tonnes"].sum())
        total_lf = float(wdf["residual_landfill_t"].sum())
        net_tco2e = float(wdf["net_tco2e"].sum())
        avoided_tco2e = max(base_total_tco2e - net_tco2e, 0.0)
        carbon_rev_cr = (avoided_tco2e * carbon_price_inr_per_tco2e) / 1e7
        mat_rev_cr = float(wdf["material_revenue_inr_cr"].sum())

        summary_rows.append(
            {
                "pathway_id": pid,
                "pathway_name": pw.name,
                "annual_msw_tonnes": round(total_msw, 1),
                "recoverable_tonnes": round(total_msw - total_lf, 1),
                "residual_landfill_tonnes": round(total_lf, 1),
                "landfill_diversion_pct": round(((total_msw - total_lf) / total_msw) * 100.0, 2),
                "annual_net_tco2e": round(net_tco2e, 1),
                "annual_avoided_tco2e": round(avoided_tco2e, 1),
                "methane_abatement_pct": round((avoided_tco2e / base_total_tco2e) * 100.0, 2),
                "fod_20yr_cumulative_tco2e": round(float(fod_df["annual_tco2e"].sum()), 1),
                "carbon_credit_revenue_inr_cr": round(carbon_rev_cr, 2),
                "material_recovery_revenue_inr_cr": round(mat_rev_cr, 2),
                "total_circular_revenue_inr_cr": round(carbon_rev_cr + mat_rev_cr, 2),
            }
        )

    summary_df = pd.DataFrame(summary_rows)
    fod_all_df = pd.concat(fod_frames, ignore_index=True)
    circular_wards_df = ward_frames["circular_recovery"]
    return summary_df, circular_wards_df, fod_all_df


def plot_msw_abatement(fod_df: pd.DataFrame, circular_wards_df: pd.DataFrame, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.5), dpi=150)

    colors = {
        "baseline_open_dump": "#d62828",
        "sanitary_landfill_lfg": "#f77f00",
        "circular_recovery": "#2a9d8f",
    }
    for pid, grp in fod_df.groupby("pathway_id"):
        ax1.plot(
            grp["year"],
            grp["annual_tco2e"] / 1000.0,
            marker="o",
            markersize=4,
            linewidth=2.2,
            color=colors.get(pid, "#333333"),
            label=grp["pathway_name"].iloc[0],
        )
    ax1.set_xlabel("Concession Operating Year (FOD Model)", fontsize=9.5)
    ax1.set_ylabel("Annual Methane Emissions (ktCO2e / yr)", fontsize=9.5)
    ax1.set_title("IPCC 2006 FOD 20-Year Methane Trajectory (16 AMC Wards)", fontsize=10.5, fontweight="bold")
    ax1.grid(True, linestyle="--", alpha=0.45)
    ax1.legend(fontsize=7.8, loc="upper left")

    ordered = circular_wards_df.sort_values("avoided_tco2e", ascending=True)
    bars = ax2.barh(
        ordered["ward_name"],
        ordered["avoided_tco2e"] / 1000.0,
        color="#2a9d8f",
        edgecolor="#222222",
        linewidth=0.5,
    )
    ax2.set_xlabel("Annual Methane Avoided vs. Open Dump (ktCO2e / yr)", fontsize=9.5)
    ax2.set_title("Ward-Level Abatement Under Circular Recovery", fontsize=10.5, fontweight="bold")
    ax2.grid(axis="x", linestyle="--", alpha=0.45)
    for bar, div_pct in zip(bars, ordered["landfill_diversion_pct"]):
        ax2.text(
            bar.get_width() + 0.35,
            bar.get_y() + bar.get_height() / 2,
            f"{bar.get_width():.1f} kt ({div_pct:.0f}% div)",
            va="center",
            fontsize=7.6,
        )
    ax2.set_xlim(right=(ordered["avoided_tco2e"].max() / 1000.0) * 1.32)

    fig.suptitle("Ahmedabad MSW Circular Recovery & IPCC Methane Abatement Model", fontsize=12.5, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(output_path)
    plt.close(fig)
    return output_path
