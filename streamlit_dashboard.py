
# streamlit_dashboard.py
# Simple Streamlit dashboard that uses process_data.py functions.
# To run: pip install streamlit pandas yfinance plotly
# Run: streamlit run streamlit_dashboard.py -- --path /path/to/Groww_report.xlsx

import streamlit as st
import pandas as pd
import sys, os
from datetime import datetime
# Import the processing module from same folder
import process_data as proc

st.set_page_config(layout='wide', page_title='Groww Portfolio Dashboard')

@st.cache_data
def load_data(path):
    scrip_df = proc.load_report(path)
    # scrip_df = proc.normalize_scrip_level(scrip_df)
    return scrip_df

def main():
    st.title('Groww Portfolio Dashboard (Prototype)')
    st.sidebar.header('Input')
    path = st.sidebar.text_input('Path to Groww Excel', value=r'C:\Users\Sourabh Rai\Desktop\Groww_dashboard\stocks_report.xlsx')
    if not path:
        st.warning('Provide path to Groww report (Excel)')
        return
    scrip_df = load_data(path)
    st.header('Scrip-level (normalized)')
    st.dataframe(scrip_df.head(50))


if __name__ == '__main__':
    main()
