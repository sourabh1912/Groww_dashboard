# streamlit_dashboard.py
# Streamlit app that uses process_data.py
import streamlit as st
import pandas as pd
import process_data as proc
from datetime import datetime

st.set_page_config(layout='wide', page_title='Groww Portfolio Dashboard')

@st.cache_data
def load_data(path):
    trade_raw, scrip_raw = proc.load_report(path)
    trade_df = proc.normalize_trade_level(trade_raw)
    scrip_df = proc.normalize_scrip_level(scrip_raw)
    return trade_df, scrip_df

def mock_price_lookup(ticker):
    import random
    return round(random.uniform(0.8,1.4) * (abs(hash(ticker)) % 1000 + 50),2)

def main():
    st.title('Groww Portfolio Dashboard (Updated parser)')
    st.sidebar.header('Input')
    default = r'C:\Users\Sourabh Rai\Desktop\Groww_dashboard\Stocks_PnL_Report_3287752047_10-07-2023_27-09-2025.xlsx'
    path = st.sidebar.text_input('Path to Groww Excel', value=default)
    if not path:
        st.warning('Provide path to Groww report (Excel)')
        return
    trade_df, scrip_df = load_data(path)
    # st.header('Trade-level (normalized sample)')
    # st.dataframe(trade_df.head(50))
    st.header('Scrip-level (normalized sample)')
    st.dataframe(scrip_df.head(50))
    # Holdings & unrealised
    holdings = proc.compute_holdings(scrip_df)
    holdings_unreal = proc.compute_unrealised(holdings, price_lookup=mock_price_lookup)
    st.header('Holdings + Unrealised P/L (mock prices)')
    st.dataframe(holdings_unreal[['Stock name','ISIN','Quantity','Avg Buy price','Current Price','Current Value','Unrealised PnL']].head(200))
    # Realised summary
    realised = proc.compute_realised_summary(trade_df, scrip_df)
    st.header('Realised PnL summary')
    st.dataframe(realised.sort_values('Realised_PnL', ascending=False).head(200))
    # MV2 using mock price history
    def price_history_lookup(ticker, start, end):
        idx = pd.date_range(start=start, end=end, freq='D')
        import numpy as np
        base = (abs(hash(ticker)) % 200) + 50
        series = pd.Series((np.sin(range(len(idx))) + 1.2) * base, index=idx)
        return series
    missed = proc.compute_missed_gains(trade_df, price_history_lookup)
    st.header('MV2 - What could have been (mock)')
    st.dataframe(missed.sort_values('Missed profit', ascending=False).head(200))

if __name__ == '__main__':
    main()
