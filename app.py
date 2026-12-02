"""Streamlit Cloud Municipal Waste Recovery & IPCC Methane Abatement Planner (Ahmedabad)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

from src.ipcc_waste import DEFAULT_PATHWAYS, compare_all_pathways
from src.ward_data import generate_ahmedabad_wards_csv


ROOT = Path(__file__).resolve().parent
WARDS_CSV = ROOT / "data" / "ahmedabad_wards_msw.csv"


@st.cache_data(show_spinner=False)
def load_wards() -> pd.DataFrame:
    if not WARDS_CSV.exists():
        return generate_ahmedabad_wards_csv(WARDS_CSV)
    return pd.read_csv(WARDS_CSV)


def _render_ward_map(df: pd.DataFrame):
    kwargs = dict(
        lat="lat",
        lon="lon",
        size="annual_msw_tonnes",
        color="avoided_tco2e",
        hover_name="ward_name",
        hover_data=["zone", "landfill_diversion_pct", "carbon_credit_rev_inr_cr", "material_revenue_inr_cr"],
        color_continuous_scale="Tealgrn",
        zoom=10.5,
        height=500,
        title="Ahmedabad Ward-Level MSW Methane Abatement & Diversion Potential",
    )
    if hasattr(px, "scatter_map"):
        return px.scatter_map(df, map_style="open-street-map", **kwargs)
    return px.scatter_mapbox(df, mapbox_style="open-street-map", **kwargs)


def main() -> None:
    st.set_page_config(page_title="MSW Circular Recovery & Methane Model", layout="wide")
    st.title("MSW Composition, Circular Recovery & IPCC Methane-Abatement Model")
    st.caption(
        "Ahmedabad 16-ward waste characterization paired with IPCC 2006 Default & First-Order Decay (FOD) methane accounting."
    )

    wards_df = load_wards()

    st.sidebar.header("Circular Infrastructure Parameters")
    org_div_pct = st.sidebar.slider("Source-Segregated Organic Diversion (%)", 20, 95, 78, step=2)
    mrf_scale = st.sidebar.slider("MRF Sorting Efficiency Scale (x)", 0.5, 1.2, 1.0, step=0.05)
    lfg_capture_pct = st.sidebar.slider("Sanitary Landfill LFG Capture (%)", 20, 85, 65, step=5)
    carbon_price = st.sidebar.slider("Carbon Credit Realization (INR / tCO2e)", 400, 3000, 1100, step=100)

    base_circ = DEFAULT_PATHWAYS["circular_recovery"]
    custom_pathways = {
        "baseline_open_dump": DEFAULT_PATHWAYS["baseline_open_dump"],
        "sanitary_landfill_lfg": replace(
            DEFAULT_PATHWAYS["sanitary_landfill_lfg"],
            lfg_capture_eff=lfg_capture_pct / 100.0,
        ),
        "circular_recovery": replace(
            base_circ,
            organic_diversion_eff=org_div_pct / 100.0,
            mrf_paper_eff=min(base_circ.mrf_paper_eff * mrf_scale, 0.92),
            mrf_plastic_eff=min(base_circ.mrf_plastic_eff * mrf_scale, 0.90),
            mrf_glass_eff=min(base_circ.mrf_glass_eff * mrf_scale, 0.95),
            mrf_metal_eff=min(base_circ.mrf_metal_eff * mrf_scale, 0.98),
        ),
    }

    summary_df, circular_wards_df, fod_df = compare_all_pathways(
        wards_df=wards_df,
        carbon_price_inr_per_tco2e=float(carbon_price),
        pathways=custom_pathways,
    )
    circ = summary_df[summary_df["pathway_id"] == "circular_recovery"].iloc[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Daily MSW Modeled", f"{wards_df['msw_tpd'].sum():,.1f} TPD")
    c2.metric("Circular Landfill Diversion", f"{circ['landfill_diversion_pct']:.1f}%")
    c3.metric("Annual Methane Avoided", f"{circ['annual_avoided_tco2e']:,.0f} tCO2e/yr", delta=f"-{circ['methane_abatement_pct']:.1f}%")
    c4.metric(
        "Annual Circular Revenue",
        f"INR {circ['total_circular_revenue_inr_cr']:.2f} Cr",
        delta=f"Carbon: INR {circ['carbon_credit_revenue_inr_cr']:.2f} Cr",
        delta_color="off",
    )

    tab_pathways, tab_map, tab_wards = st.tabs(
        ["Pathway Comparison & 20-Yr FOD", "Ahmedabad Ward Geo Map", "Ward Recovery Ledger"]
    )

    with tab_pathways:
        col_l, col_r = st.columns(2)
        with col_l:
            fig_fod = px.line(
                fod_df,
                x="year",
                y="annual_tco2e",
                color="pathway_name",
                markers=True,
                labels={"year": "Operating Year", "annual_tco2e": "Annual Methane (tCO2e/yr)"},
                title="IPCC 2006 FOD 20-Year Methane Generation Trajectory",
            )
            st.plotly_chart(fig_fod, use_container_width=True)
        with col_r:
            mass_df = pd.DataFrame(
                {
                    "Stream": ["Compost / Biomethanation", "MRF Recyclables", "RDF / Cement WtE", "C&D Inert Recovery", "Residual Sanitary Landfill"],
                    "Annual Tonnes": [
                        circular_wards_df["organic_compost_biogas_t"].sum(),
                        circular_wards_df["mrf_recyclables_t"].sum(),
                        circular_wards_df["rdf_wte_t"].sum(),
                        circular_wards_df["inert_recovered_t"].sum(),
                        circular_wards_df["residual_landfill_t"].sum(),
                    ],
                }
            )
            fig_mass = px.pie(mass_df, names="Stream", values="Annual Tonnes", hole=0.42, title="Circular Pathway Annual Mass Balance")
            st.plotly_chart(fig_mass, use_container_width=True)
        st.dataframe(summary_df, use_container_width=True, hide_index=True)

    with tab_map:
        st.plotly_chart(_render_ward_map(circular_wards_df), use_container_width=True)

    with tab_wards:
        st.dataframe(
            circular_wards_df.sort_values("avoided_tco2e", ascending=False),
            use_container_width=True,
            hide_index=True,
        )


if __name__ == "__main__":
    main()
