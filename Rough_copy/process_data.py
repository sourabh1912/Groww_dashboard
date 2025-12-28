"""
process_data.py
Robust loader and processors for Groww P&L Excel export.
Assumes sheets: "Trade Level" and "Scrip Level".
This version automatically detects header rows and handles common Groww formats.
"""

from typing import Optional, Callable
import pandas as pd
import numpy as np

def _find_header_row(df: pd.DataFrame, candidates):
    """Return index of row that contains any of candidate header strings (case-insensitive)."""
    for idx, row in df.iterrows():
        row_s = ' '.join([str(x).lower() for x in row.values if pd.notna(x)])
        for c in candidates:
            if c.lower() in row_s:
                return idx
    return None

def load_report(path: str):
    xls = pd.ExcelFile(path)
    trade_raw = pd.read_excel(xls, sheet_name='Trade Level', header=None)
    scrip_raw = pd.read_excel(xls, sheet_name='Scrip Level', header=None)
    return trade_raw, scrip_raw

def normalize_trade_level(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    # Find header row by known keywords
    header_row = _find_header_row(df, ['stock name', 'buy date', 'sell date', 'realised p&l', 'quantity'])
    if header_row is None:
        # fallback to first non-empty row
        header_row = 0
    header = df.iloc[header_row].fillna('').astype(str).tolist()
    df2 = df.iloc[header_row+1:].copy()
    df2.columns = [h.strip() or f'col_{i}' for i,h in enumerate(header)]
    df2 = df2.reset_index(drop=True)
    # Standardize columns
    col_map = {}
    for c in df2.columns:
        lc = c.lower()
        if 'stock' in lc and 'name' in lc: col_map[c] = 'Stock name'
        if 'isin' in lc: col_map[c] = 'ISIN'
        if 'quantity' in lc: col_map[c] = 'Quantity'
        if 'buy date' in lc or (('buy' in lc) and ('date' in lc)): col_map[c] = 'Buy date'
        if 'buy price' in lc or ('buy' in lc and 'price' in lc): col_map[c] = 'Buy price'
        if 'buy value' in lc: col_map[c] = 'Buy value'
        if 'sell date' in lc: col_map[c] = 'Sell date'
        if 'sell price' in lc: col_map[c] = 'Sell price'
        if 'sell value' in lc: col_map[c] = 'Sell value'
        if 'realised' in lc and ('p&l' in lc or 'pnl' in lc or 'p/l' in lc): col_map[c] = 'Realised P&L'
        if 'remark' in lc: col_map[c] = 'Remark'
    df2 = df2.rename(columns=col_map)
    # coerce types
    listA = [c for c in df2.columns if '%' in c]
    print(listA)
    for col in ['Quantity','Buy price','Buy value','Sell price','Sell value','Realised P&L','Realised P&L %']:
        if col in df2.columns:
            df2[col] = pd.to_numeric(df2[col], errors='coerce')
        if col in listA:
            print('reached')
            df2[col] = df2[col] *100
    for col in ['Buy date','Sell date']:
        if col in df2.columns:
            df2[col] = pd.to_datetime(df2[col], dayfirst=True, errors='coerce')
    return df2

def normalize_scrip_level(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    header_row = _find_header_row(df, ['stock name', 'avg buy price', 'realised p&l', 'buy value'])
    if header_row is None:
        header_row = 0
    header = df.iloc[header_row].fillna('').astype(str).tolist()
    df2 = df.iloc[header_row+1:].copy()
    df2.columns = [h.strip() or f'col_{i}' for i,h in enumerate(header)]
    df2 = df2.reset_index(drop=True)
    # Normalize column names similar to trade level
    col_map = {}
    for c in df2.columns:
        lc = c.lower()
        if 'stock' in lc and 'name' in lc: col_map[c] = 'Stock name'
        if 'isin' in lc: col_map[c] = 'ISIN'
        if 'quantity' in lc: col_map[c] = 'Quantity'
        if 'avg' in lc and 'buy' in lc: col_map[c] = 'Avg Buy price'
        if 'buy value' in lc: col_map[c] = 'Buy value'
        if 'avg' in lc and 'sell' in lc: col_map[c] = 'Avg Sell price'
        if 'sell value' in lc: col_map[c] = 'Sell value'
        if 'realised' in lc and ('p&l' in lc or 'pnl' in lc): col_map[c] = 'Realised P&L'
        if '%' in lc and 'realised' in lc: col_map[c] = 'Realised P&L %'
    df2 = df2.rename(columns=col_map)
    # Coerce numeric
    for col in ['Quantity','Avg Buy price','Buy value','Avg Sell price','Sell value','Realised P&L','Realised P&L %']:
        if col in df2.columns:
            df2[col] = pd.to_numeric(df2[col], errors='coerce')
    df2['Realised P&L %'] = df2['Realised P&L %']*100
    return df2

def compute_holdings(scrip_df: pd.DataFrame) -> pd.DataFrame:
    df = scrip_df.copy()
    if 'Quantity' not in df.columns:
        raise ValueError('Scrip DataFrame missing Quantity column')
    df['Quantity'] = pd.to_numeric(df['Quantity'], errors='coerce').fillna(0)
    df['Cost Value'] = df.get('Buy value', df['Quantity'] * df.get('Avg Buy price', 0))
    return df[['Stock name','ISIN','Quantity','Avg Buy price','Cost Value','Sell value','Realised P&L']].drop_duplicates()

def compute_realised_summary(trade_df: pd.DataFrame, scrip_df: pd.DataFrame):
    t = trade_df.copy()
    if 'Realised P&L' in t.columns:
        summary = t.groupby('Stock name', dropna=False)['Realised P&L'].sum().reset_index().rename(columns={'Realised P&L':'Realised_PnL'})
    else:
        summary = pd.DataFrame(columns=['Stock name','Realised_PnL'])
    merged = summary.merge(scrip_df[['Stock name','Quantity','Avg Buy price','Sell value']], on='Stock name', how='left')
    return merged

def compute_unrealised(scrip_df: pd.DataFrame, price_lookup: Optional[Callable[[str], float]] = None) -> pd.DataFrame:
    df = scrip_df.copy()
    df['Quantity'] = pd.to_numeric(df['Quantity'], errors='coerce').fillna(0)
    df['Avg Buy price'] = pd.to_numeric(df.get('Avg Buy price', np.nan), errors='coerce').fillna(0)
    prices = []
    for _, row in df.iterrows():
        ticker = row['Stock name']
        price = None
        if price_lookup:
            try:
                price = price_lookup(ticker)
            except Exception:
                price = None
        prices.append(price)
    df['Current Price'] = prices
    df['Current Value'] = df['Current Price'] * df['Quantity']
    df['Unrealised PnL'] = df['Current Value'] - (df['Avg Buy price'] * df['Quantity'])
    return df

def compute_missed_gains(trade_df: pd.DataFrame, price_history_lookup: Callable[[str,pd.Timestamp,pd.Timestamp], pd.Series]):
    t = trade_df.copy()
    if 'Sell date' not in t.columns:
        return pd.DataFrame()
    sells = t[~t['Sell date'].isna()].copy()
    results = []
    now = pd.Timestamp.now().normalize()
    for _, row in sells.iterrows():
        ticker = row['Stock name']
        sell_date = row['Sell date']
        sell_price = row.get('Sell price', None)
        qty = row.get('Quantity', 0)
        if pd.isna(sell_date) or pd.isna(sell_price):
            continue
        series = price_history_lookup(ticker, sell_date + pd.Timedelta(days=1), now)
        if series is None or len(series)==0:
            max_price = None
            missed = None
            days_to_peak = None
        else:
            max_price = series.max()
            if max_price is not None:
                missed = (max_price - sell_price) * qty
                # days from sell to peak
                peak_date = series.idxmax()
                days_to_peak = (pd.to_datetime(peak_date).normalize() - sell_date.normalize()).days
            else:
                missed = None
                days_to_peak = None
        results.append({
            'Stock name': ticker,
            'Sell date': sell_date,
            'Sell price': sell_price,
            'Quantity': qty,
            'Max price after sell': max_price,
            'Missed profit': missed,
            'Days to peak': days_to_peak
        })
    return pd.DataFrame(results)
