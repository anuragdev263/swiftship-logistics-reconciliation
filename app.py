import json
import pandas as pd
import streamlit as st

from pipeline import (
    DB_PATH,
    connect,
    init_db,
    run_pipeline,
    get_summary,
    get_exceptions,
    record_exception_action,
    get_exception_action_status,
    get_action_history,
)


# ---------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------
st.set_page_config(
    page_title="SwiftShip | FDE Control Tower",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)


# Create any newly introduced tables when the app starts, including
# when an existing database file is already present.
init_db()


# ---------------------------------------------------------------------
# Theme selection
# ---------------------------------------------------------------------
with st.sidebar:
    st.title("SwiftShip")
    st.caption("Operations Control Tower")
    theme_choice = st.radio(
        "Appearance",
        options=["Dark", "Light"],
        horizontal=True,
        index=0,
    )

dark_mode = theme_choice == "Dark"

if dark_mode:
    palette = {
        "page": "#0B1220",
        "surface": "#162235",
        "surface_alt": "#111C2E",
        "sidebar": "#101A2B",
        "text": "#E6EDF5",
        "muted": "#A9B8CA",
        "border": "#2A3A50",
        "accent": "#38BDF8",
        "input": "#162235",
        "button": "#123B52",
        "button_hover": "#18516D",
        "link": "#7DD3FC",
    }
    dataframe_theme = "dark"
else:
    palette = {
        "page": "#F4F7FB",
        "surface": "#FFFFFF",
        "surface_alt": "#EDF2F8",
        "sidebar": "#E8EEF6",
        "text": "#172334",
        "muted": "#526277",
        "border": "#D5DEE9",
        "accent": "#0284C7",
        "input": "#FFFFFF",
        "button": "#DCEFF9",
        "button_hover": "#C7E7F7",
        "link": "#0369A1",
    }
    dataframe_theme = "light"


# ---------------------------------------------------------------------
# Styling. CSS is only used for presentation; KPI values are rendered
# with Streamlit's native st.metric component (not raw HTML).
# ---------------------------------------------------------------------
st.markdown(
    f"""
    <style>
    :root {{
        color-scheme: {"dark" if dark_mode else "light"};
    }}

    .stApp {{
        background: {palette["page"]};
        color: {palette["text"]};
    }}

    [data-testid="stHeader"] {{
        background: {palette["page"]};
    }}

    [data-testid="stSidebar"] {{
        background: {palette["sidebar"]};
        border-right: 1px solid {palette["border"]};
    }}

    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {{
        color: {palette["text"]} !important;
    }}

    .block-container {{
        max-width: 1480px;
        padding-top: 1.7rem;
        padding-bottom: 2.5rem;
    }}

    h1, h2, h3 {{
        color: {palette["text"]} !important;
        letter-spacing: -0.02em;
    }}

    p, li, label, [data-testid="stCaptionContainer"] {{
        color: {palette["muted"]};
    }}

    [data-testid="stMetric"] {{
        background: {palette["surface"]};
        border: 1px solid {palette["border"]};
        border-top: 4px solid {palette["accent"]};
        border-radius: 12px;
        padding: 18px 20px;
        min-height: 118px;
        box-shadow: 0 3px 12px rgba(0, 0, 0, {"0.16" if dark_mode else "0.05"});
    }}

    [data-testid="stMetricLabel"] {{
        color: {palette["muted"]} !important;
        font-size: 0.88rem;
        font-weight: 600;
    }}

    [data-testid="stMetricValue"] {{
        color: {palette["text"]} !important;
        font-size: 1.85rem;
        font-weight: 750;
    }}

    [data-testid="stMetricDelta"] {{
        color: {palette["muted"]} !important;
    }}

    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div,
    div[data-baseweb="textarea"] > div {{
        background: {palette["input"]};
        border-color: {palette["border"]};
        color: {palette["text"]};
    }}

    div[data-baseweb="tag"] {{
        background: {palette["surface_alt"]};
        border: 1px solid {palette["border"]};
    }}

    .stButton > button {{
        background: {palette["button"]};
        color: {palette["text"]};
        border: 1px solid {palette["border"]};
        border-radius: 8px;
        font-weight: 600;
        min-height: 2.5rem;
    }}

    .stButton > button:hover {{
        background: {palette["button_hover"]};
        border-color: {palette["accent"]};
        color: {palette["text"]};
    }}

    [data-testid="stDataFrame"] {{
        border: 1px solid {palette["border"]};
        border-radius: 9px;
        overflow: hidden;
    }}

    [data-testid="stExpander"] {{
        background: {palette["surface_alt"]};
        border: 1px solid {palette["border"]};
        border-radius: 9px;
    }}

    hr {{
        border-color: {palette["border"]};
    }}

    a {{
        color: {palette["link"]} !important;
    }}

    *:focus-visible {{
        outline: 2px solid {palette["accent"]} !important;
        outline-offset: 2px;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------
# Header and pipeline controls
# ---------------------------------------------------------------------
st.title("📦 SwiftShip | Operations Control Tower")
st.caption(
    "Forward Deployed Engineering · Reconciliation and exception monitoring"
)

with st.sidebar:
    st.divider()
    st.header("Control filters")
    run_again = st.button(
        "Run / re-run reconciliation",
        width="stretch",
        type="primary",
    )
    st.caption(
        "Seed data is synthetic and included for assignment demonstration."
    )

if run_again:
    with st.spinner("Running reconciliation pipeline..."):
        run_pipeline()
    st.success("Pipeline completed. Existing records were not duplicated.")

if not DB_PATH.exists():
    with st.spinner("Loading sample systems and reconciling records..."):
        run_pipeline()
    st.success("Sample data loaded and reconciled.")


# ---------------------------------------------------------------------
# Load dashboard data
# ---------------------------------------------------------------------
summary = get_summary() or {}
exceptions = get_exceptions() or []
df = pd.DataFrame(exceptions)

if df.empty:
    st.info("No exceptions found. Run the pipeline to load sample data.")
    st.stop()

required_columns = {
    "carrier",
    "customer_tier",
    "exception_type",
    "order_id",
    "impact_usd",
    "summary",
}
missing_columns = required_columns.difference(df.columns)

if missing_columns:
    st.error(
        "The exceptions data is missing required columns: "
        + ", ".join(sorted(missing_columns))
    )
    st.stop()

# Ensure numeric impact values are safe for display and aggregation.
df["impact_usd"] = pd.to_numeric(df["impact_usd"], errors="coerce").fillna(0.0)


# ---------------------------------------------------------------------
# KPI cards
# ---------------------------------------------------------------------
st.subheader("Operational performance")

kpi1, kpi2, kpi3, kpi4 = st.columns(4)

kpi1.metric(
    label="Total $ at risk",
    value=f"${float(summary.get('risk_usd', 0) or 0):,.2f}",
)
kpi2.metric(
    label="SLA breaches",
    value=int(summary.get("sla_breaches", 0) or 0),
)
kpi3.metric(
    label="Billing overcharges",
    value=int(summary.get("overcharges", 0) or 0),
)
kpi4.metric(
    label="Quarantined records",
    value=int(summary.get("quarantined", 0) or 0),
)

st.divider()


# ---------------------------------------------------------------------
# Filters
# ---------------------------------------------------------------------
st.subheader("Filter exceptions")

filter1, filter2, filter3 = st.columns(3)

carriers = sorted(
    str(value)
    for value in df["carrier"].dropna().unique()
    if str(value).strip()
)
tiers = sorted(
    str(value)
    for value in df["customer_tier"].dropna().unique()
    if str(value).strip()
)
exception_types = sorted(
    str(value)
    for value in df["exception_type"].dropna().unique()
    if str(value).strip()
)

selected_carriers = filter1.multiselect(
    "Carrier",
    options=carriers,
    default=carriers,
)
selected_tiers = filter2.multiselect(
    "Customer tier",
    options=tiers,
    default=tiers,
)
selected_types = filter3.multiselect(
    "Exception type",
    options=exception_types,
    default=exception_types,
)

# Keep records with unknown customer tier visible. These can represent
# orphan or conflict records and should not disappear from the dashboard.
tier_match = (
    df["customer_tier"].astype("string").isin(selected_tiers)
    | df["customer_tier"].isna()
)

filtered = df[
    df["carrier"].astype("string").isin(selected_carriers)
    & tier_match
    & df["exception_type"].astype("string").isin(selected_types)
].copy()


# ---------------------------------------------------------------------
# Exceptions table
# ---------------------------------------------------------------------
st.subheader("Exceptions requiring action")
st.caption(f"Showing {len(filtered)} of {len(df)} exception records.")

if filtered.empty:
    st.info("No exceptions match the selected filters.")
else:
    display_columns = [
        "exception_type",
        "order_id",
        "carrier",
        "customer_tier",
        "impact_usd",
        "summary",
    ]
    display_df = filtered[display_columns].copy()
    display_df["impact_usd"] = display_df["impact_usd"].map(
        lambda value: f"${value:,.2f}"
    )
    st.dataframe(
        display_df,
        hide_index=True,
        width="stretch",
    )


# ---------------------------------------------------------------------
# Exception record explorer
# ---------------------------------------------------------------------
st.subheader("Exception record explorer")

if filtered.empty:
    st.info("Select different filters to explore an exception record.")
else:
    # Use positional selection so duplicate labels cannot overwrite records.
    records = [row for _, row in filtered.iterrows()]
    labels = [
        (
            f"{row.get('exception_type', 'Unknown')} · "
            f"{row.get('order_id', 'Unknown order')} · "
            f"${float(row.get('impact_usd', 0) or 0):,.2f}"
        )
        for row in records
    ]

    selected_index = st.selectbox(
        "Select an exception",
        options=range(len(labels)),
        format_func=lambda index: labels[index],
    )
    record = records[selected_index]

    details = {}
    raw_details = record.get("details_json", "{}")
    try:
        if isinstance(raw_details, str):
            details = json.loads(raw_details) if raw_details.strip() else {}
        elif isinstance(raw_details, dict):
            details = raw_details
    except (json.JSONDecodeError, TypeError):
        details = {}

    if not isinstance(details, dict):
        details = {}

    left, right = st.columns(2)

    with left:
        st.markdown("**ERP order**")
        st.json(details.get("order", {}))

        st.markdown("**Tracking events**")
        tracking_df = pd.DataFrame(details.get("tracking_events", []))
        if tracking_df.empty:
            st.caption("No tracking-event details available.")
        else:
            st.dataframe(
                tracking_df,
                hide_index=True,
                width="stretch",
        )

    with right:
        st.markdown("**Invoice ledger**")
        invoice_df = pd.DataFrame(details.get("invoices", []))
        if invoice_df.empty:
            st.caption("No invoice details available.")
        else:
            st.dataframe(
                invoice_df,
                hide_index=True,
                width="stretch",
        )

        st.markdown("**Exception rationale**")
        st.write(record.get("summary", "No rationale provided."))

        st.metric(
            "Calculated financial impact",
            f"${float(record.get('impact_usd', 0) or 0):,.2f}",
        )

    # -------------------------------------------------------------
    # Operational actions and persistent audit history
    # -------------------------------------------------------------
    st.markdown("### Exception actions")

    exception_key = str(record.get("exception_key", ""))
    order_id = record.get("order_id")
    current_action_state = get_exception_action_status(exception_key)
    current_status = current_action_state["status"]

    status_col, updated_col = st.columns([1, 2])
    status_col.info(f"**Current workflow status:** {current_status}")
    if current_action_state["updated_at"]:
        updated_col.caption(
            f"Last action recorded: {current_action_state['updated_at']}"
        )
    else:
        updated_col.caption("No operational action has been recorded yet.")

    action_note = st.text_input(
        "Action note (optional)",
        placeholder="Add a short reason or next step...",
        key=f"action_note_{exception_key}",
    )

    action1, action2, action3 = st.columns(3)

    if action1.button(
        "Approve Dispute",
        key=f"approve_dispute_{exception_key}",
        width="stretch",
    ):
        record_exception_action(
            exception_key,
            order_id,
            "Approve Dispute",
            action_note,
        )
        st.success("Dispute approval saved to the audit history.")
        st.rerun()

    if action2.button(
        "Mark Resolved",
        key=f"mark_resolved_{exception_key}",
        width="stretch",
    ):
        record_exception_action(
            exception_key,
            order_id,
            "Mark Resolved",
            action_note,
        )
        st.success("Exception marked as resolved.")
        st.rerun()

    if action3.button(
        "Escalate",
        key=f"escalate_{exception_key}",
        width="stretch",
    ):
        record_exception_action(
            exception_key,
            order_id,
            "Escalate",
            action_note,
        )
        st.warning("Exception escalation saved.")
        st.rerun()

    st.markdown("**Action history / audit log**")
    action_history = get_action_history(exception_key)
    if action_history:
        history_df = pd.DataFrame(action_history)
        history_df = history_df.rename(
            columns={
                "action": "Action",
                "previous_status": "Previous status",
                "new_status": "New status",
                "note": "Note",
                "acted_at": "Timestamp (UTC)",
            }
        )
        st.dataframe(
            history_df,
            hide_index=True,
            width="stretch",
        )
    else:
        st.caption("No actions recorded for this exception yet.")


# ---------------------------------------------------------------------
# Carrier impact chart
# ---------------------------------------------------------------------
st.divider()
st.subheader("Impact by carrier")

if filtered.empty:
    st.info("No carrier impact to display for the selected filters.")
else:
    carrier_impact = (
        filtered.groupby("carrier", dropna=False)["impact_usd"]
        .sum()
        .sort_values(ascending=False)
    )
    carrier_impact.index = carrier_impact.index.fillna("Unknown carrier")
    st.bar_chart(carrier_impact)


# ---------------------------------------------------------------------
# Top three operational fixes (ranked by actual financial exposure)
# ---------------------------------------------------------------------
st.divider()
st.subheader("Top three operational fixes")
st.caption(
    "Ranked using the full exception dataset, not the current dashboard filters. "
    "Each amount is calculated from exception impact values in the database."
)

# Map each detected exception category to an operational action.
# The amounts below are calculated from the actual exception records; the
# descriptions are recommendations, not manually entered financial estimates.
fix_recommendations = {
    "billing overcharge": (
        "Strengthen invoice validation and carrier dispute checks",
        "Compare every carrier invoice with the contracted charge and block "
        "charges for cancelled or duplicate shipments before payment.",
    ),
    "sla breach": (
        "Introduce proactive SLA monitoring and delivery escalation",
        "Monitor promised delivery windows and escalate at-risk Enterprise "
        "shipments before they become SLA breaches.",
    ),
    "stalled shipment": (
        "Add tracking-inactivity alerts and carrier follow-up",
        "Alert operations when an in-transit shipment has no tracking update "
        "for more than 48 hours, then request a carrier status update.",
    ),
    "orphan / conflict": (
        "Improve cross-system ID and status validation",
        "Validate order IDs and status transitions when tracking and invoice "
        "records arrive, and route unmatched records for investigation.",
    ),
    "orphan/conflict": (
        "Improve cross-system ID and status validation",
        "Validate order IDs and status transitions when tracking and invoice "
        "records arrive, and route unmatched records for investigation.",
    ),
}

fix_ranking = (
    df.groupby("exception_type", dropna=False)
    .agg(
        financial_exposure_usd=("impact_usd", "sum"),
        exception_count=("impact_usd", "size"),
    )
    .reset_index()
)

fix_ranking["exception_type"] = fix_ranking["exception_type"].fillna("Unknown")
fix_ranking["financial_exposure_usd"] = pd.to_numeric(
    fix_ranking["financial_exposure_usd"], errors="coerce"
).fillna(0.0)
fix_ranking = fix_ranking.sort_values(
    "financial_exposure_usd", ascending=False
).head(3).reset_index(drop=True)

if fix_ranking.empty:
    st.info("There is not enough exception data to rank operational fixes.")
else:
    for rank, row in fix_ranking.iterrows():
        exception_name = str(row["exception_type"])
        recommendation = fix_recommendations.get(
            exception_name.strip().casefold(),
            (
                f"Investigate and reduce {exception_name.lower()} exceptions",
                "Review the underlying records, identify the recurring cause, "
                "and add a validation or monitoring control to prevent recurrence.",
            ),
        )
        fix_title, fix_description = recommendation

        with st.container(border=True):
            rank_col, detail_col, amount_col = st.columns([0.7, 3.3, 1.4])
            rank_col.markdown(f"### #{rank + 1}")
            detail_col.markdown(f"**{fix_title}**")
            detail_col.caption(
                f"Based on {int(row['exception_count'])} "
                f"{exception_name.lower()} exception(s)."
            )
            detail_col.write(fix_description)
            amount_col.metric(
                "Exposure identified",
                f"${float(row['financial_exposure_usd']):,.2f}",
            )

    st.caption(
        "These figures represent identified exposure in the sample dataset, "
        "not guaranteed future savings. Actual recovery depends on investigation, "
        "carrier acceptance, and operational changes."
    )


# ---------------------------------------------------------------------
# Quarantine queue
# ---------------------------------------------------------------------
st.divider()
st.subheader("Quarantine queue")

try:
    with connect() as con:
        quarantine_df = pd.read_sql_query(
            """
            SELECT source, reason, raw_record, quarantined_at
            FROM quarantine
            ORDER BY quarantined_at DESC
            """,
            con,
        )
except Exception as exc:
    st.error(f"Could not load the quarantine queue: {exc}")
    quarantine_df = pd.DataFrame(
        columns=["source", "reason", "raw_record", "quarantined_at"]
    )

def render_quarantine_table(data: pd.DataFrame) -> None:
    """Render a quarantine table using the dashboard's selected palette.

    Streamlit's dataframe canvas uses its own theme and can look brown/grey
    even when the rest of the dashboard is navy or light. A pandas Styler
    passed to st.table renders ordinary HTML table cells, so the selected
    palette is applied consistently in both appearance modes.
    """
    styled = (
        data.style
        .set_properties(
            **{
                "background-color": palette["surface"],
                "color": palette["text"],
                "border-color": palette["border"],
                "white-space": "normal",
            }
        )
        .set_table_styles(
            [
                {
                    "selector": "table",
                    "props": [
                        ("width", "100%"),
                        ("border-collapse", "collapse"),
                        ("border", f"1px solid {palette['border']}"),
                    ],
                },
                {
                    "selector": "th",
                    "props": [
                        ("background-color", palette["surface_alt"]),
                        ("color", palette["text"]),
                        ("font-weight", "600"),
                        ("border", f"1px solid {palette['border']}"),
                        ("padding", "0.55rem 0.7rem"),
                        ("text-align", "left"),
                    ],
                },
                {
                    "selector": "td",
                    "props": [
                        ("border", f"1px solid {palette['border']}"),
                        ("padding", "0.55rem 0.7rem"),
                        ("vertical-align", "top"),
                    ],
                },
            ]
        )
    )
    st.table(styled)


if quarantine_df.empty:
    st.success("No records currently in quarantine.")
else:
    st.caption(f"{len(quarantine_df)} record(s) require inspection.")

    render_quarantine_table(
        quarantine_df[["source", "reason", "quarantined_at"]]
    )

    with st.expander("Inspect raw quarantined records"):
        render_quarantine_table(quarantine_df)

st.caption("SwiftShip FDE · Reconciliation and exception monitoring")
