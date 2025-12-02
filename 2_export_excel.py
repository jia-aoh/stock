import requests
import yfinance as yf
import pandas as pd
import math
import time
import logging
import json
import io
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# 啟用 logging
logging.basicConfig(level=logging.INFO, format="%(message)s")

# ========== 公用清理函式 ==========

def clean_value(v):
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    if isinstance(v, pd.Timestamp):
        return v.strftime('%Y-%m-%d %H:%M:%S')
    return v

def clean_data(obj):
    if isinstance(obj, dict):
        return {k: clean_data(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [clean_data(i) for i in obj]
    else:
        return clean_value(obj)

def df_to_dict(df):
    if isinstance(df, pd.Series):
        df.index = df.index.map(str)
        return df.fillna(0).to_dict()
    elif isinstance(df, pd.DataFrame):
        df = df.dropna(how="all")
        df.index = df.index.map(str)
        df.columns = df.columns.map(str)
        return df.to_dict()
    return {}

# ========== 快取公司清單 ==========
_cached_market_data = None
_cache_time = 0
CACHE_TTL = 3600

def get_cached_market_data():
    global _cached_market_data, _cache_time
    now = time.time()
    if _cached_market_data and (now - _cache_time) < CACHE_TTL:
        logging.info("Using cached market data")
        return _cached_market_data
    logging.info("Fetching new market data...")
    _cached_market_data = fetch_market_data()
    _cache_time = now
    return _cached_market_data

# ========== 抓取公司清單 ==========
def fetch_market_data():
    urls = [
        ('https://openapi.twse.com.tw/v1/opendata/t187ap03_L', '.TW'),
        ('https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O', '.TWO'),
        ('https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_R', '.TWO'),
    ]
    combined = []

    for url, suffix in urls:
        try:
            res = requests.get(url, verify=False, timeout=10)
            res.raise_for_status()
            data = res.json()
            for item in data:
                code = item.get('公司代號') or item.get('SecuritiesCompanyCode')
                name = item.get('公司簡稱') or item.get('CompanyAbbreviation', '')
                industry = item.get('產業別') or item.get('SecuritiesIndustryCode')
                if code:
                    combined.append({
                        'CompanyCode': code + suffix,
                        'CompanyAbbreviation': name,
                        'IndustryCode': industry
                    })
        except Exception as e:
            logging.warning(f"Failed to fetch {url}: {e}")
    return combined

# ========== 抓取財報資料 ==========
def fetch_yfinance_data(company_list):
    for company in company_list:
        ticker = company['CompanyCode']
        logging.info(f"Fetching data for {ticker}...")
        try:
            stock = yf.Ticker(ticker)
            company['data'] = {
                'info': stock.info,
                'income_statement': df_to_dict(stock.income_stmt),
                'balance_sheet': df_to_dict(stock.balance_sheet),
                'cash_flow': df_to_dict(stock.cashflow),
                'dividends': df_to_dict(stock.dividends),
                'earnings_history': df_to_dict(stock.earnings_history),
            }
        except Exception as e:
            logging.warning(f"Error fetching yfinance data for {ticker}: {e}")
            company['data'] = {'error': str(e)}
    return company_list

# ========== 主邏輯 ==========
def get_company_data(industry_code=None):
    companies = get_cached_market_data()
    if industry_code:
        companies = [c for c in companies if c.get('IndustryCode') == industry_code]
    companies.sort(key=lambda x: x['CompanyCode'])  # 根據代碼排序
    return fetch_yfinance_data(companies)

# ========== 財務指標運算工具 ==========
def safe_divide(a, b):
    try:
        a = float(a)
        b = float(b)
        if b == 0:
            return 0
        return a / b
    except:
        return 0

def get_value(d, key, year=None):
    if not isinstance(d, dict):
        return None
    val = d.get(key)
    if isinstance(val, dict) and year:
        return val.get(str(year))
    return val

# ========== 建立 Excel DataFrame ==========
def build_excel_dataframe(companies):
    data_rows = []
    for company in companies:
        info = company.get('data', {}).get('info', {})
        i = company.get('data', {}).get('income_statement', {})
        b = company.get('data', {}).get('balance_sheet', {})
        c = company.get('data', {}).get('cash_flow', {})

        row = {
            '公司代號': company.get('CompanyCode'),
            '公司簡稱': company.get('CompanyAbbreviation'),
            '產業別': company.get('IndustryCode'),
        }

        y1 = '2024-12-31 00:00:00'
        y2 = '2023-12-31 00:00:00'
        y3 = '2022-12-31 00:00:00'
        y4 = '2021-12-31 00:00:00'

        row['1-4.自由現金銷貨百分率(5%)'] = f"{safe_divide(get_value(c, y1, 'Free Cash Flow'), get_value(i, y1, 'Operating Revenue'))* 100:.2f}%"
        row['1-3.自由現金銷貨百分率(5%)'] = f"{safe_divide(get_value(c, y2, 'Free Cash Flow'), get_value(i, y2, 'Operating Revenue'))* 100:.2f}%"
        row['1-2.自由現金銷貨百分率(5%)'] = f"{safe_divide(get_value(c, y3, 'Free Cash Flow'), get_value(i, y3, 'Operating Revenue'))* 100:.2f}%"
        row['1-1.自由現金銷貨百分率(5%)'] = f"{safe_divide(get_value(c, y4, 'Free Cash Flow'), get_value(i, y4, 'Operating Revenue'))* 100:.2f}%"
        v4 = float(row['1-4.自由現金銷貨百分率(5%)'].strip('%'))
        v3 = float(row['1-3.自由現金銷貨百分率(5%)'].strip('%'))
        v2 = float(row['1-2.自由現金銷貨百分率(5%)'].strip('%'))
        v1 = float(row['1-1.自由現金銷貨百分率(5%)'].strip('%'))
        score = 0
        if v4 > v3:
            score += 1
        if v3 > v2:
            score += 1
        if v2 > v1:
            score += 1
        row['1-0.自由現金銷貨百分率(5%)'] = score
        row['2-4.營業利潤率(15%)'] = f"{safe_divide(get_value(i, y1, 'Net Income'), get_value(i, y1, 'Operating Revenue'))* 100:.2f}%"
        row['2-3.營業利潤率(15%)'] = f"{safe_divide(get_value(i, y2, 'Net Income'), get_value(i, y2, 'Operating Revenue'))* 100:.2f}%"
        row['2-2.營業利潤率(15%)'] = f"{safe_divide(get_value(i, y3, 'Net Income'), get_value(i, y3, 'Operating Revenue'))* 100:.2f}%"
        row['2-1.營業利潤率(15%)'] = f"{safe_divide(get_value(i, y4, 'Net Income'), get_value(i, y4, 'Operating Revenue'))* 100:.2f}%"
        v4 = float(row['2-4.營業利潤率(15%)'].strip('%'))
        v3 = float(row['2-3.營業利潤率(15%)'].strip('%'))
        v2 = float(row['2-2.營業利潤率(15%)'].strip('%'))
        v1 = float(row['2-1.營業利潤率(15%)'].strip('%'))
        score = 0
        if v4 > v3:
            score += 1
        if v3 > v2:
            score += 1
        if v2 > v1:
            score += 1
        row['2-0.營業利潤率(15%)'] = score
        row['3-4.資產週轉率'] = f"{safe_divide(get_value(i, y1, 'Operating Revenue'), get_value(b, y1, 'Total Assets'))* 100:.2f}%"
        row['3-3.資產週轉率'] = f"{safe_divide(get_value(i, y2, 'Operating Revenue'), get_value(b, y2, 'Total Assets'))* 100:.2f}%"
        row['3-2.資產週轉率'] = f"{safe_divide(get_value(i, y3, 'Operating Revenue'), get_value(b, y3, 'Total Assets'))* 100:.2f}%"
        row['3-1.資產週轉率'] = f"{safe_divide(get_value(i, y4, 'Operating Revenue'), get_value(b, y4, 'Total Assets'))* 100:.2f}%"
        v4 = float(row['3-4.資產週轉率'].strip('%'))
        v3 = float(row['3-3.資產週轉率'].strip('%'))
        v2 = float(row['3-2.資產週轉率'].strip('%'))
        v1 = float(row['3-1.資產週轉率'].strip('%'))
        score = 0
        if v4 > v3:
            score += 1
        if v3 > v2:
            score += 1
        if v2 > v1:
            score += 1
        row['3-0.資產週轉率'] = score
        row['4-4.ROA'] = f"{safe_divide(get_value(i, y1, 'Net Income'), get_value(b, y1, 'Total Assets'))* 100:.2f}%"
        row['4-3.ROA'] = f"{safe_divide(get_value(i, y2, 'Net Income'), get_value(b, y2, 'Total Assets'))* 100:.2f}%"
        row['4-2.ROA'] = f"{safe_divide(get_value(i, y3, 'Net Income'), get_value(b, y3, 'Total Assets'))* 100:.2f}%"
        row['4-1.ROA'] = f"{safe_divide(get_value(i, y4, 'Net Income'), get_value(b, y4, 'Total Assets'))* 100:.2f}%"
        v4 = float(row['4-4.ROA'].strip('%'))
        v3 = float(row['4-3.ROA'].strip('%'))
        v2 = float(row['4-2.ROA'].strip('%'))
        v1 = float(row['4-1.ROA'].strip('%'))
        score = 0
        if v4 > v3:
            score += 1
        if v3 > v2:
            score += 1
        if v2 > v1:
            score += 1
        row['4-0.ROA'] = score
        row['5-4.財務槓桿比率'] = f"{safe_divide(get_value(b, y1, 'Total Assets'), get_value(b, y1, 'Total Equity Gross Minority Interest'))* 100:.2f}%"
        row['5-3.財務槓桿比率'] = f"{safe_divide(get_value(b, y2, 'Total Assets'), get_value(b, y2, 'Total Equity Gross Minority Interest'))* 100:.2f}%"
        row['5-2.財務槓桿比率'] = f"{safe_divide(get_value(b, y3, 'Total Assets'), get_value(b, y3, 'Total Equity Gross Minority Interest'))* 100:.2f}%"
        row['5-1.財務槓桿比率'] = f"{safe_divide(get_value(b, y4, 'Total Assets'), get_value(b, y4, 'Total Equity Gross Minority Interest'))* 100:.2f}%"
        v4 = float(row['5-4.財務槓桿比率'].strip('%'))
        v3 = float(row['5-3.財務槓桿比率'].strip('%'))
        v2 = float(row['5-2.財務槓桿比率'].strip('%'))
        v1 = float(row['5-1.財務槓桿比率'].strip('%'))
        score = 0
        if v4 > v3:
            score += 1
        if v3 > v2:
            score += 1
        if v2 > v1:
            score += 1
        row['5-0.財務槓桿比率'] = score
        row['6-4.ROE'] = f"{safe_divide(get_value(i, y1, 'Net Income'), get_value(b, y1, 'Total Equity Gross Minority Interest'))* 100:.2f}%"
        row['6-3.ROE'] = f"{safe_divide(get_value(i, y2, 'Net Income'), get_value(b, y2, 'Total Equity Gross Minority Interest'))* 100:.2f}%"
        row['6-2.ROE'] = f"{safe_divide(get_value(i, y3, 'Net Income'), get_value(b, y3, 'Total Equity Gross Minority Interest'))* 100:.2f}%"
        row['6-1.ROE'] = f"{safe_divide(get_value(i, y4, 'Net Income'), get_value(b, y4, 'Total Equity Gross Minority Interest'))* 100:.2f}%"
        v4 = float(row['6-4.ROE'].strip('%'))
        v3 = float(row['6-3.ROE'].strip('%'))
        v2 = float(row['6-2.ROE'].strip('%'))
        v1 = float(row['6-1.ROE'].strip('%'))
        score = 0
        if v4 > v3:
            score += 1
        if v3 > v2:
            score += 1
        if v2 > v1:
            score += 1
        row['6-0.ROE'] = score
        op_income = get_value(i, y1, 'Operating Income')
        tax_rate = get_value(i, y1, 'Tax Rate For Calcs') or 0
        capital = get_value(b, y1, 'Total Assets')
        payables = get_value(b, y1, 'Payables') or 0
        goodwill = get_value(b, y1, 'Goodwill And Other Intangible Assets') or 0
        invested_capital = (capital or 0) - payables - goodwill
        if op_income is not None:
            row['7-4.ROIC'] = f"{safe_divide(op_income * (1 - tax_rate), invested_capital)* 100:.2f}%"
        else:
            row['7-4.ROIC'] = '0%'
        op_income = get_value(i, y2, 'Operating Income')
        tax_rate = get_value(i, y2, 'Tax Rate For Calcs') or 0
        capital = get_value(b, y2, 'Total Assets')
        payables = get_value(b, y2, 'Payables') or 0
        goodwill = get_value(b, y2, 'Goodwill And Other Intangible Assets') or 0
        invested_capital = (capital or 0) - payables - goodwill
        if op_income is not None:
            row['7-3.ROIC'] = f"{safe_divide(op_income * (1 - tax_rate), invested_capital)* 100:.2f}%"
        else:
            row['7-3.ROIC'] = '0%'
        op_income = get_value(i, y3, 'Operating Income')
        tax_rate = get_value(i, y3, 'Tax Rate For Calcs') or 0
        capital = get_value(b, y3, 'Total Assets')
        payables = get_value(b, y3, 'Payables') or 0
        goodwill = get_value(b, y3, 'Goodwill And Other Intangible Assets') or 0
        invested_capital = (capital or 0) - payables - goodwill
        if op_income is not None:
            row['7-2.ROIC'] = f"{safe_divide(op_income * (1 - tax_rate), invested_capital)* 100:.2f}%"
        else:
            row['7-2.ROIC'] = '0%'
        op_income = get_value(i, y4, 'Operating Income')
        tax_rate = get_value(i, y4, 'Tax Rate For Calcs') or 0
        capital = get_value(b, y4, 'Total Assets')
        payables = get_value(b, y4, 'Payables') or 0
        goodwill = get_value(b, y4, 'Goodwill And Other Intangible Assets') or 0
        invested_capital = (capital or 0) - payables - goodwill
        if op_income is not None:
            row['7-1.ROIC'] = f"{safe_divide(op_income * (1 - tax_rate), invested_capital)* 100:.2f}%"
        else:
            row['7-1.ROIC'] = '0%'
        v4 = float(row['7-4.ROIC'].strip('%'))
        v3 = float(row['7-3.ROIC'].strip('%'))
        v2 = float(row['7-2.ROIC'].strip('%'))
        v1 = float(row['7-1.ROIC'].strip('%'))
        score = 0
        if v4 > v3:
            score += 1
        if v3 > v2:
            score += 1
        if v2 > v1:
            score += 1
        row['7-0.ROIC'] = score
        # 成長比
        ar2024 = get_value(b, y1, 'Accounts Receivable')
        ar2023 = get_value(b, y2, 'Accounts Receivable')
        ar2022 = get_value(b, y3, 'Accounts Receivable')
        ar2021 = get_value(b, y4, 'Accounts Receivable')
        rev2024 = get_value(i, y1, 'Operating Revenue')
        rev2023 = get_value(i, y2, 'Operating Revenue')
        rev2022 = get_value(i, y3, 'Operating Revenue')
        rev2021 = get_value(i, y4, 'Operating Revenue')
        row['8-3.應收銷貨成長比'] = f"{safe_divide((ar2024 or 0) - (ar2023 or 0), (rev2024 or 0) - (rev2023 or 0))* 100:.2f}%"
        row['8-2.應收銷貨成長比'] = f"{safe_divide((ar2023 or 0) - (ar2022 or 0), (rev2023 or 0) - (rev2022 or 0))* 100:.2f}%"
        row['8-1.應收銷貨成長比'] = f"{safe_divide((ar2022 or 0) - (ar2021 or 0), (rev2022 or 0) - (rev2021 or 0))* 100:.2f}%"
        v4 = float(row['8-3.應收銷貨成長比'].strip('%'))
        v3 = float(row['8-3.應收銷貨成長比'].strip('%'))
        v2 = float(row['8-2.應收銷貨成長比'].strip('%'))
        v1 = float(row['8-1.應收銷貨成長比'].strip('%'))
        score = 0
        if v4 < v3:
            score += 1
        if v3 < v2:
            score += 1
        if v2 < v1:
            score += 1
        row['8-0.應收銷貨成長比'] = score
        # 其他指標
        row['9-4.存貨週轉率'] = f"{safe_divide(get_value(i, y1, 'Cost Of Revenue'), get_value(b, y1, 'Inventory'))* 100:.2f}%"
        row['9-3.存貨週轉率'] = f"{safe_divide(get_value(i, y2, 'Cost Of Revenue'), get_value(b, y2, 'Inventory'))* 100:.2f}%"
        row['9-2.存貨週轉率'] = f"{safe_divide(get_value(i, y3, 'Cost Of Revenue'), get_value(b, y3, 'Inventory'))* 100:.2f}%"
        row['9-1.存貨週轉率'] = f"{safe_divide(get_value(i, y4, 'Cost Of Revenue'), get_value(b, y4, 'Inventory'))* 100:.2f}%"
        v4 = float(row['9-4.存貨週轉率'].strip('%'))
        v3 = float(row['9-3.存貨週轉率'].strip('%'))
        v2 = float(row['9-2.存貨週轉率'].strip('%'))
        v1 = float(row['9-1.存貨週轉率'].strip('%'))
        score = 0
        if v4 > v3:
            score += 1
        if v3 > v2:
            score += 1
        if v2 > v1:
            score += 1
        row['9-0.存貨週轉率'] = score
        row['10-4.PPE資產比'] = f"{safe_divide(get_value(b, y1, 'Net PPE'), get_value(b, y1, 'Total Assets'))* 100:.2f}%"
        row['10-3.PPE資產比'] = f"{safe_divide(get_value(b, y2, 'Net PPE'), get_value(b, y2, 'Total Assets'))* 100:.2f}%"
        row['10-2.PPE資產比'] = f"{safe_divide(get_value(b, y3, 'Net PPE'), get_value(b, y3, 'Total Assets'))* 100:.2f}%"
        row['10-1.PPE資產比'] = f"{safe_divide(get_value(b, y4, 'Net PPE'), get_value(b, y4, 'Total Assets'))* 100:.2f}%"
        ratio = safe_divide(get_value(b, y1, 'Long Term Equity Investment'), get_value(b, y1, 'Total Assets')) or 0
        row['11-4.長期投資資產比'] = f"{ratio * 100:.2f}%"
        ratio = safe_divide(get_value(b, y2, 'Long Term Equity Investment'), get_value(b, y2, 'Total Assets')) or 0
        row['11-3.長期投資資產比'] = f"{ratio * 100:.2f}%"
        ratio = safe_divide(get_value(b, y3, 'Long Term Equity Investment'), get_value(b, y3, 'Total Assets')) or 0
        row['11-2.長期投資資產比'] = f"{ratio * 100:.2f}%"
        ratio = safe_divide(get_value(b, y4, 'Long Term Equity Investment'), get_value(b, y4, 'Total Assets')) or 0
        row['11-1.長期投資資產比'] = f"{ratio * 100:.2f}%"
        ratio = safe_divide(get_value(b, y1, 'Goodwill And Other Intangible Assets'), get_value(b, y1, 'Total Assets')) or 0
        row['12-4.商譽資產比'] = f"{ratio * 100:.2f}%"
        ratio = safe_divide(get_value(b, y2, 'Goodwill And Other Intangible Assets'), get_value(b, y2, 'Total Assets')) or 0
        row['12-3.商譽資產比'] = f"{ratio * 100:.2f}%"
        ratio = safe_divide(get_value(b, y3, 'Goodwill And Other Intangible Assets'), get_value(b, y3, 'Total Assets')) or 0
        row['12-2.商譽資產比'] = f"{ratio * 100:.2f}%"
        ratio = safe_divide(get_value(b, y4, 'Goodwill And Other Intangible Assets'), get_value(b, y4, 'Total Assets')) or 0
        row['12-1.商譽資產比'] = f"{ratio * 100:.2f}%"
        row['13-4.速動比率'] = f"{safe_divide((get_value(b, y1, 'Current Assets') or 0) - (get_value(b, y1, 'Inventory') or 0), get_value(b, y1, 'Current Liabilities'))* 100:.2f}%"
        row['13-3.速動比率'] = f"{safe_divide((get_value(b, y2, 'Current Assets') or 0) - (get_value(b, y2, 'Inventory') or 0), get_value(b, y1, 'Current Liabilities'))* 100:.2f}%"
        row['13-2.速動比率'] = f"{safe_divide((get_value(b, y3, 'Current Assets') or 0) - (get_value(b, y3, 'Inventory') or 0), get_value(b, y1, 'Current Liabilities'))* 100:.2f}%"
        row['13-1.速動比率'] = f"{safe_divide((get_value(b, y4, 'Current Assets') or 0) - (get_value(b, y4, 'Inventory') or 0), get_value(b, y1, 'Current Liabilities'))* 100:.2f}%"
        v4 = float(row['13-4.速動比率'].strip('%'))
        v3 = float(row['13-3.速動比率'].strip('%'))
        v2 = float(row['13-2.速動比率'].strip('%'))
        v1 = float(row['13-1.速動比率'].strip('%'))
        score = 0
        if v4 > v3:
            score += 1
        if v3 > v2:
            score += 1
        if v2 > v1:
            score += 1
        row['13-0.速動比率'] = score
        ratio = safe_divide(get_value(b, y1, 'Long Term Debt'), get_value(b, y1, 'Total Equity Gross Minority Interest')) or 0
        row['14-4.債務權益比'] = f"{ratio * 100:.2f}%"
        ratio = safe_divide(get_value(b, y2, 'Long Term Debt'), get_value(b, y2, 'Total Equity Gross Minority Interest')) or 0
        row['14-3.債務權益比'] = f"{ratio * 100:.2f}%"
        ratio = safe_divide(get_value(b, y3, 'Long Term Debt'), get_value(b, y3, 'Total Equity Gross Minority Interest')) or 0
        row['14-2.債務權益比'] = f"{ratio * 100:.2f}%"
        ratio = safe_divide(get_value(b, y4, 'Long Term Debt'), get_value(b, y4, 'Total Equity Gross Minority Interest')) or 0
        row['14-1.債務權益比'] = f"{ratio * 100:.2f}%"
        retained_2024 = get_value(b, y1, 'Retained Earnings')
        retained_2023 = get_value(b, y2, 'Retained Earnings')
        retained_2022 = get_value(b, y3, 'Retained Earnings')
        retained_2021 = get_value(b, y4, 'Retained Earnings')
        row['15-3.保留盈餘成長'] = f"{safe_divide((retained_2024 or 0) - (retained_2023 or 0), retained_2023 or 1)* 100:.2f}%"
        row['15-2.保留盈餘成長'] = f"{safe_divide((retained_2023 or 0) - (retained_2022 or 0), retained_2022 or 1)* 100:.2f}%"
        row['15-1.保留盈餘成長'] = f"{safe_divide((retained_2022 or 0) - (retained_2021 or 0), retained_2021 or 1)* 100:.2f}%"
        v4 = float(row['15-3.保留盈餘成長'].strip('%'))
        v3 = float(row['15-3.保留盈餘成長'].strip('%'))
        v2 = float(row['15-2.保留盈餘成長'].strip('%'))
        v1 = float(row['15-1.保留盈餘成長'].strip('%'))
        score = 0
        if v4 > v3:
            score += 1
        if v3 > v2:
            score += 1
        if v2 > v1:
            score += 1
        row['15-0.保留盈餘成長'] = score
        row['16-4.毛利'] = f"{safe_divide(get_value(i, y1, 'Gross Profit'), get_value(i, y1, 'Operating Revenue'))* 100:.2f}%"
        row['16-3.毛利'] = f"{safe_divide(get_value(i, y2, 'Gross Profit'), get_value(i, y2, 'Operating Revenue'))* 100:.2f}%"
        row['16-2.毛利'] = f"{safe_divide(get_value(i, y3, 'Gross Profit'), get_value(i, y3, 'Operating Revenue'))* 100:.2f}%"
        row['16-1.毛利'] = f"{safe_divide(get_value(i, y4, 'Gross Profit'), get_value(i, y4, 'Operating Revenue'))* 100:.2f}%"
        v4 = float(row['16-4.毛利'].strip('%'))
        v3 = float(row['16-3.毛利'].strip('%'))
        v2 = float(row['16-2.毛利'].strip('%'))
        v1 = float(row['16-1.毛利'].strip('%'))
        score = 0
        if v4 > v3:
            score += 1
        if v3 > v2:
            score += 1
        if v2 > v1:
            score += 1
        row['16-0.毛利'] = score
        row['17-4.營業效率'] = f"{safe_divide(get_value(i, y1, 'Selling General And Administration'), get_value(i, y1, 'Operating Revenue'))* 100:.2f}%"
        row['17-3.營業效率'] = f"{safe_divide(get_value(i, y2, 'Selling General And Administration'), get_value(i, y2, 'Operating Revenue'))* 100:.2f}%"
        row['17-2.營業效率'] = f"{safe_divide(get_value(i, y3, 'Selling General And Administration'), get_value(i, y3, 'Operating Revenue'))* 100:.2f}%"
        row['17-1.營業效率'] = f"{safe_divide(get_value(i, y4, 'Selling General And Administration'), get_value(i, y4, 'Operating Revenue'))* 100:.2f}%"
        v4 = float(row['17-4.營業效率'].strip('%'))
        v3 = float(row['17-3.營業效率'].strip('%'))
        v2 = float(row['17-2.營業效率'].strip('%'))
        v1 = float(row['17-1.營業效率'].strip('%'))
        score = 0
        if v4 < v3:
            score += 1
        if v3 < v2:
            score += 1
        if v2 < v1:
            score += 1
        row['17-0.營業效率'] = score
        row['18-4.非經常性項目比'] = f"{safe_divide(get_value(i, y1, 'Total Unusual Items'), get_value(i, y1, 'Operating Revenue'))* 100:.2f}%"
        row['18-3.非經常性項目比'] = f"{safe_divide(get_value(i, y2, 'Total Unusual Items'), get_value(i, y2, 'Operating Revenue'))* 100:.2f}%"
        row['18-2.非經常性項目比'] = f"{safe_divide(get_value(i, y3, 'Total Unusual Items'), get_value(i, y3, 'Operating Revenue'))* 100:.2f}%"
        row['18-1.非經常性項目比'] = f"{safe_divide(get_value(i, y4, 'Total Unusual Items'), get_value(i, y4, 'Operating Revenue'))* 100:.2f}%"
        v4 = float(row['18-4.非經常性項目比'].strip('%'))
        v3 = float(row['18-3.非經常性項目比'].strip('%'))
        v2 = float(row['18-2.非經常性項目比'].strip('%'))
        v1 = float(row['18-1.非經常性項目比'].strip('%'))
        score = 0
        if v4 < v3:
            score += 1
        if v3 < v2:
            score += 1
        if v2 < v1:
            score += 1
        row['18-0.非經常性項目比'] = score
        row['19-4.所得稅率'] = get_value(i, y1, 'Tax Rate For Calcs')
        row['19-3.所得稅率'] = get_value(i, y2, 'Tax Rate For Calcs')
        row['19-2.所得稅率'] = get_value(i, y3, 'Tax Rate For Calcs')
        row['19-1.所得稅率'] = get_value(i, y4, 'Tax Rate For Calcs')
        row['20-4.稀釋普通股比'] = f"{safe_divide((get_value(i, y1, 'Diluted Average Shares') or 0) - (get_value(i, y1, 'Basic Average Shares') or 0), get_value(i, y1, 'Basic Average Shares'))* 100:.2f}%"
        row['20-3.稀釋普通股比'] = f"{safe_divide((get_value(i, y2, 'Diluted Average Shares') or 0) - (get_value(i, y2, 'Basic Average Shares') or 0), get_value(i, y2, 'Basic Average Shares'))* 100:.2f}%"
        row['20-2.稀釋普通股比'] = f"{safe_divide((get_value(i, y3, 'Diluted Average Shares') or 0) - (get_value(i, y3, 'Basic Average Shares') or 0), get_value(i, y3, 'Basic Average Shares'))* 100:.2f}%"
        row['20-1.稀釋普通股比'] = f"{safe_divide((get_value(i, y4, 'Diluted Average Shares') or 0) - (get_value(i, y4, 'Basic Average Shares') or 0), get_value(i, y4, 'Basic Average Shares'))* 100:.2f}%"
        row['21-4.股價/銷貨比'] = f"{safe_divide(info.get('currentPrice'), safe_divide(get_value(i, y1, 'Operating Revenue'), get_value(b, y1, 'Total Equity Gross Minority Interest')))* 100:.2f}%"
        row['21-3.股價/銷貨比'] = f"{safe_divide(info.get('currentPrice'), safe_divide(get_value(i, y2, 'Operating Revenue'), get_value(b, y2, 'Total Equity Gross Minority Interest')))* 100:.2f}%"
        row['21-2.股價/銷貨比'] = f"{safe_divide(info.get('currentPrice'), safe_divide(get_value(i, y3, 'Operating Revenue'), get_value(b, y3, 'Total Equity Gross Minority Interest')))* 100:.2f}%"
        row['21-1.股價/銷貨比'] = f"{safe_divide(info.get('currentPrice'), safe_divide(get_value(i, y4, 'Operating Revenue'), get_value(b, y4, 'Total Equity Gross Minority Interest')))* 100:.2f}%"
        row['22-4.股價/帳面價值比'] = f"{safe_divide(info.get('currentPrice'), safe_divide(get_value(b, y1, 'Total Equity Gross Minority Interest'), get_value(b, y1, 'Ordinary Shares Number')))* 100:.2f}%"
        row['22-3.股價/帳面價值比'] = f"{safe_divide(info.get('currentPrice'), safe_divide(get_value(b, y2, 'Total Equity Gross Minority Interest'), get_value(b, y2, 'Ordinary Shares Number')))* 100:.2f}%"
        row['22-2.股價/帳面價值比'] = f"{safe_divide(info.get('currentPrice'), safe_divide(get_value(b, y3, 'Total Equity Gross Minority Interest'), get_value(b, y3, 'Ordinary Shares Number')))* 100:.2f}%"
        row['22-1.股價/帳面價值比'] = f"{safe_divide(info.get('currentPrice'), safe_divide(get_value(b, y4, 'Total Equity Gross Minority Interest'), get_value(b, y4, 'Ordinary Shares Number')))* 100:.2f}%"
        row['23.PE'] = info.get('trailingPE')
        fcf = get_value(c, y1, 'Free Cash Flow')
        market_cap = info.get('marketCap')
        row['24-4.現金報酬率'] = f"{safe_divide(fcf, (market_cap or 0) + (get_value(b, y1, 'Long Term Debt') or 0) - (get_value(b, y1, 'Cash Cash Equivalents And Short Term Investments') or 0))* 100:.2f}%"
        row['24-3.現金報酬率'] = f"{safe_divide(fcf, (market_cap or 0) + (get_value(b, y2, 'Long Term Debt') or 0) - (get_value(b, y2, 'Cash Cash Equivalents And Short Term Investments') or 0))* 100:.2f}%"
        row['24-2.現金報酬率'] = f"{safe_divide(fcf, (market_cap or 0) + (get_value(b, y3, 'Long Term Debt') or 0) - (get_value(b, y3, 'Cash Cash Equivalents And Short Term Investments') or 0))* 100:.2f}%"
        row['24-1.現金報酬率'] = f"{safe_divide(fcf, (market_cap or 0) + (get_value(b, y4, 'Long Term Debt') or 0) - (get_value(b, y4, 'Cash Cash Equivalents And Short Term Investments') or 0))* 100:.2f}%"

        data_rows.append(row)

    df = pd.DataFrame(data_rows)
     # 新增 DE 欄位：CI2+CD2+BY2+BT2+BL2+AU2+AP2+AL2+AG2+AB2+W2+R2+M2+H2
    cols_to_sum = [
        '1-0.自由現金銷貨百分率(5%)', 
        '2-0.營業利潤率(15%)', 
        '3-0.資產週轉率', 
        '4-0.ROA', 
        '5-0.財務槓桿比率', 
        '6-0.ROE', 
        '7-0.ROIC', 
        '8-0.應收銷貨成長比', 
        '9-0.存貨週轉率', 
        '13-0.速動比率', 
        '15-0.保留盈餘成長', 
        '16-0.毛利', 
        '17-0.營業效率', 
        '18-0.非經常性項目比']
    for col in cols_to_sum:
        if col not in df.columns:
            df[col] = 0  # 若沒有該欄位，就補 0

    df['SUM'] = df[cols_to_sum].sum(axis=1)

    return df   

# ========== API 路由 ==========
def main():
    # 定義代碼 ➜ 產業名稱 對應表
    industries = {
        '01': '水泥',
        '02': '食品',
        '03': '塑膠',
        '04': '紡織',
        '05': '電機',
        '06': '電器',
        '08': '玻陶',
        '09': '造紙',
        '10': '鋼鐵',
        '11': '橡膠',
        '12': '汽車',
        '14': '營造',
        '15': '航運',
        '16': '觀光',
        '17': '金融',
        '18': '貿易',
        '20': '其他',
        '21': '化學',
        '22': '生計',
        '23': '油電',
        '24': '半導體',
        '25': '電腦',
        '26': '光電',
        '27': '通信',
        '28': '電子',
        '29': '電子通路',
        '30': '資訊',
        '31': '其他電子',
        '32': '文創',
        '33': '農科',
        '35': '綠能',
        '36': '雲端',
        '37': '運動',
        '38': '居家'
    }

    output_path = 'company_financials_all.xlsx'
    output = io.BytesIO()

    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        for code, name in industries.items():
            logging.info(f"processing {code}{name} ...")
            raw_data = get_company_data(code)
            df = build_excel_dataframe(raw_data)
            sheet_name = f"{code}{name}"[:31]
            df.to_excel(writer, sheet_name=sheet_name, index=False)

    with open(output_path, 'wb') as f:
        f.write(output.getvalue())

    logging.info(f"\nfinished output：{output_path}")

if __name__ == '__main__':
    main()