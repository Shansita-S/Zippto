import streamlit as st

st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded",
)

from src.dashboard_pages import executive_overview

st.markdown(
    """
    <style>
    .stApp { background: #f4f7fa; }
    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e4ebf0;
        padding: 14px 16px;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(27, 54, 75, 0.05);
    }
    h1, h2, h3 { color: #18384f; }
    </style>
    """,
    unsafe_allow_html=True,
)
navigation = st.navigation(
    [
        st.Page(executive_overview, title="Executive Overview", icon="📊", default=True),
        st.Page(
            "pages/2_Night_vs_Day.py",
            title="Night vs Day",
            icon="🌗",
        ),
        st.Page(
            "pages/3_Unit_Economics.py",
            title="Unit Economics",
            icon="💰",
        ),
        st.Page(
            "pages/4_Experiment_Analysis.py",
            title="Experiment Analysis",
            icon="🧪",
        ),
        st.Page(
            "pages/5_Customer_Behaviour.py",
            title="Customer Behaviour",
            icon="👥",
        ),
        st.Page(
            "pages/6_Data_Quality.py",
            title="Data Quality",
            icon="✅",
        ),
    ]
)
navigation.run()
