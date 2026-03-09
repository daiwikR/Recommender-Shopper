import os
from urllib.parse import quote

import matplotlib.pyplot as plt
import pandas as pd
import requests
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="AI Ecommerce Recommender", page_icon="🛒", layout="wide")
st.title("AI-Powered Ecommerce Recommendation Dashboard")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "last_recommendations" not in st.session_state:
    st.session_state.last_recommendations = []
if "last_query" not in st.session_state:
    st.session_state.last_query = ""
if "comparison_data" not in st.session_state:
    st.session_state.comparison_data = []
if "comparison_query" not in st.session_state:
    st.session_state.comparison_query = None  # None = never searched; "" = searched, no results

st.sidebar.header("Settings")
user_id = int(st.sidebar.number_input("User ID", min_value=1, value=1, step=1))


def api_get(path: str, params: dict | None = None):
    try:
        response = requests.get(f"{BACKEND_URL}{path}", params=params, timeout=20)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        st.error(f"API error: {exc}")
        return None


def api_post(path: str, payload: dict):
    try:
        response = requests.post(f"{BACKEND_URL}{path}", json=payload, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        st.error(f"API error: {exc}")
        return None


def render_recommendation_cards(items: list[dict]):
    if not items:
        st.info("No recommendations found.")
        return

    for item in items:
        with st.container(border=True):
            col1, col2 = st.columns([2, 1])
            with col1:
                st.markdown(f"### {item.get('product_name', 'Unknown Product')}")
                st.write(f"**Platform:** {item.get('platform', 'N/A').title()}")
                st.write(
                    f"**Reason:** {item.get('reason_for_recommendation', 'Matched your query and preferences')}"
                )
            with col2:
                price = item.get("price")
                discount = item.get("discount")
                st.metric("Price", f"₹{price:.2f}" if isinstance(price, (int, float)) else "N/A")
                st.metric(
                    "Discount",
                    f"{discount:.2f}%" if isinstance(discount, (int, float)) else "N/A",
                )


tab_chat, tab_compare, tab_history, tab_watch = st.tabs(
    ["Chat Recommendations", "Price Comparison", "Price History", "Price Watch"]
)

with tab_chat:
    st.subheader("Chat Interface")

    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    prompt = st.chat_input('Try: "Find cheap protein drinks under 200 rupees"')

    if prompt:
        st.session_state.chat_history.append({"role": "user", "content": prompt})

        result = api_get(
            "/recommend",
            params={"q": prompt, "user_id": user_id},
        )

        if result:
            message = result.get("message", "Recommendations generated.")
            items = result.get("results", [])

            st.session_state.last_query = prompt
            st.session_state.last_recommendations = items

            assistant_text = f"{message}\n\nFound {len(items)} recommendations."
            st.session_state.chat_history.append({"role": "assistant", "content": assistant_text})

    if st.session_state.last_recommendations:
        st.markdown("### Recommended Products")
        render_recommendation_cards(st.session_state.last_recommendations)

with tab_compare:
    st.subheader("Price Comparison Table")

    default_name = ""
    if st.session_state.last_recommendations:
        default_name = st.session_state.last_recommendations[0].get("product_name", "")

    compare_name = st.text_input(
        "Product name to compare",
        value=default_name,
        placeholder="e.g., protein drink",
    )

    if st.button("Compare Prices", use_container_width=True):
        if not compare_name.strip():
            st.warning("Enter a product name to compare.")
        else:
            encoded_name = quote(compare_name.strip())
            comparison = api_get(f"/compare/{encoded_name}")
            if comparison is not None:
                st.session_state.comparison_data = comparison.get("comparisons", [])
                st.session_state.comparison_query = compare_name.strip()

    if st.session_state.comparison_query is None:
        st.info("Enter a product name above and click Compare Prices.")
    elif not st.session_state.comparison_data:
        st.warning(f"No products found matching **\"{st.session_state.comparison_query}\"** in the catalog.")
        st.markdown("**Add it now** so it becomes searchable and comparable:")
        with st.form("quick_add_form"):
            qa_name = st.text_input("Product name", value=st.session_state.comparison_query)
            qa_brand = st.text_input("Brand (optional)")
            qa_category = st.text_input("Category (optional)", placeholder="e.g., Electronics, Groceries")
            st.markdown("Enter at least one platform price:")
            col_a, col_b = st.columns(2)
            with col_a:
                qa_amazon = st.number_input("Amazon (₹)", min_value=0.0, value=0.0, step=1.0)
                qa_blinkit = st.number_input("Blinkit (₹)", min_value=0.0, value=0.0, step=1.0)
            with col_b:
                qa_zepto = st.number_input("Zepto (₹)", min_value=0.0, value=0.0, step=1.0)
                qa_instamart = st.number_input("Instamart (₹)", min_value=0.0, value=0.0, step=1.0)
            submitted = st.form_submit_button("Add to catalog", use_container_width=True, type="primary")

        if submitted:
            if not qa_name.strip():
                st.error("Product name is required.")
            else:
                platform_prices = {
                    p: v for p, v in {
                        "amazon": qa_amazon, "blinkit": qa_blinkit,
                        "zepto": qa_zepto, "instamart": qa_instamart,
                    }.items() if v > 0
                }
                if not platform_prices:
                    st.error("Enter at least one price to add the product.")
                else:
                    resp = api_post("/products", {
                        "name": qa_name.strip(),
                        "brand": qa_brand.strip() or None,
                        "category": qa_category.strip() or None,
                        "platform_prices": platform_prices,
                    })
                    if resp:
                        st.success(f"Added **{qa_name}** to catalog.")
                        encoded_name = quote(qa_name.strip())
                        comparison = api_get(f"/compare/{encoded_name}")
                        if comparison is not None:
                            st.session_state.comparison_data = comparison.get("comparisons", [])
                            st.session_state.comparison_query = qa_name.strip()
                        st.rerun()
    else:
        compare_df = pd.DataFrame(st.session_state.comparison_data)
        st.dataframe(compare_df, use_container_width=True)

with tab_history:
    st.subheader("Price History Chart (Matplotlib)")

    col_search, col_btn = st.columns([4, 1])
    with col_search:
        history_search = st.text_input(
            "Search product by name",
            placeholder="e.g., Amul Ghee, Bournvita, Maggi...",
            key="history_search_input",
        )
    with col_btn:
        st.write("")  # vertical alignment spacer
        do_search = st.button("Search", use_container_width=True)

    selected_product_id = None

    if do_search and history_search.strip():
        encoded = quote(history_search.strip())
        results = api_get(f"/compare/{encoded}")
        if results:
            hits = results.get("comparisons", [])
            if not hits:
                st.warning(f"No products found matching \"{history_search}\".")
            else:
                # Deduplicate to unique products
                seen = {}
                for row in hits:
                    pid = row["product_id"]
                    if pid not in seen:
                        seen[pid] = row["product_name"]
                options = {name: pid for pid, name in seen.items()}
                selected_label = st.selectbox("Select a product", list(options.keys()))
                selected_product_id = options[selected_label]
    elif st.session_state.comparison_data:
        # Fallback: use products from the comparison tab
        compare_df = pd.DataFrame(st.session_state.comparison_data)
        seen = {}
        for _, row in compare_df.drop_duplicates(subset=["product_id"]).iterrows():
            seen[row["product_name"]] = int(row["product_id"])
        selected_label = st.selectbox("Or pick from last comparison", list(seen.keys()))
        selected_product_id = seen[selected_label]

    if st.button("Load Price History", use_container_width=True, disabled=selected_product_id is None):
        history_resp = api_get(f"/price-history/{selected_product_id}")
        if history_resp:
            history_rows = history_resp.get("history", [])
            if not history_rows:
                st.info("No price history available for this product.")
            else:
                history_df = pd.DataFrame(history_rows)
                history_df["timestamp"] = pd.to_datetime(history_df["timestamp"])
                history_df = history_df.sort_values("timestamp")

                fig, ax = plt.subplots(figsize=(10, 4))
                for platform, grp in history_df.groupby("platform"):
                    ax.plot(grp["timestamp"], grp["price"], marker="o", label=platform)

                ax.set_title(f"Price Trend: {history_resp.get('product_name', selected_product_id)}")
                ax.set_xlabel("Timestamp")
                ax.set_ylabel("Price (INR)")
                ax.grid(alpha=0.3)
                ax.legend(title="Platform")
                fig.autofmt_xdate()

                st.pyplot(fig)
                st.dataframe(history_df, use_container_width=True)

with tab_watch:
    st.subheader("Price Watch")
    st.write("Track product prices and get notified when they drop below your target.")

    # --- Add a product to watch ---
    with st.expander("Add a product to watch", expanded=True):
        st.markdown("**Option A – Paste an Amazon or BigBasket URL** (auto-scrape price)")
        url_input = st.text_input("Product URL", placeholder="https://www.amazon.in/dp/...")

        st.markdown("**Option B – Enter product details manually** (if URL scraping fails or no URL)")
        col_name, col_price, col_platform = st.columns([3, 2, 2])
        with col_name:
            manual_name = st.text_input("Product name", placeholder="e.g., Amul Taaza Milk 1L")
        with col_price:
            manual_price = st.number_input("Current price (₹)", min_value=0.0, value=0.0, step=1.0)
        with col_platform:
            manual_platform = st.selectbox("Platform", ["amazon", "blinkit", "zepto", "instamart"])

        target_price = st.number_input(
            "Alert me when price drops below (₹)",
            min_value=0.0, value=0.0, step=1.0,
        )
        telegram_chat_id = st.text_input(
            "Telegram Chat ID (optional — for price drop alerts)",
            placeholder="e.g. 123456789  ·  get yours by messaging @userinfobot on Telegram",
            help=(
                "To receive a Telegram notification when the price drops to your target:\n"
                "1. Open Telegram and search for @userinfobot\n"
                "2. Send /start — it replies with your numeric Chat ID\n"
                "3. Paste that number here\n"
                "Also set TELEGRAM_BOT_TOKEN in the backend .env file."
            ),
        )

        if st.button("Track & Watch", use_container_width=True, type="primary"):
            has_url = bool(url_input.strip())
            has_manual = bool(manual_name.strip()) and manual_price > 0

            if not has_url and not has_manual:
                st.warning("Provide a URL or enter the product name + current price.")
            else:
                payload: dict = {"user_id": user_id}
                if has_url:
                    payload["url"] = url_input.strip()
                if has_manual:
                    payload["name"] = manual_name.strip()
                    payload["current_price"] = manual_price
                    payload["platform"] = manual_platform
                if target_price > 0:
                    payload["target_price"] = target_price
                if telegram_chat_id.strip():
                    payload["telegram_chat_id"] = telegram_chat_id.strip()

                result = api_post("/track-product", payload)
                if result:
                    st.success(
                        f"Tracking **{result.get('product_name')}** on **{result.get('platform').title()}** "
                        f"at ₹{result.get('price', 0):.0f}"
                        + (f" | Target: ₹{target_price:.0f}" if target_price > 0 else "")
                    )
                    st.rerun()

    # --- Watchlist ---
    st.subheader("Your Watchlist")
    watchlist_resp = api_get(f"/watchlist/{user_id}")
    if watchlist_resp:
        items = watchlist_resp.get("watchlist", [])
        if not items:
            st.info("Your watchlist is empty. Add products above.")
        else:
            for item in items:
                alert = item.get("alert", False)
                with st.container(border=True):
                    c1, c2, c3 = st.columns([3, 2, 2])
                    with c1:
                        name = item.get("product_name", "Unknown")
                        platform = (item.get("platform") or "").title()
                        url = item.get("product_url")
                        if url:
                            st.markdown(f"**[{name}]({url})**")
                        else:
                            st.markdown(f"**{name}**")
                        st.caption(f"Platform: {platform}")
                    with c2:
                        current = item.get("current_price")
                        st.metric(
                            "Current Price",
                            f"₹{current:.0f}" if current is not None else "N/A",
                        )
                    with c3:
                        target = item.get("target_price")
                        st.metric("Target Price", f"₹{target:.0f}" if target is not None else "N/A")
                    if alert:
                        st.success("Price is at or below your target!")
