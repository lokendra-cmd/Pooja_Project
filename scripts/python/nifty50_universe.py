"""Current NIFTY 50 constituents with company name and sector.

Source: NSE Indices constituent list as of 28 October 2026
(https://nsearchives.nseindia.com/content/indices/ind_nifty50list.csv)

Update this table if NSE changes the index constituents.
"""

# Each row: symbol, company name, NSE industry / sector.
NIFTY_50 = [
    {"symbol": "ADANIENT", "company": "Adani Enterprises Ltd.", "sector": "Metals & Mining"},
    {"symbol": "ADANIPORTS", "company": "Adani Ports and Special Economic Zone Ltd.", "sector": "Services"},
    {"symbol": "APOLLOHOSP", "company": "Apollo Hospitals Enterprise Ltd.", "sector": "Healthcare"},
    {"symbol": "ASIANPAINT", "company": "Asian Paints Ltd.", "sector": "Consumer Durables"},
    {"symbol": "AXISBANK", "company": "Axis Bank Ltd.", "sector": "Financial Services"},
    {"symbol": "BSE", "company": "BSE Ltd.", "sector": "Financial Services"},
    {"symbol": "BAJAJ-AUTO", "company": "Bajaj Auto Ltd.", "sector": "Automobile and Auto Components"},
    {"symbol": "BAJFINANCE", "company": "Bajaj Finance Ltd.", "sector": "Financial Services"},
    {"symbol": "BAJAJFINSV", "company": "Bajaj Finserv Ltd.", "sector": "Financial Services"},
    {"symbol": "BEL", "company": "Bharat Electronics Ltd.", "sector": "Capital Goods"},
    {"symbol": "BHARTIARTL", "company": "Bharti Airtel Ltd.", "sector": "Telecommunication"},
    {"symbol": "CIPLA", "company": "Cipla Ltd.", "sector": "Healthcare"},
    {"symbol": "COALINDIA", "company": "Coal India Ltd.", "sector": "Oil Gas & Consumable Fuels"},
    {"symbol": "DRREDDY", "company": "Dr. Reddy's Laboratories Ltd.", "sector": "Healthcare"},
    {"symbol": "EICHERMOT", "company": "Eicher Motors Ltd.", "sector": "Automobile and Auto Components"},
    {"symbol": "ETERNAL", "company": "Eternal Ltd.", "sector": "Consumer Services"},
    {"symbol": "GRASIM", "company": "Grasim Industries Ltd.", "sector": "Construction Materials"},
    {"symbol": "HCLTECH", "company": "HCL Technologies Ltd.", "sector": "Information Technology"},
    {"symbol": "HDFCBANK", "company": "HDFC Bank Ltd.", "sector": "Financial Services"},
    {"symbol": "HDFCLIFE", "company": "HDFC Life Insurance Company Ltd.", "sector": "Financial Services"},
    {"symbol": "HINDALCO", "company": "Hindalco Industries Ltd.", "sector": "Metals & Mining"},
    {"symbol": "HINDUNILVR", "company": "Hindustan Unilever Ltd.", "sector": "Fast Moving Consumer Goods"},
    {"symbol": "ICICIBANK", "company": "ICICI Bank Ltd.", "sector": "Financial Services"},
    {"symbol": "ITC", "company": "ITC Ltd.", "sector": "Fast Moving Consumer Goods"},
    {"symbol": "INFY", "company": "Infosys Ltd.", "sector": "Information Technology"},
    {"symbol": "INDIGO", "company": "InterGlobe Aviation Ltd.", "sector": "Services"},
    {"symbol": "JSWSTEEL", "company": "JSW Steel Ltd.", "sector": "Metals & Mining"},
    {"symbol": "JIOFIN", "company": "Jio Financial Services Ltd.", "sector": "Financial Services"},
    {"symbol": "KOTAKBANK", "company": "Kotak Mahindra Bank Ltd.", "sector": "Financial Services"},
    {"symbol": "LT", "company": "Larsen & Toubro Ltd.", "sector": "Construction"},
    {"symbol": "M&M", "company": "Mahindra & Mahindra Ltd.", "sector": "Automobile and Auto Components"},
    {"symbol": "MARUTI", "company": "Maruti Suzuki India Ltd.", "sector": "Automobile and Auto Components"},
    {"symbol": "MAXHEALTH", "company": "Max Healthcare Institute Ltd.", "sector": "Healthcare"},
    {"symbol": "NTPC", "company": "NTPC Ltd.", "sector": "Power"},
    {"symbol": "NESTLEIND", "company": "Nestle India Ltd.", "sector": "Fast Moving Consumer Goods"},
    {"symbol": "ONGC", "company": "Oil & Natural Gas Corporation Ltd.", "sector": "Oil Gas & Consumable Fuels"},
    {"symbol": "POWERGRID", "company": "Power Grid Corporation of India Ltd.", "sector": "Power"},
    {"symbol": "RELIANCE", "company": "Reliance Industries Ltd.", "sector": "Oil Gas & Consumable Fuels"},
    {"symbol": "SBILIFE", "company": "SBI Life Insurance Company Ltd.", "sector": "Financial Services"},
    {"symbol": "SHRIRAMFIN", "company": "Shriram Finance Ltd.", "sector": "Financial Services"},
    {"symbol": "SBIN", "company": "State Bank of India", "sector": "Financial Services"},
    {"symbol": "SUNPHARMA", "company": "Sun Pharmaceutical Industries Ltd.", "sector": "Healthcare"},
    {"symbol": "TCS", "company": "Tata Consultancy Services Ltd.", "sector": "Information Technology"},
    {"symbol": "TATACONSUM", "company": "Tata Consumer Products Ltd.", "sector": "Fast Moving Consumer Goods"},
    {"symbol": "TMPV", "company": "Tata Motors Passenger Vehicles Ltd.", "sector": "Automobile and Auto Components"},
    {"symbol": "TATASTEEL", "company": "Tata Steel Ltd.", "sector": "Metals & Mining"},
    {"symbol": "TECHM", "company": "Tech Mahindra Ltd.", "sector": "Information Technology"},
    {"symbol": "TITAN", "company": "Titan Company Ltd.", "sector": "Consumer Durables"},
    {"symbol": "TRENT", "company": "Trent Ltd.", "sector": "Consumer Services"},
    {"symbol": "ULTRACEMCO", "company": "UltraTech Cement Ltd.", "sector": "Construction Materials"},
]

# Kept for the downloader (main.py).
NIFTY_50_SYMBOLS = [row["symbol"] for row in NIFTY_50]
