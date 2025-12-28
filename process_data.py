
"""
process_data.py
Functions to load and process Groww PnL Excel exports ("Trade Level" and "Scrip Level").
Provides:
- load_report(path)
- normalize_trade_level(df)
- normalize_scrip_level(df)
- compute_holdings(scrip_df)
- compute_realised_summary(trade_df, scrip_df)
- fetch_current_price(ticker)  # optional: uses yfinance
- compute_unrealised(scrip_df, price_lookup=None)
- compute_missed_gains(trade_df, price_history_lookup) # price_history_lookup(date_from, date_to, ticker)
 
Note: fetching live prices requires internet and yfinance (or another price source).
This module keeps price-fetching separate so it can be swapped out.
"""

from typing import Optional, Callable, Dict
import pandas as pd
from datetime import datetime

def load_report(path: str):
    xls = pd.ExcelFile(path)
    scrip_df = pd.read_excel(xls, sheet_name='Scrip Level', header=None)
    return scrip_df

def normalize_scrip_level(raw: pd.DataFrame) -> pd.DataFrame:
    
    df2 = ignore_metadata(raw)
    print("Columns:", df2.columns.tolist())
    df2 = convert_numeric_cols(df2)
    return df2.reset_index(drop=True)

def convert_numeric_cols(df2: pd.DataFrame) -> pd.DataFrame:
    to_numeric = ['Quantity', 'Avg Buy price', 'Buy value', 'Avg Sell price', 'Sell value', 'Realised P&L', 'Realised P&L %','Unrealised P&L %','Unrealised P&L']
    print("Columns:", df2.columns.tolist())
    for col in to_numeric:
        if col in df2.columns:
            df2[col] = pd.to_numeric(df2[col], errors='coerce')
            if col == 'Unrealised P&L %':
                    print('Reached XXXXXXXXXXXX_____AAAAA')
                    df2[col] = df2[col]*100
    return df2

def ignore_metadata(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    header_row = None
    for idx, row in df.iterrows():
        if row.astype(str).str.contains('Stock name', case=False).any():
            header_row = idx
            break
    if header_row is None:
        header_row = 1
    new_header = df.iloc[header_row].fillna('').astype(str).tolist()
    df2 = df.iloc[header_row+1:].copy()
    df2.columns = [h.strip() or f'col_{i}' for i,h in enumerate(new_header)]
    return df2


if __name__ == '__main__':
    import argparse, os
    parser = argparse.ArgumentParser()
    parser.add_argument('--path', required=True, help='Path to Groww excel file')
    args = parser.parse_args()
    trade_df, scrip_df = load_report(args.path)
    scrip_df = normalize_scrip_level(scrip_df)
