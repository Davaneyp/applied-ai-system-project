"""Streamlit entry point for PawPal AI. Run with: streamlit run app.py"""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))

st.set_page_config(page_title="PawPal AI", page_icon="🐾", layout="centered")
st.title("🐾 PawPal AI")
st.write("Coming soon.")
