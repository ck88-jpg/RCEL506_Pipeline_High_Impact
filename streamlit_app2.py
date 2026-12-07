import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

st.set_page_config(page_title="Pipeline Incident Triage", layout="wide")
HERE = Path(__file__).resolve().parent

ASSET_ONLY = "Asset-only"
ACTIVE = "Simulated active incident"
REPLAY = "Historical replay"

def mode_for(case_id):
    default = cases[case_id].get("default_mode", ASSET_ONLY)
    return state["case_modes"].get(case_id, default)
    
MODE_COLORS = {
    ASSET_ONLY: [214, 155, 18],
    ACTIVE: [200, 55, 51],
    REPLAY: [58, 109, 165],
}

# Starting allowlist. Keep fields your team can verify before an incident.
ASSET_FIELDS = {
    "PIPE_TYPE", "PIPE_DIAMETER", "PIPE_WALL_THICKNESS",
    "PIPE_SEAM_TYPE", "PIPE_COATING_TYPE", "MATERIAL_INVOLVED",
    "INSTALLATION_YEAR", "MANUFACTURED_YEAR", "DEPTH_OF_COVER",
    "CLASS_LOCATION_TYPE", "INTERNAL_INSPECTION_IND", "MOP_PSIG",
    "PIPELINE_FUNCTION", "PIPE_FACILITY_TYPE", "LOCATION_TYPE",
    "COULD_BE_HCA", "SCADA_IN_PLACE_IND", "MOP_CFR_SECTION",
}

LABELS = {
    "IYEAR": "Incident year",
    "ACCIDENT_PSIG": "Pressure at incident (psig)",
    "MOP_PSIG": "Maximum operating pressure (psig)",
}

YEAR_FIELDS = {"IYEAR", "INSTALLATION_YEAR", "MANUFACTURED_YEAR"}

@st.cache_resource
def load_bundle():
    return joblib.load(HERE / "rf_bundle.joblib")


@st.cache_data
def load_cases():
    return json.loads(
        (HERE / "demo_cases.json").read_text(encoding="utf-8")
    )


bundle = load_bundle()
demo_id = st.query_params.get("demo")
demo_catalog = load_cases() if demo_id else {}
demo_enabled = demo_id in demo_catalog

fields = bundle["fields"]
cutoff = bundle["cutoff"]

state = st.session_state
scope = f"demo:{demo_id}" if demo_enabled else "normal"

if "drafts" not in state or state.get("app_scope") != scope:
    state["app_scope"] = scope
    state["drafts"] = {}
    state["case_modes"] = {}
    state["draft_versions"] = {}
    state["last_map_pick"] = None
    state["user_pins"] = {}
    state["selected_case"] = demo_id if demo_enabled else "manual"

user_pins = state.setdefault("user_pins", {})
case_catalog = {**(demo_catalog if demo_enabled else {}), **user_pins}
cases = {"manual": {"name": "Manual entry", "inputs": {}}, **case_catalog}


SIMULATED_INCIDENT_FIELDS = {"IYEAR", "ITEM_INVOLVED", "RELEASE_TYPE"}

def preset_for(case_id, mode):
    inputs = cases[case_id]["inputs"]
    visible_fields = ASSET_FIELDS

    if mode == ACTIVE:
        visible_fields = ASSET_FIELDS | SIMULATED_INCIDENT_FIELDS

    return {
        field["name"]: (
            inputs.get(field["name"])
            if mode == REPLAY or field["name"] in visible_fields
            else None
        )
        for field in fields
    }

def draft_for(case_id, mode):
    key = (case_id, mode)
    if key not in state["drafts"]:
        state["drafts"][key] = preset_for(case_id, mode)
    return state["drafts"][key]


def save_field(case_id, mode, field_name, widget_key):
    draft_for(case_id, mode)[field_name] = state[widget_key]


def reset_draft(case_id, mode):
    key = (case_id, mode)
    state["drafts"][key] = preset_for(case_id, mode)
    state["draft_versions"][key] = state["draft_versions"].get(key, 0) + 1


def save_mode(case_id, widget_key):
    state["case_modes"][case_id] = state[widget_key]


def save_pin(case_id, mode, latitude_key, longitude_key):
    latitude = state[latitude_key]
    longitude = state[longitude_key]
    if case_id == "manual":
        pin_number = len(user_pins) + 1
        pin_id = f"user-pin-{pin_number}"
        user_pins[pin_id] = {
            "name": f"Pin {pin_number}",
            "default_mode": mode,
            "inputs": draft_for(case_id, mode).copy(),
        }
        for saved_mode in (ASSET_ONLY, ACTIVE):
            reset_draft(case_id, saved_mode)
        state.pop(latitude_key, None)
        state.pop(longitude_key, None)
    else:
        pin_id = case_id

    user_pins[pin_id].update(latitude=latitude, longitude=longitude)
    state["selected_case"] = pin_id


def display_mode(mode):
    if mode == ACTIVE and not demo_enabled:
        return "Active incident"
    return mode


def score_record(record):
    if all(value is None for value in record.values()):
        return None

    entries = {}
    categorical_fields = []

    for field in fields:
        name = field["name"]
        value = record.get(name)
        if field["kind"] == "category":
            entries[name] = pd.Categorical([value], categories=field["options"])
            categorical_fields.append(name)
        else:
            entries[name] = [np.nan if value is None else value]

    encoded = pd.get_dummies(
        pd.DataFrame(entries),
        columns=categorical_fields,
        dummy_na=True,
        dtype=int,
    ).reindex(columns=bundle["encoded_columns"], fill_value=0)

    return float(bundle["model"].predict_proba(encoded)[0, 1])


st.title("Pipeline Incident Triage")
st.caption("Target outcome: reported property cost above $500,000")

map_col, form_col = st.columns([3, 2], gap="large")

with map_col:
    st.subheader("Incident map")
    points, paths = [], []

    for case_id, case in case_catalog.items():
        mode = mode_for(case_id)
        score = score_record(draft_for(case_id, mode))
        color = (
            [128, 128, 128, 100]
            if score is None
            else MODE_COLORS[mode] + [round(75 + 180 * score)]
        )
        marker = {
            "case_id": case_id,
            "name": case["name"],
            "mode": display_mode(mode),
            "score_label": (
                "Unscored" if score is None else f"{score * 100:.1f} / 100"
            ),
            "color": color,
        }

        if "path" in case:
            paths.append({**marker, "path": case["path"]})
        else:
            points.append({
                **marker,
                "position": [case["longitude"], case["latitude"]],
            })

    layers = [
        pdk.Layer(
            "ScatterplotLayer",
            points,
            id="sites",
            get_position="position",
            get_fill_color="color",
            radius_min_pixels=7,
            radius_max_pixels=12,
            pickable=True,
            auto_highlight=True,
        ),
        pdk.Layer(
            "PathLayer",
            paths,
            id="segments",
            get_path="path",
            get_color="color",
            width_min_pixels=4,
            pickable=True,
            auto_highlight=True,
        ),
    ]

    deck = pdk.Deck(
        layers=layers,
        initial_view_state=pdk.ViewState(latitude=39, longitude=-98, zoom=3),
        map_style="light",
        tooltip={"text": "{name}\n{mode}\nModel score: {score_label}"},
    )

    event = st.pydeck_chart(
        deck,
        key=f"case_map:{scope}",
        on_select="rerun",
        selection_mode="single-object",
        height=520,
    )

    picks = event.selection.objects
    selected = picks.get("sites", []) or picks.get("segments", [])
    picked_id = selected[0]["case_id"] if selected else None

    if picked_id != state.get("last_map_pick"):
        state["last_map_pick"] = picked_id
        if picked_id in cases:
            state["selected_case"] = picked_id

    if demo_enabled:
        st.caption("Yellow: Asset-only · Red: Simulated active incident · Blue: Historical replay")
    else:
        st.caption("Yellow: Asset-only · Red: Active incident")
        if not user_pins:
            st.info("Enter latitude and longitude in the form to add your first pin.")
        if st.button("New pin", disabled=state["selected_case"] == "manual"):
            state["selected_case"] = "manual"
            st.rerun()

    choice = st.selectbox(
        "Open a case",
        list(cases),
        index=None,
        format_func=lambda case_id: cases[case_id]["name"],
        key=f"case_picker:{scope}",
    )
    if st.button("Open selected case", disabled=choice is None):
        state["selected_case"] = choice
        st.rerun()


with form_col:
    case_id = state["selected_case"]
    st.subheader(cases[case_id]["name"])

    modes = [ASSET_ONLY, ACTIVE, REPLAY] if demo_enabled and case_id in demo_catalog else [ASSET_ONLY, ACTIVE]
    mode_key = f"_mode:{scope}:{case_id}"
    if mode_key not in state:
        state[mode_key] = mode_for(case_id)

    mode = st.radio(
        "Assessment mode",
        modes,
        key=mode_key,
        horizontal=True,
        format_func=display_mode,
        on_change=save_mode,
        args=(case_id, mode_key),
    )

    location = cases[case_id]
    is_preset = demo_enabled and case_id in demo_catalog
    latitude_key = f"_latitude:{scope}:{case_id}"
    longitude_key = f"_longitude:{scope}:{case_id}"
    lat_col, lon_col = st.columns(2)
    latitude = lat_col.number_input(
        "Latitude", min_value=-90.0, max_value=90.0,
        value=location.get("latitude"), step=0.0001, format="%.6f",
        key=latitude_key, disabled=is_preset,
    )
    longitude = lon_col.number_input(
        "Longitude", min_value=-180.0, max_value=180.0,
        value=location.get("longitude"), step=0.0001, format="%.6f",
        key=longitude_key, disabled=is_preset,
    )
    if not is_preset:
        st.button(
            "Add map pin" if case_id == "manual" else "Update location",
            disabled=latitude is None or longitude is None,
            on_click=save_pin,
            args=(case_id, mode, latitude_key, longitude_key),
        )

    st.button(
        "Reset to preset", on_click=reset_draft, args=(case_id, mode),
    )

    draft = draft_for(case_id, mode)
    revision = state["draft_versions"].get((case_id, mode), 0)
    score = score_record(draft)

    if mode == ASSET_ONLY:
        st.caption("Exploratory score assuming an incident occurs. Uses asset fields only.")

    if score is None:
        st.info("Enter at least one detail to see a model score.")
    else:
        st.metric("Random forest score", f"{score * 100:.1f} / 100")
        st.write("**Flagged for high-cost review**" if score >= cutoff
                 else "**Below alert cutoff**")

        gauge = go.Figure()
        gauge.add_shape(
            type="line", x0=0, x1=100, y0=0, y1=0,
            line=dict(color="#A4AFBC", width=5),
        )
        gauge.add_vline(x=cutoff * 100, line_dash="dash", line_color="#64748B")
        gauge.add_scatter(
            x=[score * 100], y=[0], mode="markers",
            marker=dict(size=17, color="rgb({},{},{})".format(*MODE_COLORS[mode])),
            showlegend=False,
        )
        gauge.update_layout(
            height=85, margin=dict(l=10, r=10, t=5, b=25),
            xaxis=dict(range=[-2, 102], tickvals=[0, 50, 100], fixedrange=True),
            yaxis=dict(range=[-1, 1], visible=False, fixedrange=True),
        )
        st.plotly_chart(gauge, config={"displayModeBar": False})
        st.caption(f"Alert cutoff: {cutoff * 100:.2f} / 100")

    for field in fields:
        name = field["name"]
        if mode == ASSET_ONLY and name not in ASSET_FIELDS:
            continue

        key = f"_field:{scope}:{case_id}:{mode}:{revision}:{name}"
        if key not in state:
            value = draft[name]
            if field["kind"] == "number" and value is not None:
                value = int(value) if name in YEAR_FIELDS else float(value)
            state[key] = value

        label = LABELS.get(name, name.replace("_", " ").capitalize())
        callback = dict(
            key=key, on_change=save_field, args=(case_id, mode, name, key),
        )
        if field["kind"] == "number":
            st.number_input(
                label,
                value=None,
                step=1 if name in YEAR_FIELDS else 1.0,
                **callback,
            )
        else:
            st.selectbox(
                label, field.get("options", [False, True]),
                index=None, placeholder="Unknown", **callback,
            )
