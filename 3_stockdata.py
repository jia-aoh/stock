import requests
import yfinance as yf
import pandas as pd
import numpy as np
import math
import time
import random
import os
from datetime import datetime

# import urllib3
# urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 避免 key 型別問題
def convert_keys_to_str(d):
    if isinstance(d, dict):
        return {str(k): convert_keys_to_str(v) for k, v in d.items()}
    elif isinstance(d, list):
        return [convert_keys_to_str(i) for i in d]
    else:
        return d

# 抓取台灣股票代號
url = "https://openapi.twse.com.tw/v1/opendata/t187ap06_L_ci"
response = requests.get(url, verify=False)
stocks_list = response.json()

# 設定查詢範圍
current_index = 0
stocks = ["1103.TW", "1307.TW", "1477.TW", "2330.TW", "2412.TW", "3008.TW"]  # 範例：可替換成你的完整清單

# stocks = [str(item['公司代號']) + '.TW' for item in stocks_list[current_index : current_index + 1015]]
# stocks = [
#     "1103.TW", "1110.TW", 
#     "1217.TW", "7743.TWO", "1220.TW", "1294.TWO",
#     "1307.TW", "9950.TWO", "4305.TWO",
#     "1402.TW", "1477.TW", "1475.TW",
#     "4575.TWO", "4506.TWO", "3379.TWO", "1532.TW", "7709.TWO", "6122.TWO", "4502.TWO", "2237.TWO", "1540.TW", "8996.TW", "2249.TWO", "2245.TWO", "1519.TW", "1514.TW", "1504.TW", "1503.TW", "8222.TW", "4572.TW", "4532.TW", "4563.TWO", "4527.TWO",
#     "1618.TW", "1603.TW", "1623.TWO",
#     "1809.TW", "1806.TW",
#     "1909.TW",
#     "2063.TWO", "2072.TWO", "2010.TW", "2008.TW", "9958.TW", "3004.TW",
#     "2109.TW", "2102.TW", "2101.TW",
#     "2243.TW", "2236.TW", "2497.TW", "2248.TW", "2228.TW", "7732.TW", "1522.TW", "1524.TW", "1319.TW", "6605.TW",
#     "5514.TWO", "1456.TW", "5531.TW", "3266.TW", "2501.TW", "4416.TWO", "2539.TW", "5520.TWO", "2718.TWO", "2530.TW", "5455.TWO",
#     "2634.TW", "6757.TW", "2630.TW", "2646.TW",
#     "5703.TWO", "4530.TWO", "2751.TWO", "2734.TWO", "5301.TWO", "2755.TWO", "2739.TW", "8940.TW", "6961.TWO", "2748.TW", "2705.TW", "8077.TWO", "1268.TWO",
#     "2855.TW", "6028.TWO", "6035.TWO",
#     "2913.TW", "2911.TW", "2901.TW",
#     "5314.TWO", "8463.TW", "7516.TWO", "7818.TWO", "3284.TWO", "1416.TW", "6585.TW", "8936.TWO", "2496.TW", "2724.TWO", "6199.TWO", "6832.TWO", "6625.TW", "8401.TWO", "8421.TWO", "8426.TWO",
#     "4766.TW", "4763.TW", "1708.TW", 
#     "4153.TWO", "4911.TWO", "6794.TW", "6955.TW", "4161.TWO", "7814.TWO", "4129.TWO", "4186.TWO", "4771.TW", "8432.TWO", "1783.TW", "6446.TW", "6808.TWO", "1760.TW", "3184.TWO", "4114.TWO", "4160.TWO", "4166.TWO", "4746.TW", "6733.TWO", "8409.TWO", "4150.TWO", "4173.TWO", "5312.TWO", "6523.TWO", "6703.TWO", "6815.TWO", "6841.TWO", "6918.TW", "6931.TW", "7561.TWO", "8403.TWO",
#     "8926.TW", "9918.TW", "8917.TWO",
#     "2363.TW", "6854.TW", "3135.TW", "7749.TW", "7828.TWO", "4967.TW", "6223.TWO", "3041.TW", "6788.TWO", "6819.TWO",
#     "3013.TW", "8210.TW", "2364.TW", "2495.TW", "3017.TW", "3088.TWO", "3494.TW", "3693.TWO", "6117.TW", "2362.TW", "2365.TW", "6577.TWO", "3712.TW", "6680.TWO",
#     "3633.TWO", "6787.TWO", "2374.TW", "4933.TWO", "5248.TWO", "3406.TW", "3622.TW", "5251.TWO", "5230.TWO", "7753.TWO",
#     "6818.TWO", "4909.TWO", "8176.TWO", "2424.TW", "3025.TW", "4904.TW", "3047.TW", "3596.TW", "3694.TW", "6863.TW", "3095.TWO", "4979.TWO", "5353.TWO", "5388.TW", "6285.TW",
#     "6197.TW", "2402.TW", "3229.TW", "3310.TWO", "3689.TWO", "1582.TW", "3290.TWO", "8038.TWO", "1471.TW", "2355.TW", "2392.TW", "3308.TW", "6133.TW", "6224.TW", "6407.TWO",
#     "5434.TW", "8067.TWO", "3528.TW",
#     "5203.TW", "6738.TWO", "7841.TWO", "6884.TWO", "2453.TW", "6214.TW",
#     "6139.TW", "6739.TWO", "2488.TW", "3617.TW", "4588.TW", "7821.TWO", "2312.TW", "3289.TWO", "6613.TWO", "6722.TWO", "6826.TWO", "6855.TWO", "7728.TWO",
#     "3293.TWO", "8446.TWO", "2926.TWO", "6428.TWO", "6596.TWO",
#     "6946.TWO", "6951.TW", "6923.TW", "9930.TW", "5292.TW", "6944.TW", "7583.TWO", "1343.TWO", "8087.TWO",
#     "2640.TWO", "7547.TWO", "7721.TW", "7738.TWO", "7805.TWO", "7765.TW", "7747.TWO", "8487.TW",
#     "8462.TW", "1736.TW", "2940.TWO", "6768.TW", "8467.TW",
#     "6754.TW","2924.TWO","3171.TWO","6807.TW"
#     ]

# 下載資料
data = {}

for symbol in stocks:
    max_retries = 3  # 第一次 + 2 次重試
    for attempt in range(max_retries):
        try:
            ticker = yf.Ticker(symbol)
            symbol_data = {
                "symbol": symbol,
                "info": convert_keys_to_str(ticker.info),
                "growth": convert_keys_to_str(
                    ticker.get_growth_estimates().to_dict()
                    if ticker.get_growth_estimates() is not None else {}
                ),
                "balance_sheet": convert_keys_to_str(
                    ticker.balance_sheet.to_dict()
                    if ticker.balance_sheet is not None else {}
                ),
                "income_statement": convert_keys_to_str(
                    ticker.financials.to_dict()
                    if ticker.financials is not None else {}
                ),
                "cashflow": convert_keys_to_str(
                    ticker.cashflow.to_dict()
                    if ticker.cashflow is not None else {}
                ),
                "price_targets": convert_keys_to_str(
                    ticker.get_analyst_price_targets()
                    if ticker.get_analyst_price_targets() is not None else {}
                )
            }
            data[symbol] = symbol_data
            print(f"✅ Fetched {symbol} successfully.")
            break  # 成功就跳出 retry 迴圈
        except Exception as e:
            print(f"⚠️ Error fetching {symbol} (try {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                # 等待再試一次（避免 API 限速封鎖）
                time.sleep(3 + random.uniform(0, 2))
            else:
                print(f"❌ Failed to fetch {symbol} after {max_retries} attempts.")
    # 控制整體下載節奏（避免被封）
    time.sleep(random.uniform(0.5, 1))

# 財務分析與評估
y2024 = "2024-12-31 00:00:00"
y2023 = "2023-12-31 00:00:00"
y2022 = "2022-12-31 00:00:00"
y2021 = "2021-12-31 00:00:00"

results = []

def get_growth_series(d, keys):
    """取出連續年度的數值，若皆為遞增則回傳 True"""
    values = [d[y].get(keys) for y in [y2021, y2022, y2023, y2024] if y in d]
    return len(values) == 4 and all(isinstance(v, (int, float)) for v in values) and values == sorted(values)

def safe_get(d, *keys, default=0):
    """安全取值，避免 KeyError"""
    for k in keys:
        d = d.get(k, {})
    return d if isinstance(d, (int, float)) else default

results = []

for symbol, d in data.items():
    try:
        cf, growth, bs, info, inc = d['cashflow'], d['growth'], d['balance_sheet'], d['info'], d['income_statement']
        price_targets = d.get('price_targets', {})
        low_target = price_targets.get('low', np.nan)

        # 基本值
        fcf = safe_get(cf, y2024, 'Free Cash Flow')
        if not fcf:
            continue

        growth_rate = growth.get('stockTrend', {}).get('+1y', 0) or 0
        if isinstance(growth_rate, float) and math.isnan(growth_rate):
            growth_rate = 0

        cash = safe_get(bs, y2024, 'Cash And Cash Equivalents')
        totalDebt = info.get('totalDebt', 0)
        shares = info.get('sharesOutstanding', 1)
        price = info.get('currentPrice', np.nan)

        # --- DCF ---
        terminalGrowth = 1.03
        discount = 0.1
        dcf = sum((fcf * ((1 + growth_rate) ** t)) / ((1 + discount) ** t) for t in range(1, 6))
        dcf += ((fcf * ((1 + growth_rate) ** 5)) * terminalGrowth / (discount - (terminalGrowth - 1))) / ((1 + discount) ** 5)
        dcf = (dcf + cash - totalDebt) / shares

        margin = (dcf - price) / price * 100 if price else np.nan

        # --- 各種 flag ---
        flags = {
            'trailingPE': 'v' if info.get('trailingPE', 99) < 25 else '',
            'currentRatio': 'v' if info.get('currentRatio', 0) > 1.5 else '',
            'totalRevenue': 'v' if get_growth_series(inc, 'Total Revenue') else '',
            'netIncome': 'v' if get_growth_series(inc, 'Net Income') else '',
            'debtToNetIncome': 'v' if safe_get(inc, y2024, 'Net Income') and totalDebt < inc[y2024]['Net Income'] * 4 else '',
            'operatingVsInvesting': 'v' if safe_get(cf, y2024, 'Operating Cash Flow') > safe_get(cf, y2024, 'Investing Cash Flow') else '',
            'operatingVsFinancing': 'v' if safe_get(cf, y2024, 'Operating Cash Flow') > safe_get(cf, y2024, 'Financing Cash Flow') else '',
            'freeCashFlow': 'v' if get_growth_series(cf, 'Free Cash Flow') else ''
        }

        v_count = sum(v == 'v' for v in flags.values())

        results.append({
            'v_count': v_count,
            'symbol': symbol,
            'currentPrice': price if price is not None else 'N/A',
            'low_target': low_target,
            'dcf': round(dcf, 2),
            'margin': f"{round(margin, 2)}%",
            **flags
        })

    except Exception as e:
        print(f"錯誤處理 {symbol}: {e}")

# 輸出 excel
timestamp = datetime.now().strftime("%Y%m%d%H%M")
filename = f"stocks_analysis_{timestamp}.xlsx"

pd.DataFrame(results).to_excel(filename, index=False, engine="openpyxl")

print(f"✔ Analysis successfully！\n - {filename}")
