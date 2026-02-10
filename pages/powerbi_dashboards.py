import streamlit as st

def show_powerbi_dashboard():
    st.title("Business Intelligence Dashboard")

    powerbi_url = "https://app.powerbi.com/view?r=eyJrIjoiZjYwNDRhOTMtOTRmZC00Mzk2LWJkN2EtM2Q4ZDJkODViOTAyIiwidCI6ImZmMGYzZTNhLTNlNTMtNDU0Zi1iMmI1LTZjNjg3NTNiOGVlNCJ9"

    st.components.v1.iframe(
        powerbi_url,
        height=950,
        scrolling=True
    )

show_powerbi_dashboard()
