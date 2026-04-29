#!/usr/bin/env python3
"""
Databricks Clean Rooms — Live Demo
Geisinger (Nara) × BioPharma Partner (Srikar)
"""
import time
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta

st.set_page_config(
    page_title="Databricks Clean Rooms Demo",
    page_icon="🔐",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Palette ────────────────────────────────────────────────────────────────────
GEI_COLOR  = "#1A569B"   # Geisinger blue
BIO_COLOR  = "#059669"   # BioPharma green
CR_COLOR   = "#FF3621"   # Clean Room / Databricks red
LOCK_COLOR = "#6B7280"

CSS = """
<style>
  .role-badge { display:inline-block; font-size:0.75rem; font-weight:700;
                padding:3px 10px; border-radius:20px; margin-bottom:4px }
  .gei-badge  { background:#DBEAFE; color:#1E40AF }
  .bio-badge  { background:#D1FAE5; color:#065F46 }
  .cr-badge   { background:#FEE2E2; color:#991B1B }

  .data-card  { border-radius:10px; padding:16px; margin-bottom:12px }
  .gei-card   { background:#EFF6FF; border:1.5px solid #93C5FD }
  .bio-card   { background:#ECFDF5; border:1.5px solid #6EE7B7 }
  .lock-card  { background:#F9FAFB; border:1.5px solid #D1D5DB }

  .step-bar   { background:#F3F4F6; border-radius:8px; padding:10px 16px;
                margin:6px 0; font-size:0.82rem; color:#374151 }
  .step-done  { background:#D1FAE5; border-left:4px solid #059669 }
  .step-active{ background:#DBEAFE; border-left:4px solid #1A569B; font-weight:700 }

  .audit-row  { font-size:0.75rem; font-family:monospace; padding:4px 10px;
                border-bottom:1px solid #F3F4F6; color:#374151 }
  .audit-ts   { color:#9CA3AF; margin-right:12px }
  .audit-user { font-weight:700 }

  .result-banner { border-radius:10px; padding:18px; text-align:center;
                   background:linear-gradient(135deg,#1B3139,#1A569B);
                   color:white; margin:10px 0 }
  .rb-num  { font-size:2.2rem; font-weight:800; line-height:1 }
  .rb-lbl  { font-size:0.78rem; color:#93C5FD; margin-top:4px }

  .warn-box { background:#FEF3C7; border-left:4px solid #F59E0B;
              border-radius:6px; padding:12px 16px; font-size:0.82rem }
  .info-box { background:#EFF6FF; border-left:4px solid #3B82F6;
              border-radius:6px; padding:12px 16px; font-size:0.82rem }
  .lock-box { background:#F9FAFB; border:1.5px dashed #9CA3AF;
              border-radius:8px; padding:14px; text-align:center;
              color:#9CA3AF; font-size:0.82rem }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# ── Synthetic Data ─────────────────────────────────────────────────────────────
np.random.seed(42)

CONDITIONS   = ["Heart Failure", "Type 2 Diabetes", "Non-Small Cell Lung Cancer"]
DRUGS        = {"Heart Failure": "Cardovex", "Type 2 Diabetes": "Gluconix",
                "Non-Small Cell Lung Cancer": "Oncovance"}
DOSAGES      = [50, 100, 200]
AGE_GROUPS   = ["18-35", "36-50", "51-65", "65+"]
OUTCOMES_GEI = ["Improved", "Stable", "Declined"]

N_GEI, N_BIO = 60, 40

@st.cache_data
def make_geisinger_data():
    conds = np.random.choice(CONDITIONS, N_GEI, p=[0.4, 0.35, 0.25])
    return pd.DataFrame({
        "patient_key":        [f"GEI-{i:04d}" for i in range(1, N_GEI+1)],
        "age_group":          np.random.choice(AGE_GROUPS, N_GEI),
        "condition":          conds,
        "comorbidity_count":  np.random.randint(0, 6, N_GEI),
        "prior_hospitalizations": np.random.randint(0, 5, N_GEI),
        "outcome":            np.random.choice(OUTCOMES_GEI, N_GEI, p=[0.5, 0.3, 0.2]),
        "enrollment_date":    pd.date_range("2023-01-01", periods=N_GEI, freq="W").strftime("%Y-%m-%d"),
    })

@st.cache_data
def make_pharma_data():
    conds  = np.random.choice(CONDITIONS, N_BIO, p=[0.4, 0.35, 0.25])
    drugs  = [DRUGS[c] for c in conds]
    return pd.DataFrame({
        "participant_key":    [f"BIO-{i:04d}" for i in range(1, N_BIO+1)],
        "target_condition":   conds,
        "drug_name":          drugs,
        "dosage_mg":          np.random.choice(DOSAGES, N_BIO),
        "trial_response":     np.random.choice(["Responder", "Non-Responder"], N_BIO, p=[0.62, 0.38]),
        "adverse_events":     np.random.randint(0, 4, N_BIO),
        "trial_start_date":   pd.date_range("2023-03-01", periods=N_BIO, freq="7D").strftime("%Y-%m-%d"),
    })

@st.cache_data
def make_results():
    rows = []
    for cond in CONDITIONS:
        drug = DRUGS[cond]
        for dose in DOSAGES:
            n = np.random.randint(8, 18)
            rr = np.random.uniform(0.45, 0.78)
            ae = round(np.random.uniform(0.5, 2.1), 1)
            rows.append({
                "Condition": cond, "Drug": drug, "Dosage (mg)": dose,
                "Matched Patients": n,
                "Response Rate": round(rr * 100, 1),
                "Avg Adverse Events": ae,
            })
    return pd.DataFrame(rows)

gei_df     = make_geisinger_data()
bio_df     = make_pharma_data()
results_df = make_results()

AUDIT_LOG = [
    ("2024-11-14 09:02", "narasimha.kamathardi@databricks.com", "Created clean room: geisinger_biopharma_cr"),
    ("2024-11-14 09:05", "narasimha.kamathardi@databricks.com", "Shared table: geisinger_research.patient_cohorts (3 columns)"),
    ("2024-11-14 09:18", "srikar.pasumarthy@databricks.com",   "Accepted clean room invitation"),
    ("2024-11-14 09:22", "srikar.pasumarthy@databricks.com",   "Shared table: biopharma_partner.trial_participants (4 columns)"),
    ("2024-11-14 10:01", "srikar.pasumarthy@databricks.com",   "Submitted notebook: drug_response_by_cohort.py for approval"),
    ("2024-11-14 10:14", "narasimha.kamathardi@databricks.com", "Approved notebook: drug_response_by_cohort.py"),
    ("2024-11-14 10:31", "srikar.pasumarthy@databricks.com",   "Executed approved notebook — results generated"),
    ("2024-11-14 10:32", "SYSTEM",                              "Results written to shared output — raw data access: DENIED"),
    ("2024-11-14 10:33", "narasimha.kamathardi@databricks.com", "Viewed results: drug_response_by_cohort_results"),
    ("2024-11-14 10:35", "srikar.pasumarthy@databricks.com",   "Viewed results: drug_response_by_cohort_results"),
]

APPROVED_QUERY = """\
-- Approved notebook: drug_response_by_cohort.py
-- Approved by: narasimha.kamathardi@databricks.com  2024-11-14 10:14
-- Minimum cell size enforced: n >= 5 (privacy threshold)

SELECT
    g.condition,
    p.drug_name,
    p.dosage_mg,
    COUNT(*)                                          AS matched_patients,
    ROUND(AVG(CASE WHEN p.trial_response = 'Responder'
              THEN 1.0 ELSE 0.0 END) * 100, 1)       AS response_rate_pct,
    ROUND(AVG(p.adverse_events), 1)                   AS avg_adverse_events
FROM geisinger_research.patient_cohorts  g   -- Geisinger data
JOIN biopharma_partner.trial_participants p  -- BioPharma data
  ON g.condition = p.target_condition
GROUP BY g.condition, p.drug_name, p.dosage_mg
HAVING COUNT(*) >= 5   -- no individual records exposed
ORDER BY response_rate_pct DESC"""

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🔐 Databricks Clean Rooms")
    st.markdown("**Demo:** Geisinger × BioPharma Partner")
    st.divider()

    role = st.radio(
        "**Viewing as:**",
        ["👤  Nara — Geisinger", "👤  Srikar — BioPharma Partner", "🛡️  Clean Room Admin"],
        index=0,
    )

    st.divider()

    st.markdown("**Clean Room**")
    st.markdown("`geisinger_biopharma_cr`")
    st.caption("Created: Nov 14, 2024")
    st.caption("Status: 🟢 Active")

    st.divider()

    st.markdown("**Demo steps**")
    steps = [
        ("1", "The old way (FTP)"),
        ("2", "Geisinger shares data"),
        ("3", "BioPharma shares data"),
        ("4", "Run approved analysis"),
        ("5", "Results & audit"),
    ]
    for num, label in steps:
        st.markdown(f'<div class="step-bar">Step {num}: {label}</div>',
                    unsafe_allow_html=True)

    st.divider()
    st.caption("Built on Databricks Delta Sharing")
    st.caption("[Clean Rooms docs ↗](https://docs.databricks.com/en/clean-rooms/index.html)")


# ── Header ─────────────────────────────────────────────────────────────────────
if "Nara" in role:
    badge = '<span class="role-badge gei-badge">Geisinger — narasimha.kamathardi@databricks.com</span>'
elif "Srikar" in role:
    badge = '<span class="role-badge bio-badge">BioPharma Partner — srikar.pasumarthy@databricks.com</span>'
else:
    badge = '<span class="role-badge cr-badge">Clean Room Admin</span>'

st.markdown(badge, unsafe_allow_html=True)
st.markdown("## Databricks Clean Rooms — Geisinger × BioPharma")
st.caption("Real-world evidence collaboration without sharing raw patient data")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🚫 The Old Way",
    "🏥 Geisinger's Data",
    "🧬 BioPharma's Data",
    "⚡ Clean Room Analysis",
    "📊 Results & Audit",
])


# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — The Old Way
# ══════════════════════════════════════════════════════════════════════════════
with tab1:
    st.subheader("How data sharing works today — and why it's broken")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="data-card lock-card">', unsafe_allow_html=True)
        st.markdown("#### 😬 The current process")
        steps_old = [
            ("1", "Geisinger de-identifies a dataset manually"),
            ("2", "Zips the file and uploads to FTP / sends via email"),
            ("3", "BioPharma downloads the file"),
            ("4", "Loads into their own system"),
            ("5", "Runs analysis — Geisinger has no visibility"),
            ("6", "No audit of what was done with the data"),
            ("7", "File sits on BioPharma servers indefinitely"),
        ]
        for num, s in steps_old:
            st.markdown(f'<div class="step-bar">❌ Step {num}: {s}</div>',
                        unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="data-card gei-card">', unsafe_allow_html=True)
        st.markdown("#### ✅ The Databricks Clean Room way")
        steps_new = [
            ("1", "Geisinger shares approved table columns — data never moves"),
            ("2", "BioPharma shares their trial data into the same room"),
            ("3", "BioPharma submits a notebook for Geisinger to approve"),
            ("4", "Geisinger approves — only that analysis can run"),
            ("5", "Analysis runs in the Clean Room — neither sees raw data"),
            ("6", "Aggregated results returned to both parties"),
            ("7", "Full audit trail in Unity Catalog — every query logged"),
        ]
        for num, s in steps_new:
            st.markdown(f'<div class="step-bar step-done">✓ Step {num}: {s}</div>',
                        unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    st.divider()
    c1, c2, c3, c4 = st.columns(4)
    for col, title, before, after in [
        (c1, "Data control after sharing", "❌ None", "✅ Full"),
        (c2, "Audit trail", "❌ None", "✅ Every query"),
        (c3, "Raw data exposure", "❌ File leaves org", "✅ Never moves"),
        (c4, "Access revocation", "❌ Can't unsend a file", "✅ One click"),
    ]:
        col.markdown(
            f"<div style='background:#F9FAFB;border-radius:8px;padding:12px;text-align:center'>"
            f"<div style='font-size:0.72rem;color:#6B7280;font-weight:600'>{title}</div>"
            f"<div style='font-size:1rem;margin:4px 0'>{before}</div>"
            f"<div style='font-size:0.72rem;color:#6B7280'>→</div>"
            f"<div style='font-size:1rem;font-weight:700'>{after}</div>"
            f"</div>", unsafe_allow_html=True
        )


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Geisinger's Data
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    if "Nara" in role or "Admin" in role:
        st.subheader("Geisinger — Patient Cohort Data")
        st.caption("Table: `geisinger_research.patient_cohorts`  ·  Unity Catalog  ·  BAA-covered workspace")

        col1, col2 = st.columns([3, 2])
        with col1:
            st.markdown("**Full table (visible to Geisinger only)**")
            st.dataframe(gei_df, use_container_width=True, hide_index=True, height=280)

        with col2:
            st.markdown("**What Geisinger shares into the Clean Room**")
            st.markdown('<div class="info-box">Only these 3 columns are shared — no patient_key, no outcome.</div>',
                        unsafe_allow_html=True)
            shared_cols = gei_df[["condition", "age_group", "comorbidity_count"]].head(8)
            st.dataframe(shared_cols, use_container_width=True, hide_index=True)
            st.caption("📌 `patient_key` and `outcome` columns are NOT shared")

        st.divider()
        c1, c2, c3 = st.columns(3)
        for col, cond in zip([c1, c2, c3], CONDITIONS):
            n = len(gei_df[gei_df["condition"] == cond])
            col.metric(cond, f"{n} patients")

        fig = px.histogram(gei_df, x="condition", color="outcome",
                           color_discrete_map={"Improved":"#059669","Stable":"#F59E0B","Declined":"#EF4444"},
                           barmode="group", title="Patient Outcomes by Condition")
        fig.update_layout(plot_bgcolor="white", paper_bgcolor="white",
                          margin=dict(t=40,b=10,l=0,r=0), height=280,
                          legend=dict(orientation="h", y=1.1))
        st.plotly_chart(fig, use_container_width=True)

    else:
        st.markdown('<div class="lock-box">'
                    '🔒 <strong>Access Denied</strong><br>'
                    'Geisinger\'s raw patient data is not visible to BioPharma partners.<br>'
                    'Only aggregated results from approved analyses are accessible.'
                    '</div>', unsafe_allow_html=True)
        st.markdown("")
        st.markdown("**What BioPharma CAN see from Geisinger:**")
        st.dataframe(
            gei_df[["condition", "age_group", "comorbidity_count"]].head(6),
            use_container_width=True, hide_index=True
        )
        st.caption("✅ 3 shared columns only  ·  ❌ patient_key, outcome, hospitalizations — hidden")


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — BioPharma's Data
# ══════════════════════════════════════════════════════════════════════════════
with tab3:
    if "Srikar" in role or "Admin" in role:
        st.subheader("BioPharma Partner — Drug Trial Data")
        st.caption("Table: `biopharma_partner.trial_participants`  ·  Partner Databricks workspace")

        col1, col2 = st.columns([3, 2])
        with col1:
            st.markdown("**Full table (visible to BioPharma only)**")
            st.dataframe(bio_df, use_container_width=True, hide_index=True, height=280)

        with col2:
            st.markdown("**What BioPharma shares into the Clean Room**")
            st.markdown('<div class="info-box">Only these 4 columns are shared — no participant_key.</div>',
                        unsafe_allow_html=True)
            shared_cols = bio_df[["target_condition", "drug_name", "dosage_mg", "trial_response"]].head(8)
            st.dataframe(shared_cols, use_container_width=True, hide_index=True)
            st.caption("📌 `participant_key` and `trial_start_date` are NOT shared")

        st.divider()
        c1, c2, c3 = st.columns(3)
        for col, drug in zip([c1, c2, c3], ["Cardovex", "Gluconix", "Oncovance"]):
            n = len(bio_df[bio_df["drug_name"] == drug])
            rr = bio_df[bio_df["drug_name"] == drug]["trial_response"].eq("Responder").mean()
            col.metric(drug, f"{n} participants", f"{rr*100:.0f}% response rate")

        fig2 = px.bar(
            bio_df.groupby(["drug_name", "trial_response"]).size().reset_index(name="count"),
            x="drug_name", y="count", color="trial_response",
            color_discrete_map={"Responder": "#059669", "Non-Responder": "#EF4444"},
            barmode="group", title="Trial Response by Drug"
        )
        fig2.update_layout(plot_bgcolor="white", paper_bgcolor="white",
                           margin=dict(t=40,b=10,l=0,r=0), height=280,
                           legend=dict(orientation="h", y=1.1))
        st.plotly_chart(fig2, use_container_width=True)

    else:
        st.markdown('<div class="lock-box">'
                    '🔒 <strong>Access Denied</strong><br>'
                    'BioPharma\'s raw trial data is not visible to Geisinger.<br>'
                    'Only aggregated results from approved analyses are accessible.'
                    '</div>', unsafe_allow_html=True)
        st.markdown("")
        st.markdown("**What Geisinger CAN see from BioPharma:**")
        st.dataframe(
            bio_df[["target_condition", "drug_name", "dosage_mg", "trial_response"]].head(6),
            use_container_width=True, hide_index=True
        )
        st.caption("✅ 4 shared columns only  ·  ❌ participant_key, trial_start_date — hidden")


# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — Clean Room Analysis
# ══════════════════════════════════════════════════════════════════════════════
with tab4:
    st.subheader("Running the Approved Analysis")

    col1, col2 = st.columns([3, 2])

    with col1:
        st.markdown("**Approved notebook: `drug_response_by_cohort.py`**")
        st.markdown(
            f'<div style="background:#1E1E2E;border-radius:8px;padding:16px;'
            f'font-family:monospace;font-size:0.78rem;color:#CDD6F4;white-space:pre">'
            f'{APPROVED_QUERY}</div>',
            unsafe_allow_html=True
        )

    with col2:
        st.markdown("**Governance controls**")

        controls = [
            ("✅", "Notebook approved by Geisinger", GEI_COLOR),
            ("✅", "Minimum cell size: n ≥ 5", "#374151"),
            ("✅", "No raw rows returned", "#374151"),
            ("✅", "No patient_key in output", "#374151"),
            ("✅", "Results logged to audit trail", "#374151"),
            ("🔒", "Raw table access: DENIED", "#EF4444"),
            ("🔒", "Ad-hoc queries: BLOCKED", "#EF4444"),
        ]
        for icon, label, color in controls:
            st.markdown(
                f'<div class="step-bar" style="color:{color}">{icon} {label}</div>',
                unsafe_allow_html=True
            )

        st.markdown("")
        if "Nara" in role:
            st.markdown(
                '<div class="warn-box">👤 <strong>You are Geisinger.</strong> '
                'You approved this notebook. Click Run to execute it in the Clean Room.</div>',
                unsafe_allow_html=True
            )
        elif "Srikar" in role:
            st.markdown(
                '<div class="info-box">👤 <strong>You are BioPharma.</strong> '
                'Geisinger has approved your notebook. Click Run to execute the analysis.</div>',
                unsafe_allow_html=True
            )

    st.divider()

    if st.button("▶️  Run Analysis in Clean Room", type="primary", use_container_width=True):
        progress = st.progress(0, text="Initializing Clean Room environment…")
        for pct, msg in [
            (15, "Validating notebook signature…"),
            (30, "Mounting Geisinger shared table (read-only)…"),
            (45, "Mounting BioPharma shared table (read-only)…"),
            (60, "Executing approved query…"),
            (80, "Enforcing minimum cell size (n ≥ 5)…"),
            (90, "Writing results — raw data access blocked…"),
            (100, "✅ Analysis complete — results available to both parties"),
        ]:
            time.sleep(0.4)
            progress.progress(pct, text=msg)

        st.success("Analysis ran successfully. Switch to the **Results & Audit** tab to see output.")
        st.balloons()


# ══════════════════════════════════════════════════════════════════════════════
# TAB 5 — Results & Audit
# ══════════════════════════════════════════════════════════════════════════════
with tab5:
    st.subheader("Results — Visible to Both Parties")
    st.caption("Aggregated only. No individual patient or participant records.")

    # Summary metrics
    c1, c2, c3, c4 = st.columns(4)
    best = results_df.loc[results_df["Response Rate"].idxmax()]
    c1.markdown(
        f'<div class="result-banner"><div class="rb-num">{results_df["Matched Patients"].sum()}</div>'
        f'<div class="rb-lbl">Total Matched Patients</div></div>', unsafe_allow_html=True
    )
    c2.markdown(
        f'<div class="result-banner"><div class="rb-num">{results_df["Response Rate"].mean():.1f}%</div>'
        f'<div class="rb-lbl">Avg Response Rate</div></div>', unsafe_allow_html=True
    )
    c3.markdown(
        f'<div class="result-banner"><div class="rb-num">{best["Drug"]}</div>'
        f'<div class="rb-lbl">Best Performing Drug</div></div>', unsafe_allow_html=True
    )
    c4.markdown(
        f'<div class="result-banner"><div class="rb-num">{best["Response Rate"]}%</div>'
        f'<div class="rb-lbl">Peak Response Rate ({best["Condition"][:8]}…)</div></div>',
        unsafe_allow_html=True
    )

    st.markdown("")

    col1, col2 = st.columns([2, 3])
    with col1:
        st.markdown("**Full results table**")
        st.dataframe(results_df, use_container_width=True, hide_index=True)

    with col2:
        fig3 = px.bar(
            results_df, x="Drug", y="Response Rate", color="Condition",
            facet_col="Dosage (mg)", barmode="group",
            color_discrete_map={
                "Heart Failure": GEI_COLOR,
                "Type 2 Diabetes": BIO_COLOR,
                "Non-Small Cell Lung Cancer": CR_COLOR,
            },
            title="Drug Response Rate by Condition & Dosage",
            text="Response Rate",
        )
        fig3.update_traces(texttemplate="%{text}%", textposition="outside")
        fig3.update_layout(plot_bgcolor="white", paper_bgcolor="white",
                           margin=dict(t=50, b=10, l=0, r=0), height=340,
                           showlegend=True,
                           legend=dict(orientation="h", y=-0.15))
        st.plotly_chart(fig3, use_container_width=True)

    st.divider()
    st.subheader("🛡️ Audit Trail — Unity Catalog")
    st.caption("Every action inside the Clean Room is logged automatically. Neither party can delete this log.")

    for ts, user, action in AUDIT_LOG:
        color = GEI_COLOR if "narasimha" in user else BIO_COLOR if "srikar" in user else "#6B7280"
        st.markdown(
            f'<div class="audit-row">'
            f'<span class="audit-ts">{ts}</span>'
            f'<span class="audit-user" style="color:{color}">{user}</span>'
            f'&nbsp;&nbsp;{action}'
            f'</div>',
            unsafe_allow_html=True
        )

    st.divider()
    st.markdown("**What neither party can do in this Clean Room:**")
    cannots = [
        "Run a query not in the approved notebook list",
        "SELECT * from the other party's raw table",
        "Export individual patient or participant records",
        "See the other party's column values outside the analysis",
        "Modify or delete the audit log",
    ]
    c1, c2 = st.columns(2)
    for i, item in enumerate(cannots):
        (c1 if i % 2 == 0 else c2).markdown(f"🔒 {item}")
