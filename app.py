"""Zippto Night Owl dashboard - Streamlit.  Run: streamlit run app.py"""
import pandas as pd, streamlit as st, plotly.express as px
st.set_page_config(page_title="Zippto Night Owl", layout="wide")
@st.cache_data
def load():
    d = pd.read_csv("outputs/orders_clean_with_margin.csv.gz", parse_dates=["order_date"])
    d["period"] = d.since_launch.map({1: "Since launch (wk 9-16)", 0: "Pre-launch (wk 1-8)"})
    return d
d = load()
st.title("🦉 Zippto Night Owl — are late-night orders making or losing money?")
with st.sidebar:
    st.header("Filters")
    per = st.multiselect("Period", sorted(d.period.unique()), default=["Since launch (wk 9-16)"])
    city = st.multiselect("City", sorted(d.city.unique()), default=sorted(d.city.unique()))
    band = st.multiselect("Hour band", sorted(d.hour_band.unique()), default=sorted(d.hour_band.unique()))
    wk = st.slider("Week", 1, int(d.week_no.max()), (1, int(d.week_no.max())))
    grp = st.multiselect("Experiment group", sorted(d.experiment_group.unique()), default=sorted(d.experiment_group.unique()))
f = d[d.period.isin(per) & d.city.isin(city) & d.hour_band.isin(band) & d.week_no.between(*wk) & d.experiment_group.isin(grp)]
if f.empty: st.warning("No data for this filter"); st.stop()
night = f[f.day_night == "night"]
rep = night.groupby("customer_id").size(); rep = 100 * (rep >= 2).mean() if len(rep) else 0
c = st.columns(7)
c[0].metric("Orders", f"{len(f):,}"); c[1].metric("GMV (₹)", f"{f.gmv.sum()/1e6:,.2f} M")
c[2].metric("Net GMV (₹)", f"{(f.gmv.sum()-f.refund_amt.sum())/1e6:,.2f} M"); c[3].metric("AOV (₹)", f"{f.gmv.mean():,.0f}")
c[4].metric("Margin / order (₹)", f"{f.contribution_margin.mean():,.1f}"); c[5].metric("On-time %", f"{100*f.on_time.mean():.1f}%")
c[6].metric("Night repeat %", f"{rep:.1f}%")
t1, t2, t3, t4 = st.tabs(["Overview", "Unit economics", "Experiment", "Drill-down"])
with t1:
    a, b = st.columns(2)
    w = f.groupby(["week_no", "day_night"]).agg(orders=("order_id", "size")).reset_index()
    a.plotly_chart(px.bar(w, x="week_no", y="orders", color="day_night", title="Orders by week"), width="stretch")
    h = f.groupby("hour_ist").agg(orders=("order_id", "size"), margin=("contribution_margin", "mean")).reset_index()
    b.plotly_chart(px.bar(h, x="hour_ist", y="margin", title="Margin per order by IST hour (₹)", color="margin", color_continuous_scale="RdYlGn"), width="stretch")
    cg = f.groupby(["city", "day_night"]).agg(net_gmv=("gmv", "sum"), refunds=("refund_amt", "sum")).reset_index()
    cg["net_gmv"] -= cg.refunds
    a.plotly_chart(px.bar(cg, x="city", y="net_gmv", color="day_night", title="Net GMV by city"), width="stretch")
    ot = f.groupby(["week_no", "day_night"]).on_time.mean().mul(100).reset_index()
    b.plotly_chart(px.line(ot, x="week_no", y="on_time", color="day_night", markers=True, title="On-time % by week"), width="stretch")
with t2:
    ue = f.groupby(["city", "day_night"]).agg(orders=("order_id", "size"), aov=("gmv", "mean"), net_revenue=("net_revenue", "mean"),
          rider=("rider_cost", "mean"), packaging=("packaging_cost", "mean"), store=("store_cost", "mean"),
          margin_per_order=("contribution_margin", "mean"), total_margin=("contribution_margin", "sum")).round(1).reset_index()
    st.dataframe(ue, width="stretch")
    st.plotly_chart(px.bar(ue, x="city", y="margin_per_order", color="day_night", barmode="group", title="Contribution margin per order (₹)"), width="stretch")
    st.caption("Net revenue = 22% × (GMV − discount) + delivery fee. Night store cost ₹2,300 × 16 night stores × 56 nights spread over each city's night orders.")
with t3:
    pl = d[(d.since_launch == 1) & (d.day_night == "night") & d.experiment_group.isin(["control", "free_delivery"]) & d.city.isin(city)]
    users = {"control": 20902, "free_delivery": 21098}
    e = pl.groupby(["week_no", "experiment_group"]).size().reset_index(name="orders")
    e["orders_per_user"] = e.orders / e.experiment_group.map(users)
    st.plotly_chart(px.line(e, x="week_no", y="orders_per_user", color="experiment_group", markers=True, title="Night orders per assigned user by week (novelty check)"), width="stretch")
    s = pl.groupby("experiment_group").agg(night_orders=("order_id", "size"), aov=("gmv", "mean"), margin_per_order=("contribution_margin", "mean")).reset_index()
    s["orders_per_user"] = s.night_orders / s.experiment_group.map(users)
    st.dataframe(s.round(3), width="stretch")
with t4:
    lvl = st.radio("Drill from", ["city", "store_id", "hour_ist", "order_date"], horizontal=True)
    dd = f.groupby(lvl).agg(orders=("order_id", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"), margin_per_order=("contribution_margin", "mean"),
          on_time_pct=("on_time", "mean")).reset_index()
    dd["on_time_pct"] *= 100
    st.dataframe(dd.round(2), width="stretch")
