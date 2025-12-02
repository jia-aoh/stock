from flask import Flask, jsonify, request, Response
import requests
import yfinance as yf
import pandas as pd
import math
import time
import logging
import json

# 啟用 logging
logging.basicConfig(level=logging.INFO)

app = Flask(__name__)

# ========== 公用資料清理函式 ==========

def clean_value(v):
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    if isinstance(v, pd.Timestamp):
        return v.isoformat()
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
        return df.dropna().to_dict()
    elif isinstance(df, pd.DataFrame):
        df = df.dropna(how="all")
        df.index = df.index.map(str)
        df.columns = df.columns.map(str)
        return df.to_dict()
    return {}

# ========== 快取公司清單（避免每次重新下載） ==========
_cached_market_data = None
_cache_time = 0
CACHE_TTL = 3600  # 秒數，1 小時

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

# ========== 抓取公司清單資料（台灣三大市場） ==========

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

# ========== 抓取個別公司 yfinance 財務資料 ==========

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

# ========== 主邏輯：依產業篩選公司，並抓取其財報 ==========

def get_company_data(industry_code=None):
    companies = get_cached_market_data()
    if industry_code:
        companies = [c for c in companies if c.get('IndustryCode') == industry_code]
    companies.sort(key=lambda x: x['CompanyCode'])  # 根據代碼排序
    return fetch_yfinance_data(companies)

# ========== Flask 路由 ==========

@app.route('/company_data')
def company_data():
    industry_code = request.args.get('IndustryCode')
    raw_data = get_company_data(industry_code)
    cleaned = clean_data(raw_data)
    json_str = json.dumps(cleaned, ensure_ascii=False, sort_keys=False)
    return Response(json_str, mimetype='application/json')

# ========== 啟動伺服器 ==========
if __name__ == '__main__':
    app.run(debug=True)
