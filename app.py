import streamlit as st

from ui.router import route
from ui.styles import inject_rtl_style


def main():
    st.set_page_config(page_title="MedMatch Pro", page_icon="🏥", layout="wide")
    inject_rtl_style()
    with st.empty().container():
        route()


if __name__ == "__main__":
    main()
