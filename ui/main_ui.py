
import streamlit as st
import pandas as pd
import json
from utils.calculator import compute_bill
from utils.db_utils import init_db, seed_menu, get_menu, create_order, get_sales_summary
import os

DB_PATH = os.path.join("db", "restaurant.db")
DATA_DIR = os.path.join("data")
MENU_CSV = os.path.join(DATA_DIR, "menu.csv")

st.set_page_config(page_title="Restaurant Billing", page_icon="🍽️", layout="wide")

@st.cache_resource
def get_db():
    conn = init_db(DB_PATH)
    # Seed menu from CSV on first launch
    if os.path.exists(MENU_CSV):
        df = pd.read_csv(MENU_CSV)
        seed_rows = [(r["name"], r.get("category","General"), float(r["price"]), float(r.get("gst_rate",0.05))) for _, r in df.iterrows()]
        seed_menu(conn, seed_rows)
    return conn

conn = get_db()

st.title("🍽️ Restaurant Billing System")
tab1, tab2, tab3 = st.tabs(["🧾 New Bill", "📊 Reports", "🧰 Admin"])

with tab1:
    left, right = st.columns([3,2], gap="large")
    with left:
        st.subheader("Order Builder")
        mode = st.radio("Mode", ["Dine-In", "Takeaway"], horizontal=True)
        menu = get_menu(conn)
        menu_df = pd.DataFrame(menu)
        if menu_df.empty:
            st.warning("Menu is empty. Go to Admin > Upload Menu to add items.")
        else:
            st.dataframe(menu_df, use_container_width=True, height=250)

        st.markdown("#### Add Items")
        order_items = st.session_state.get("order_items", [])
        item_names = [m["name"] for m in menu]
        selected = st.selectbox("Select item", ["-- choose --"] + item_names)
        qty = st.number_input("Qty", min_value=1, max_value=50, value=1, step=1)
        if st.button("Add Item"):
            if selected == "-- choose --":
                st.error("No item selected (Edge Case). Please choose an item.")
            else:
                found = next(m for m in menu if m["name"] == selected)
                order_items.append({"name": found["name"], "price": float(found["price"]), "qty": int(qty), "gst_rate": float(found["gst_rate"])})
                st.session_state["order_items"] = order_items

        if order_items:
            st.markdown("#### Current Items")
            st.table(pd.DataFrame(order_items))
            if st.button("Clear Items"):
                st.session_state["order_items"] = []

    with right:
        st.subheader("Bill Details")
        discount = st.slider("Discount (%)", 0, 50, 0)
        payment_method = st.selectbox("Payment Method", ["Cash","Card","UPI"])
        items = st.session_state.get("order_items", [])
        bill = compute_bill(items, discount_percent=discount) if items else {
            "subtotal": 0.0, "gst": 0.0, "gross": 0.0,
            "discount_percent": discount, "discount_amount": 0.0, "total_payable": 0.0
        }
        st.metric("Subtotal", f"₹{bill['subtotal']:.2f}")
        st.metric("GST", f"₹{bill['gst']:.2f}")
        st.metric("Discount", f"₹{bill['discount_amount']:.2f}")
        st.metric("Total", f"₹{bill['total_payable']:.2f}")

        if st.button("Finalize & Save Bill", type="primary", disabled=len(items)==0):
            order_id = create_order(conn, mode, items, bill, payment_method)
            st.success(f"Order #{order_id} saved.")
            # Export a JSON copy of the bill
            export = {
                "order_id": order_id,
                "mode": mode,
                "payment_method": payment_method,
                "items": items,
                "bill": bill
            }
            out_json = os.path.join(DATA_DIR, f"bill_{order_id}.json")
            with open(out_json, "w") as f:
                json.dump(export, f, indent=2)
            st.download_button("Download Bill JSON", data=json.dumps(export, indent=2), file_name=f"bill_{order_id}.json")
            st.session_state["order_items"] = []

with tab2:
    st.subheader("Sales Reports")
    rows = get_sales_summary(conn)
    df = pd.DataFrame(rows)
    if df.empty:
        st.info("No sales yet.")
    else:
        st.dataframe(df, use_container_width=True)
        st.download_button("Export as CSV", data=df.to_csv(index=False), file_name="sales_report.csv")

with tab3:
    st.subheader("Admin")
    st.markdown("Upload or replace menu CSV with columns: **name, category, price, gst_rate**")
    uploaded = st.file_uploader("Upload menu.csv", type=["csv"])
    if uploaded:
        df = pd.read_csv(uploaded)
        df.to_csv(MENU_CSV, index=False)
        seed_rows = [(r["name"], r.get("category","General"), float(r["price"]), float(r.get("gst_rate",0.05))) for _, r in df.iterrows()]
        seed_menu(conn, seed_rows)
        st.success("Menu updated & seeded. Refresh the page.")
