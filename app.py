import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")


@st.cache_data
def load():
    return pd.read_csv("dashboard_orders.csv.gz")


df = load()
st.title("Zippto Night Owl: are night orders making money?")


def pick(label, column):
    options = sorted(df[column].dropna().unique())
    return st.sidebar.multiselect(label, options, placeholder="All")


filters = {"city": pick("City", "city"), "band": pick("Hour band", "band"),
           "group": pick("Experiment group", "group")}
weeks = sorted(df.week.unique())
start, end = st.sidebar.select_slider("Week starting", weeks, value=("2026-09-28", weeks[-1]))

f = df[df.week.between(start, end)]
for column, chosen in filters.items():
    if chosen:
        f = f[f[column].isin(chosen)]
if f.empty:
    st.info("No orders match these filters.")
    st.stop()


def metrics(data):
    orders_per_customer = data.cust.value_counts()
    return {"Orders": len(data), "GMV (Rs)": round(data.gmv.sum()),
            "AOV (Rs)": round(data.gmv.mean(), 2),
            "Margin per order (Rs)": round((data.cm - data.store_cost).mean(), 2),
            "Repeat rate %": round(100 * (orders_per_customer >= 2).mean(), 2),
            "On time %": round(100 * data.on_time.mean(), 2)}


for col, (name, value) in zip(st.columns(6), metrics(f).items()):
    col.metric(name, f"{value:,}")


def table(by):
    return pd.DataFrame({key: metrics(g) for key, g in f.groupby(by)}).T


st.subheader("By hour band")
st.dataframe(table("band"), width="stretch")
st.subheader("Margin per order by city (Rs)")
city_data = table("city").reset_index()
city_data = city_data.rename(columns={"index": "City", "Margin per order (Rs)": "Margin"})
city_data = city_data[["City", "Margin"]]
st.vega_lite_chart(city_data, {
    "mark": "bar",
    "encoding": {
        "x": {"field": "City", "type": "nominal"},
        "y": {"field": "Margin", "type": "quantitative", "scale": {"zero": True}},
    },
}, width="stretch")
st.dataframe(city_data, hide_index=True)
st.subheader("Weekly trend")
weekly = table("week")
st.line_chart(weekly["Orders"])
st.line_chart(weekly["Margin per order (Rs)"])

st.subheader("Drill down: city to store")
city = st.selectbox("Choose a city", sorted(f.city.unique()))
store_rows = f[f.city == city]
st.dataframe(pd.DataFrame({k: metrics(g) for k, g in store_rows.groupby("store_id")}).T,
             width="stretch")

st.caption("Cleaned, delivered orders. Night is 00:00 to 04:00 IST. Night margin includes store cost, "
           "shared across that city and week's night orders. Refunds are not deducted from margin. "
           "Repeat rate: customers with 2 or more orders within the current filters.")
