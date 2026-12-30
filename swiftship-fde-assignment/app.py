import json
import pandas as pd
import streamlit as st
from pipeline import DB_PATH, connect, run_pipeline, get_summary, get_exceptions

st.set_page_config(page_title="SwiftShip | FDE Control Tower",page_icon="📦",layout="wide")
st.markdown("""
<style>
.block-container{padding-top:1.5rem;max-width:1450px}
[data-testid="stMetric"]{background:#f7f9fc;border:1px solid #e5eaf1;padding:16px;border-radius:12px}
h1,h2,h3{letter-spacing:-.02em}
</style>
""",unsafe_allow_html=True)

st.title("SwiftShip | Operations Control Tower")
st.caption("Forward Deployed Engineering · Reconciliation and exception monitoring")
if not DB_PATH.exists():
    with st.spinner("Loading the sample systems and reconciling records..."):
        stats=run_pipeline()
    st.success("Sample data loaded and reconciled.")

with st.sidebar:
    st.header("Control filters")
    if st.button("Run / re-run reconciliation",use_container_width=True):
        stats=run_pipeline()
        st.success("Pipeline completed. Existing records were not duplicated.")
    st.caption("Seed data is synthetic and included for assignment demonstration.")

summary=get_summary()
exceptions=get_exceptions()
df=pd.DataFrame(exceptions)
if df.empty:
    st.info("No exceptions found. Run the pipeline to load sample data.")
    st.stop()

c1,c2,c3,c4=st.columns(4)
c1.metric("Total $ at risk",f"${summary['risk_usd']:,.2f}")
c2.metric("SLA breaches",summary["sla_breaches"])
c3.metric("Billing overcharges",summary["overcharges"])
c4.metric("Quarantined records",summary["quarantined"])

st.divider()
f1,f2,f3=st.columns(3)
carriers=sorted([x for x in df["carrier"].dropna().unique() if x])
tiers=sorted([x for x in df["customer_tier"].dropna().unique() if x])
types=sorted(df["exception_type"].unique())
selected_carriers=f1.multiselect("Carrier",carriers,default=carriers)
selected_tiers=f2.multiselect("Customer tier",tiers,default=tiers)
selected_types=f3.multiselect("Exception type",types,default=types)
filtered=df[df["carrier"].isin(selected_carriers) & df["customer_tier"].isin(selected_tiers) & df["exception_type"].isin(selected_types)]

st.subheader("Exceptions requiring action")
display=filtered[["exception_type","order_id","carrier","customer_tier","impact_usd","summary"]].copy()
display["impact_usd"]=display["impact_usd"].map(lambda x:f"${x:,.2f}")
st.dataframe(display,hide_index=True,use_container_width=True)

st.subheader("Exception record explorer")
if not filtered.empty:
    labels={f"{r['exception_type']} · {r['order_id']} · ${r['impact_usd']:,.2f}":r for _,r in filtered.iterrows()}
    chosen=st.selectbox("Select an exception",list(labels.keys()))
    record=labels[chosen]
    details=json.loads(record["details_json"])
    left,right=st.columns(2)
    with left:
        st.markdown("**ERP order**")
        st.json(details.get("order",{}))
        st.markdown("**Tracking events**")
        st.dataframe(pd.DataFrame(details.get("tracking_events",[])),hide_index=True,use_container_width=True)
    with right:
        st.markdown("**Invoice ledger**")
        st.dataframe(pd.DataFrame(details.get("invoices",[])),hide_index=True,use_container_width=True)
        st.markdown("**Exception rationale**")
        st.write(record["summary"])
        st.metric("Calculated financial impact",f"${record['impact_usd']:,.2f}")

st.divider()
st.subheader("Impact by carrier")
carrier_impact=filtered.groupby("carrier",dropna=False)["impact_usd"].sum().sort_values(ascending=False)
st.bar_chart(carrier_impact)
with connect() as con:
    qdf=pd.read_sql_query("SELECT source,reason,raw_record,quarantined_at FROM quarantine ORDER BY quarantined_at DESC",con)
st.subheader("Quarantine queue")
if qdf.empty:
    st.success("No records currently in quarantine.")
else:
    st.dataframe(qdf[["source","reason","quarantined_at"]],hide_index=True,use_container_width=True)
    with st.expander("Inspect raw quarantined records"):
        st.dataframe(qdf,hide_index=True,use_container_width=True)
