"""Headless CLI runner for Ahmedabad MSW Circular Recovery & IPCC Methane Abatement Model."""

from __future__ import annotations

from pathlib import Path

from src.ward_data import generate_ahmedabad_wards_csv
from src.ipcc_waste import compare_all_pathways, plot_msw_abatement


def run_pipeline(base_dir: Path | None = None, carbon_price_inr_per_tco2e: float = 1100.0) -> dict[str, object]:
    root = base_dir or Path(__file__).resolve().parent
    data_dir = root / "data"
    outputs_dir = root / "outputs"
    outputs_dir.mkdir(parents=True, exist_ok=True)

    wards_df = generate_ahmedabad_wards_csv(data_dir / "ahmedabad_wards_msw.csv")
    summary_df, circular_wards_df, fod_df = compare_all_pathways(
        wards_df=wards_df,
        carbon_price_inr_per_tco2e=carbon_price_inr_per_tco2e,
    )

    summary_df.to_csv(outputs_dir / "pathway_comparison.csv", index=False)
    circular_wards_df.to_csv(outputs_dir / "ward_recovery_summary.csv", index=False)
    fod_df.to_csv(outputs_dir / "fod_methane_20yr_curve.csv", index=False)
    chart_path = plot_msw_abatement(fod_df, circular_wards_df, outputs_dir / "msw_abatement_analysis.png")

    return {
        "wards_df": wards_df,
        "summary_df": summary_df,
        "circular_wards_df": circular_wards_df,
        "fod_df": fod_df,
        "chart_path": chart_path,
    }


def main() -> None:
    res = run_pipeline()
    wards = res["wards_df"]
    summary = res["summary_df"]
    circ_wards = res["circular_wards_df"]

    total_tpd = wards["msw_tpd"].sum()
    total_annual = wards["annual_msw_tonnes"].sum()
    circ = summary[summary["pathway_id"] == "circular_recovery"].iloc[0]
    top_ward = circ_wards.sort_values("avoided_tco2e", ascending=False).iloc[0]

    print(f"=== Ahmedabad 16-Ward MSW Inventory: {total_tpd:,.1f} TPD ({total_annual:,.0f} tonnes/yr) ===")
    print(
        summary[
            [
                "pathway_name",
                "landfill_diversion_pct",
                "annual_net_tco2e",
                "annual_avoided_tco2e",
                "methane_abatement_pct",
                "carbon_credit_revenue_inr_cr",
                "material_recovery_revenue_inr_cr",
            ]
        ].to_string(index=False)
    )
    print(
        f"\nCircular Pathway Highlights: {circ['recoverable_tonnes']:,.0f} t/yr diverted ({circ['landfill_diversion_pct']:.2f}%) | "
        f"{circ['annual_avoided_tco2e']:,.1f} tCO2e/yr avoided | "
        f"Carbon Credits: INR {circ['carbon_credit_revenue_inr_cr']:.2f} Cr/yr | "
        f"Material Sales: INR {circ['material_recovery_revenue_inr_cr']:.2f} Cr/yr"
    )
    print(
        f"Highest-Abatement Ward: {top_ward['ward_name']} ({top_ward['zone']} Zone) - "
        f"{top_ward['avoided_tco2e']:,.1f} tCO2e/yr avoided ({top_ward['landfill_diversion_pct']:.1f}% diversion)"
    )


if __name__ == "__main__":
    main()
