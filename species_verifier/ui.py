"""species_verifier.ui

UI helpers:
- Oritain-inspired theme (CSS)
- Interactive map with polygon + occurrence points (tree signals)
- Heatmap density layer
- Heatmap legend (fixed overlay)

Maps are embedded as HTML for Streamlit Cloud robustness.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import streamlit as st


def apply_oritain_theme():
    THEME = {
        "bg": "#0B1020",
        "card": "#111A33",
        "text": "#FFFFFF",
        "accent": "#2F8CFF",
        "accent2": "#38D6C6",
        "border": "#1E2A4D",
    }

    css = f"""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');

      html, body, [class*='css']  {{
        font-family: Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif;
      }}

      .stApp {{
        background: radial-gradient(1200px 700px at 20% -10%, rgba(47,140,255,0.25), transparent 55%),
                    radial-gradient(900px 600px at 90% 0%, rgba(56,214,198,0.18), transparent 60%),
                    {THEME['bg']};
        color: {THEME['text']};
      }}

      header, footer {{ visibility: hidden; }}

      /* Force all text to white */
      .stApp, .stApp * {{
        color: #FFFFFF !important;
      }}

      a, a * {{
        color: #9CC7FF !important;
      }}

      .hero {{
        display:flex;
        gap: 16px;
        padding: 18px 22px;
        border: 1px solid {THEME['border']};
        border-radius: 16px;
        background: linear-gradient(180deg, rgba(17,26,51,0.88), rgba(17,26,51,0.70));
        margin-bottom: 14px;
      }}

      .brand {{
        letter-spacing: 0.14em;
        font-weight: 700;
        font-size: 12px;
      }}

      .title {{
        font-size: 26px;
        font-weight: 700;
        margin-top: 4px;
      }}

      .subtitle {{
        font-size: 14px;
        margin-top: 6px;
      }}

      .section-title {{
        margin-top: 12px;
        font-size: 16px;
        font-weight: 700;
      }}

      .card {{
        border: 1px solid {THEME['border']};
        border-radius: 14px;
        padding: 14px 16px;
        background: rgba(17,26,51,0.72);
        margin: 10px 0 10px 0;
      }}

      .card-title {{
        font-weight: 700;
        font-size: 14px;
        margin-bottom: 4px;
      }}

      .card-subtitle {{
        font-size: 12.5px;
      }}

      div.stButton > button {{
        background: linear-gradient(90deg, {THEME['accent']}, {THEME['accent2']});
        color: #071018 !important;
        border: 0;
        border-radius: 12px;
        padding: 10px 14px;
        font-weight: 700;
      }}

      .stTextInput input, .stTextArea textarea {{
        background: rgba(17,26,51,0.65) !important;
        border: 1px solid {THEME['border']} !important;
        color: #FFFFFF !important;
        border-radius: 12px !important;
      }}

    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def build_map(boundary_geojson: Dict[str, Any], occurrences: Optional[List[Dict[str, Any]]]):
    """Render interactive map with polygon + points + heatmap + legend."""

    try:
        import folium
        from folium.plugins import HeatMap
        from streamlit.components.v1 import html
        from branca.element import MacroElement, Template
    except Exception:
        st.info("Map dependency not installed. Ensure 'folium' is in requirements.txt.")
        return

    geom = boundary_geojson.get("geometry") if boundary_geojson.get("type") == "Feature" else boundary_geojson

    coords = geom.get("coordinates", [])
    lon_lat = []
    if coords and isinstance(coords, list) and len(coords) > 0:
        ring = coords[0]
        if ring and isinstance(ring, list):
            for pt in ring:
                if isinstance(pt, (list, tuple)) and len(pt) >= 2:
                    lon_lat.append((float(pt[0]), float(pt[1])))

    if lon_lat:
        lon0 = sum(p[0] for p in lon_lat) / len(lon_lat)
        lat0 = sum(p[1] for p in lon_lat) / len(lon_lat)
    else:
        lon0, lat0 = 0.0, 0.0

    m = folium.Map(location=[lat0, lon0], zoom_start=10, tiles="CartoDB positron")

    folium.GeoJson(
        data={"type": "Feature", "properties": {}, "geometry": geom},
        name="Plot boundary",
        style_function=lambda x: {
            "color": "#2F8CFF",
            "weight": 3,
            "fillColor": "#2F8CFF",
            "fillOpacity": 0.15,
        },
    ).add_to(m)

    heat_data = []
    n_points = 0

    if occurrences:
        points_layer = folium.FeatureGroup(name="Tree signals (GBIF points)", show=True)
        for p in occurrences:
            try:
                lat = float(p["lat"])
                lon = float(p["lon"])
                heat_data.append([lat, lon, 1.0])
                n_points += 1
                folium.CircleMarker(
                    location=[lat, lon],
                    radius=4,
                    color="#38D6C6",
                    fill=True,
                    fill_opacity=0.85,
                    popup=(p.get("name") or "Occurrence"),
                ).add_to(points_layer)
            except Exception:
                continue
        points_layer.add_to(m)

        if heat_data:
            hm_layer = folium.FeatureGroup(name="Tree signal density (heatmap)", show=False)
            HeatMap(
                heat_data,
                radius=18,
                blur=22,
                min_opacity=0.25,
                max_zoom=12,
            ).add_to(hm_layer)
            hm_layer.add_to(m)

            # Heatmap legend (fixed overlay)
            legend_html = f"""
            {{% macro html(this, kwargs) %}}
            <div style="
                position: fixed;
                bottom: 24px;
                left: 24px;
                z-index: 9999;
                background: rgba(10, 16, 32, 0.82);
                border: 1px solid rgba(255,255,255,0.22);
                border-radius: 12px;
                padding: 12px 12px;
                width: 220px;
                box-shadow: 0 8px 24px rgba(0,0,0,0.35);
                font-family: Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif;
                color: #FFFFFF;
            ">
              <div style="font-weight: 700; font-size: 12px; margin-bottom: 6px;">Tree signal density</div>
              <div style="font-size: 11px; opacity: 0.9; margin-bottom: 8px;">Relative intensity (Low → High)</div>
              <div style="height: 12px; border-radius: 8px; background: linear-gradient(90deg,
                   #2F8CFF 0%, #38D6C6 35%, #F9E547 60%, #FF7A18 80%, #FF2D55 100%);
                   border: 1px solid rgba(255,255,255,0.18);"></div>
              <div style="display:flex; justify-content: space-between; font-size: 11px; margin-top: 6px; opacity: 0.95;">
                <span>Low</span><span>High</span>
              </div>
              <div style="font-size: 11px; margin-top: 8px; opacity: 0.9;">Points: {n_points}</div>
            </div>
            {{% endmacro %}}
            """
            macro = MacroElement()
            macro._template = Template(legend_html)
            m.get_root().add_child(macro)

    folium.LayerControl(collapsed=False).add_to(m)

    html(m.get_root().render(), height=420)
