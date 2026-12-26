import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
df = pd.read_csv("dashboard_data.csv", parse_dates=["date"])

st.title("Zippto Night Owl: are night orders making money?")

cities = st.sidebar.multiselect("City", sorted(df.city.unique()), sorted(df.city.unique()))
period = st.sidebar.radio("Period", ["Since launch (28 Sep)", "All 16 weeks"])
slots = st.sidebar.multiselect("Night or day", ["night", "day"], ["night", "day"])

f = df[df.city.isin(cities) & df.slot.isin(slots)]
if period.startswith("Since"):
    f = f[f.date >= "2026-09-28"]
if f.empty:
    st.info("Select at least one city and one of night or day.")
    st.stop()

def summary(by):
    g = f.groupby(by)[["orders", "gmv", "on_time", "margin", "store_cost"]].sum()
    return pd.DataFrame({
        "Orders": g.orders,
        "Average order value (Rs)": g.gmv / g.orders,
        "On time %": 100 * g.on_time / g.orders,
        "Margin per order (Rs)": (g.margin - g.store_cost) / g.orders,
    }).round(2)

table = summary("slot")
for col, (slot, row) in zip(st.columns(len(table)), table.iterrows()):
    col.metric(f"{slot.title()} margin per order", f"Rs {row['Margin per order (Rs)']:.2f}")
st.dataframe(table, width="stretch")

st.subheader("Margin per order by city (Rs)")
st.bar_chart(summary(["city", "slot"])["Margin per order (Rs)"].unstack(), stack=False)

st.subheader("Orders per day")
st.line_chart(f.pivot_table(index="date", columns="slot", values="orders", aggfunc="sum"))

st.caption("Cleaned, delivered orders. Night is 00:00 to 04:00 IST. Night margin includes store cost. "
           "Refunds are not deducted from margin.")
