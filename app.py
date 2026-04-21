import json
import streamlit as st

from species_verifier.core import run_plausibility_check
from species_verifier.ui import apply_oritain_theme, build_map

st.set_page_config(page_title="Oritain | Tree Species Checker", layout="wide", page_icon="🌲")
apply_oritain_theme()

st.markdown("""<div class='hero'>
  <div class='hero-left'>
    <div class='brand'>ORITAIN</div>
    <div class='title'>Tree Species Plausibility Checker</div>
    <div class='subtitle'>Evidence-based screening using public biodiversity and Earth observation signals.</div>
  </div>
</div>""", unsafe_allow_html=True)

st.markdown("""<div class='card'>
  <div class='card-title'>Inputs</div>
  <div class='card-subtitle'>Enter a claimed species (common name or scientific name) and a plot boundary polygon.</div>
</div>""", unsafe_allow_html=True)

colA, colB = st.columns([1, 1])
with colA:
    name_input = st.text_input(
        "Claimed species (common or scientific name)",
        value="Scots pine",
        help="Examples: 'Scots pine', 'pine', 'Quercus robur', 'Eucalyptus globulus'"
    )

with colB:
    boundary_text = st.text_area(
        "Plot boundary (GeoJSON Feature or Polygon geometry)",
        height=180,
        value='{"type":"Polygon","coordinates":[[[-3.6100,56.4200],[-3.6000,56.4200],[-3.6000,56.4275],[-3.6100,56.4275],[-3.6100,56.4200]]]}',
        help="EPSG:4326 lon/lat. Paste a GeoJSON Feature or Polygon geometry."
    )

col1, col2, col3, col4 = st.columns(4)
skip_satellite = col1.checkbox("Skip satellite steps", value=False)
worldcover_year = col2.selectbox("WorldCover year", [2021, 2020], index=0)
nearby_radius_km = col3.slider("Nearby GBIF radius (km)", 5, 200, 50)
max_occ = col4.slider("GBIF max records (paged)", 300, 3000, 900, step=300)

run = st.button("Run plausibility check", type="primary")

# Parse GeoJSON
boundary_geojson = None
parse_error = None
try:
    boundary_geojson = json.loads(boundary_text)
except Exception as e:
    parse_error = str(e)

st.markdown("""<div class='section-title'>Map</div>""", unsafe_allow_html=True)
if parse_error:
    st.error(f"Could not parse GeoJSON: {parse_error}")
else:
    build_map(boundary_geojson=boundary_geojson, occurrences=None)

if run:
    if parse_error:
        st.stop()

    with st.spinner("Running plausibility check…"):
        report = run_plausibility_check(
            claimed_species=name_input,
            boundary_geojson=boundary_geojson,
            skip_satellite=skip_satellite,
            worldcover_year=int(worldcover_year),
            nearby_radius_km=float(nearby_radius_km),
            gbif_max_records=int(max_occ),
        )

    score = report["plausibility"]["score_0_to_1"]
    verdict = report["plausibility"]["verdict"]

    st.markdown("""<div class='section-title'>Results</div>""", unsafe_allow_html=True)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Plausibility score", f"{score:.3f}")
    m2.metric("Verdict", verdict)
    m3.metric("GBIF in-plot records", report["gbif"]["occurrences_in_polygon_count"])
    m4.metric("GBIF nearby records", report["gbif"]["occurrences_nearby_count"])

    occurrences = report.get("gbif", {}).get("occurrence_points", None)
    build_map(boundary_geojson=boundary_geojson, occurrences=occurrences)

    left, right = st.columns([1.2, 0.8])
    with left:
        st.markdown("""<div class='card'><div class='card-title'>Resolved species</div>""", unsafe_allow_html=True)
        st.write(report["gbif"].get("resolved_name", "—"))
        st.caption(report["gbif"].get("match_notes", ""))
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("""<div class='card'><div class='card-title'>Satellite signals</div>""", unsafe_allow_html=True)
        if report.get("satellite", {}).get("sentinel2_ndvi"):
            st.json(report["satellite"]["sentinel2_ndvi"])
        else:
            st.write("Satellite step skipped or unavailable.")
        if report.get("satellite", {}).get("errors"):
            st.warning("; ".join(report["satellite"]["errors"]))
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown("""<div class='card'><div class='card-title'>Download</div>""", unsafe_allow_html=True)
        st.download_button(
            "Download report (JSON)",
            data=json.dumps(report, indent=2),
            file_name="tree_species_plausibility_report.json",
            mime="application/json",
        )
        st.markdown("</div>", unsafe_allow_html=True)

    with st.expander("Full JSON report"):
        st.json(report)
