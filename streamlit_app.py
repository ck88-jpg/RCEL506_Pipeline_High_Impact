from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Pipeline Incident Triage", layout="wide")


@st.cache_resource
def load_bundle():
    return joblib.load(Path(__file__).with_name("rf_bundle.joblib"))


bundle = load_bundle()

st.title("Pipeline Incident Triage")
st.caption("Target outcome: reported property cost above $500,000")

# Reserve space for the live result above the inputs.
result = st.container()

st.subheader("Incident details")
st.caption("Enter what you know. Leave unavailable information blank.")

labels = {
    "IYEAR": "Incident year",
    "ACCIDENT_PSIG": "Pressure at incident (psig)",
    "MOP_PSIG": "Maximum operating pressure (psig)",
    "INSTALLATION_YEAR": "Installation year",
    "MANUFACTURED_YEAR": "Manufacture year",
}

entries = {}
categorical_fields = []
left, right = st.columns(2)

for i, field in enumerate(bundle["fields"]):
    name = field["name"]
    label = labels.get(name, name.replace("_", " ").capitalize())

    with (left if i % 2 == 0 else right):
        if field["kind"] in {"category", "boolean"}:
            options = field.get("options", [False, True])
            value = st.selectbox(
                label, options, index=None, placeholder="Unknown", key=name
            )
        else:
            value = st.number_input(label, value=None, key=name)

    if field["kind"] == "category":
        categorical_fields.append(name)
        entries[name] = pd.Categorical([value], categories=options)
    else:
        entries[name] = [np.nan if value is None else value]

    if value is not None:
        entries.setdefault("_entered_fields", []).append(name)

entered_fields = entries.pop("_entered_fields", [])

with result:
    if not entered_fields:
        st.info("Enter at least one incident detail to see a model score.")
    else:
        encoded = pd.get_dummies(
            pd.DataFrame(entries),
            columns=categorical_fields,
            dummy_na=True,
            dtype=int,
        ).reindex(columns=bundle["encoded_columns"], fill_value=0)

        score = float(bundle["model"].predict_proba(encoded)[0, 1])
        cutoff = bundle["cutoff"]
        flagged = score >= cutoff

        st.metric("Random forest score", f"{score * 100:.1f} / 100")
        if flagged:
            st.warning("Flagged for high-cost review")
        else:
            st.info("Below the alert cutoff")

        gauge = go.Figure()
        gauge.add_shape(
            type="line", x0=0, x1=100, y0=0, y1=0,
            line=dict(color="#A4AFBC", width=5),
        )
        gauge.add_vline(
            x=cutoff * 100, line_dash="dash", line_color="#64748B"
        )
        gauge.add_scatter(
            x=[score * 100], y=[0], mode="markers",
            marker=dict(size=18, color="#C44E52" if flagged else "#4C78A8"),
            showlegend=False,
        )
        gauge.update_layout(
            height=105,
            margin=dict(l=20, r=20, t=8, b=30),
            xaxis=dict(range=[-2, 102], tickvals=[0, 50, 100], fixedrange=True),
            yaxis=dict(range=[-1, 1], visible=False, fixedrange=True),
        )
        st.plotly_chart(gauge)
        st.caption(
            f"Alert cutoff: {cutoff * 100:.2f} / 100. "
            f"Details entered: {len(entered_fields)} of {len(bundle['fields'])}. "
            "The score ranks incidents for review."
        )
