## How to run : 
python -m streamlit run streamlit_dashboard.py


## Contents:
1. streamlit_dashboard
2. process.py
3. stock_reports.xlsx


## Current flow :
1. Download the report from groww
2. Place it here and run the above command
3. It will parse the "scrip level" sheet and shows only "unrealised values"


## Next things to do : 
1. Test the clear_metadata method by pasting the file as is from groww ( to see if it is really removing the metadata)
2. Fix the percentage column showing values /100

## Bigger goals : 
1. Show if the realised trades were still active what would be the positions
2. Show the date when the unrealised trades should have been sold to gain maximum profit
3. Think and implement
4. Make the dashboard prettier , currently it is just black and white
