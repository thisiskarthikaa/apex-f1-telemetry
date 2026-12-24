import streamlit as st
from dashboard import ui, brand, lab
st.set_page_config(page_title="F1 Driver DNA",page_icon="🏁",layout="wide")
st.markdown(ui.CSS,unsafe_allow_html=True)
P=st.Page
st.session_state.lab=P(lab.telemetry,title="Telemetry lab",url_path="telemetry")
st.navigation([P(brand.home,title="Home",default=True),P(brand.grid,title="The grid",url_path="grid"),
 P(brand.garage,title="The garage",url_path="garage"),st.session_state.lab,
 P(lab.identify,title="Driver identification",url_path="identify"),P(lab.showdown,title="Teammate showdown",url_path="showdown"),
 P(lab.research,title="Research lab",url_path="research"),P(brand.about,title="About",url_path="about")],position="top").run()
