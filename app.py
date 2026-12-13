import os
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# ---------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------
st.set_page_config(page_title="Delivery Dashboard", page_icon="🚚", layout="wide")
st.title("🚚 Delivery & Orders Dashboard")

CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fd.csv")
REQUIRED_COLUMNS = ["City", "Time_Slot", "Status", "Delivery_Min", "Order_Amount"]


# ---------------------------------------------------------------
# Data loading and cleaning
# ---------------------------------------------------------------
@st.cache_data
def load_data():
    df = pd.read_csv(CSV_PATH)

    # Check that all required columns exist
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns in fd.csv: {', '.join(missing)}")

    # Clean text columns
    for col in ["City", "Time_Slot", "Status"]:
        df[col] = df[col].astype(str).str.strip().str.title()

    # Remove duplicate rows
    df = df.drop_duplicates().reset_index(drop=True)

    # Convert numeric columns and fill missing values with the median
    for col in ["Delivery_Min", "Order_Amount"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        df[col] = df[col].fillna(df[col].median())

    return df


def show_plot(fig):
    """Display a matplotlib figure in Streamlit and free its memory."""
    st.pyplot(fig)
    plt.close(fig)


try:
    df = load_data()

    # -----------------------------------------------------------
    # Sidebar filters
    # -----------------------------------------------------------
    st.sidebar.header("Filters")
    cities = sorted(df["City"].unique())
    statuses = sorted(df["Status"].unique())
    slots = sorted(df["Time_Slot"].unique())

    selected_city = st.sidebar.multiselect("City", cities, default=cities)
    selected_status = st.sidebar.multiselect("Status", statuses, default=statuses)
    selected_slot = st.sidebar.multiselect("Time Slot", slots, default=slots)

    filtered_df = df[
        df["City"].isin(selected_city)
        & df["Status"].isin(selected_status)
        & df["Time_Slot"].isin(selected_slot)
    ]

    if filtered_df.empty:
        st.warning("No data for the selected filters.")
        st.stop()

    # -----------------------------------------------------------
    # Key metrics
    # -----------------------------------------------------------
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Orders", f"{len(filtered_df):,}")
    m2.metric("Avg Delivery (Min)", f"{filtered_df['Delivery_Min'].mean():.2f}")
    m3.metric("Total Order Amount", f"Rs. {filtered_df['Order_Amount'].sum():,.0f}")
    delivered_pct = (filtered_df["Status"] == "Delivered").mean() * 100
    m4.metric("Delivered %", f"{delivered_pct:.1f}%")

    # -----------------------------------------------------------
    # Visualizations
    # -----------------------------------------------------------
    st.subheader("Visualizations")
    col1, col2 = st.columns(2)

    with col1:
        st.write("### Avg Delivery Time by City")
        fig, ax = plt.subplots(figsize=(8, 5))
        sns.barplot(data=filtered_df, x="City", y="Delivery_Min", hue="City",
                    palette="Set2", errorbar=None, legend=False, ax=ax)
        ax.set_xlabel("City")
        ax.set_ylabel("Delivery Minutes")
        show_plot(fig)

    with col2:
        st.write("### Delivery Time vs Order Amount")
        fig2, ax2 = plt.subplots(figsize=(8, 5))
        sns.scatterplot(data=filtered_df, x="Order_Amount", y="Delivery_Min",
                        hue="Status", palette="Set1", ax=ax2)
        ax2.set_xlabel("Order Amount")
        ax2.set_ylabel("Delivery Minutes")
        ax2.grid(True, linestyle="--", alpha=0.5)
        show_plot(fig2)

    col3, col4 = st.columns(2)

    with col3:
        st.write("### Total Order Amount by City")
        fig3, ax3 = plt.subplots(figsize=(8, 5))
        sns.barplot(data=filtered_df, x="City", y="Order_Amount", hue="City",
                    estimator=sum, palette="Set1", errorbar=None, legend=False, ax=ax3)
        ax3.set_xlabel("City")
        ax3.set_ylabel("Total Order Amount")
        show_plot(fig3)

    with col4:
        st.write("### Orders by Time Slot")
        fig4, ax4 = plt.subplots(figsize=(8, 5))
        sns.countplot(data=filtered_df, x="Time_Slot", hue="Status",
                      palette="Set2", ax=ax4)
        ax4.set_xlabel("Time Slot")
        ax4.set_ylabel("Orders")
        show_plot(fig4)

    # -----------------------------------------------------------
    # Data table and download
    # -----------------------------------------------------------
    st.subheader("Cleaned Data")
    st.dataframe(filtered_df, use_container_width=True)

    st.download_button(
        label="⬇️ Download filtered data (CSV)",
        data=filtered_df.to_csv(index=False).encode("utf-8"),
        file_name="filtered_delivery_data.csv",
        mime="text/csv",
    )

except FileNotFoundError:
    st.error("fd.csv not found. Keep fd.csv in the same folder as app.py.")
except Exception as e:
    st.error(f"Error: {e}")
