from flask import Flask, request, send_file, jsonify
import yfinance as yf
import pandas as pd
import io
from collections.abc import MutableMapping

app = Flask(__name__)

# 定義欄位順序與中文翻譯
FIELD_ORDER = {
    'info': [
        ('address1', '地址1'),
        ('address2', '地址2'),
        ('city', '城市'),
        ('zip', '郵遞區號'),
        ('country', '國家'),
        ('phone', '電話'),
        ('fax', '傳真'),
        ('website', '官方網站'),
        ('industry', '產業'),
        ('industryKey', '產業代碼'),
        ('industryDisp', '產業顯示名稱'),
        ('sector', '部門（產業類別）'),
        ('sectorKey', '部門代碼'),
        ('sectorDisp', '部門顯示名稱'),
        ('longBusinessSummary', '公司業務簡介'),
        ('name', '姓名'),
        ('title', '職稱'),
        ('fiscalYear', '財政年度'),
        ('totalPay', '總薪酬（報酬）'),
        ('exercisedValue', '已行使股票價值'),
        ('unexercisedValue', '未行使股票價值'),
        ('companyOfficers', '公司高管清單'),
        ('previousClose', '前一日收盤價'),
        ('open', '今日開盤價'),
        ('dayLow', '當日最低價'),
        ('dayHigh', '當日最高價'),
        ('regularMarketPreviousClose', '正常交易市場前一收盤價'),
        ('regularMarketOpen', '正常交易市場開盤價'),
        ('regularMarketDayLow', '正常交易市場當日最低價'),
        ('regularMarketDayHigh', '正常交易市場當日最高價'),
        ('bid', '買進報價'),
        ('ask', '賣出報價'),
        ('bidSize', '買單數量'),
        ('askSize', '賣單數量'),
        ('volume', '成交量'),
        ('regularMarketVolume', '正常交易市場成交量'),
        ('averageVolume', '平均成交量（3個月）'),
        ('averageVolume10days', '平均成交量（10日）'),
        ('averageDailyVolume10Day', '平均日成交量（10日）'),
        ('regularMarketPrice', '市場當前價格'),
        ('regularMarketChange', '當日價格變動額'),
        ('regularMarketChangePercent', '當日價格變動百分比'),
        ('currentPrice', '目前價格'),
        ('marketCap', '市值'),
        ('enterpriseValue', '企業價值'),
        ('priceToSalesTrailing12Months', '本益比（過去12個月）'),
        ('bookValue', '每股淨值'),
        ('priceToBook', '市價對淨值比'),
        ('totalRevenue', '總收入'),
        ('revenuePerShare', '每股營收'),
        ('netIncomeToCommon', '普通股東淨利'),
        ('trailingEps', '每股盈餘（EPS，過去12個月）'),
        ('epsTrailingTwelveMonths', '每股盈餘（EPS，TTM）'),
        ('grossProfits', '毛利'),
        ('ebitda', '稅息折舊及攤銷前盈餘（EBITDA）'),
        ('operatingCashflow', '營運現金流'),
        ('freeCashflow', '自由現金流'),
        ('totalCash', '現金總額'),
        ('totalCashPerShare', '每股現金'),
        ('totalDebt', '負債總額'),
        ('debtToEquity', '負債權益比'),
        ('quickRatio', '速動比率'),
        ('currentRatio', '流動比率'),
        ('profitMargins', '淨利率'),
        ('grossMargins', '毛利率'),
        ('ebitdaMargins', 'EBITDA 利潤率'),
        ('operatingMargins', '營業利潤率'),
        ('revenueGrowth', '收入成長率'),
        ('returnOnAssets', '資產報酬率（ROA）'),
        ('returnOnEquity', '股東權益報酬率（ROE）'),
        ('symbol', '股票代碼'),
        ('exchange', '交易所代碼'),
        ('fullExchangeName', '交易所名稱'),
        ('quoteType', '報價類型'),
        ('typeDisp', '類型顯示名稱'),
        ('currency', '貨幣'),
        ('tradeable', '是否可交易'),
        ('cryptoTradeable', '是否為加密貨幣'),
        ('marketState', '市場狀態（如：CLOSED）'),
        ('exchangeTimezoneName', '交易所時區名稱'),
        ('gmtOffSetMilliseconds', 'GMT 時差（毫秒）'),
        ('lastDividendValue', '最近一次股息金額'),
        ('lastDividendDate', '最近一次股息發放日期'),
        ('exDividendDate', '除息日'),
        ('payoutRatio', '股利支付率'),
        ('trailingAnnualDividendRate', '年度股息率'),
        ('trailingAnnualDividendYield', '年度股息殖利率'),
        ('fiveYearAvgDividendYield', '5年平均股息殖利率'),
        ('lastSplitFactor', '最近一次股票分割比'),
        ('lastSplitDate', '最近一次股票分割日期'),
        ('beta', '貝塔係數（市場風險指標）'),
        ('fiftyTwoWeekLow', '52週最低價'),
        ('fiftyTwoWeekHigh', '52週最高價'),
        ('fiftyTwoWeekRange', '52週價格區間'),
        ('fiftyTwoWeekChange', '52週價格變化'),
        ('fiftyTwoWeekChangePercent', '52週價格變化百分比'),
        ('allTimeHigh', '歷史最高價'),
        ('allTimeLow', '歷史最低價'),
        ('fiftyDayAverage', '50日平均價'),
        ('twoHundredDayAverage', '200日平均價'),
        ('sharesOutstanding', '已發行股票數'),
        ('floatShares', '流通股數'),
        ('heldPercentInsiders', '內部人持股比例'),
        ('heldPercentInstitutions', '機構持股比例'),
        ('impliedSharesOutstanding', '推估流通股數'),
    ],
    'balance_sheet': [
        ('Total Assets', '總資產'),
        ('Current Assets', '流動資產'),
        ('Cash Cash Equivalents And Short Term Investments', '現金與短期投資總和'),
        ('Cash And Cash Equivalents', '現金與等同現金資產'),
        ('Other Short Term Investments', '其他短期投資'),
        ('Accounts Receivable', '應收帳款'),
        ('Gross Accounts Receivable', '應收帳款總額'),
        ('Taxes Receivable', '應收稅款'),
        ('Other Receivables', '其他應收款'),
        ('Inventory', '存貨'),
        ('Prepaid Assets', '預付資產'),
        ('Other Current Assets', '其他流動資產'),
        ('Total Non Current Assets', '非流動資產'),
        ('Net PPE', '淨固定資產'),
        ('Gross PPE', '固定資產總額'),
        ('Other Properties', '其他資產'),
        ('Construction In Progress', '在建工程'),
        ('Investment Properties', '投資性不動產'),
        ('Non Current Prepaid Assets', '非流動預付資產'),
        ('Non Current Deferred Taxes Assets', '非流動遞延稅資產'),
        ('Goodwill And Other Intangible Assets', '商譽及其他無形資產'),
        ('Defined Pension Benefit', '定義福利年金資產'),
        ('Long Term Equity Investment', '長期股權投資'),
        ('Total Liabilities Net Minority Interest', '總負債（不含少數權益）'),
        ('Current Liabilities', '流動負債'),
        ('Current Provisions', '流動準備金'),
        ('Current Debt And Capital Lease Obligation', '短期借款與租賃總和'),
        ('Current Debt', '短期借款'),
        ('Current Capital Lease Obligation', '短期資本租賃負債'),
        ('Payables', '應付款項總計'),
        ('Accounts Payable', '應付帳款'),
        ('Other Payable', '其他應付款'),
        ('Total Tax Payable', '應付稅款總額'),
        ('Other Current Liabilities', '其他流動負債'),
        ('Total Non Current Liabilities Net Minority Interest', '總非流動負債'),
        ('Long Term Debt And Capital Lease Obligation', '長期借款與租賃負債總和'),
        ('Long Term Debt', '長期借款'),
        ('Long Term Capital Lease Obligation', '長期資本租賃負債'),
        ('Other Non Current Liabilities', '其他非流動負債'),
        ('Non Current Deferred Taxes Liabilities', '非流動遞延稅款負債'),
        ('Non Current Pension And Other Postretirement Benefit Plans', '非流動退休與年金計劃'),
        ('Total Equity Gross Minority Interest', '總股東權益（含少數股東權益）'),
        ('Common Stock Equity', '普通股權益／股東權益'),
        ('Capital Stock', '股本／普通股'),
        ('Ordinary Shares Number', '普通股股數'),
        ('Share Issued', '已發行股數'),
        ('Treasury Shares Number', '庫藏股股數'),
        ('Additional Paid In Capital', '資本公積'),
        ('Retained Earnings', '保留盈餘'),
        ('Other Equity Interest', '其他股權權益'),
        ('Treasury Stock', '庫藏股'),
        ('Minority Interest', '少數股東權益'),
        ('Total Capitalization', '總資本（負債 + 權益）'),
        ('Total Debt', '總負債（借款）'),
        ('Capital Lease Obligations', '資本租賃負債（總）'),
        ('Net Debt', '淨負債(總負債-現金)'),
        ('Invested Capital', '投資資本(淨負債 + 股東權益 + 其他長期資本項目)'),
        ('Working Capital', '營運資金(流動資產 - 流動負債)'),
        ('Tangible Book Value', '有形帳面價值(股東權益 - 無形資產（如商譽、專利等）)'),
    ],
    'cash_flow': [
        ('Operating Cash Flow', '營運現金流'),
        ('Net Income From Continuing Operations', '持續經營淨利'),
        ('Depreciation And Amortization', '折舊與攤銷'),
        ('Depreciation', '折舊'),
        ('Amortization Cash Flow', '攤銷'),
        ('Other Non Cash Items', '其他非現金項目'),
        ('Provision and Write Off of Assets', '資產撥備及沖銷'),
        ('Change In Working Capital', '營運資本變動'),
        ('Change In Receivables', '應收帳款變動'),
        ('Change In Inventory', '存貨變動'),
        ('Change In Prepaid Assets', '預付資產變動'),
        ('Change In Payable', '應付款項變動'),
        ('Change In Other Current Assets', '其他流動資產變動'),
        ('Change In Other Current Liabilities', '其他流動負債變動'),
        ('Interest Received CFO', '已收利息（營運項下）'),
        ('Interest Paid CFO', '已付利息（營運項下）'),
        ('Taxes Refund Paid', '稅項退回／支付'),
        ('Stock Based Compensation', '股票為基礎的薪酬'),
        ('Investing Cash Flow', '投資現金流'),
        ('Capital Expenditure', '資本支出'),
        ('Net PPE Purchase And Sale', '固定資產買賣淨額'),
        ('Purchase Of PPE', '購置固定資產'),
        ('Sale Of PPE', '出售固定資產'),
        ('Net Investment Purchase And Sale', '投資買賣淨額'),
        ('Purchase Of Investment', '購買投資'),
        ('Sale Of Investment', '出售投資'),
        ('Dividends Received CFI', '所得股利（投資項下）'),
        ('Net Intangibles Purchase And Sale', '無形資產買賣淨額'),
        ('Purchase Of Intangibles', '購置無形資產'),
        ('Net Other Investing Changes', '其他投資活動變動淨額'),
        ('Net Business Purchase And Sale', '買賣企業淨額'),
        ('Purchase Of Business', '收購企業'),
        ('Financing Cash Flow', '融資現金流'),
        ('Net Issuance Payments Of Debt', '發行／償還債務淨額'),
        ('Issuance Of Debt', '發行債務'),
        ('Repayment Of Debt', '償還債務'),
        ('Net Short Term Debt Issuance', '短期借款淨變動'),
        ('Short Term Debt Issuance', '發行短期債務'),
        ('Short Term Debt Payments', '償還短期債務'),
        ('Net Long Term Debt Issuance', '長期借款淨變動'),
        ('Long Term Debt Issuance', '發行長期債務'),
        ('Long Term Debt Payments', '償還長期債務'),
        ('Common Stock Issuance', '發行普通股（淨額）'),
        ('Issuance Of Capital Stock', '發行股本'),
        ('Cash Dividends Paid', '現金股利支付'),
        ('Net Other Financing Charges', '其他融資費用（淨額）'),
        ('Beginning Cash Position', '期初現金'),
        ('Effect Of Exchange Rate Changes', '匯率變動影響'),
        ('Changes In Cash', '現金變動'),
        ('End Cash Position', '期末現金'),
        ('Free Cash Flow', '自由現金流'),
    ],
    'income_statement': [
        ('Total Revenue', '總營收'),
        ('Operating Revenue', '營業收入'),
        ('Cost Of Revenue', '營業成本'),
        ('Reconciled Cost Of Revenue', '調整後營業成本'),
        ('Gross Profit', '營業毛利'),
        ('Operating Expense', '營業費用'),
        ('Selling General And Administration', '銷售與一般行政費用'),
        ('Selling And Marketing Expense', '銷售與行銷費用'),
        ('General And Administrative Expense', '一般與行政費用'),
        ('Research And Development', '研發費用'),
        ('Operating Income', '營業收入'),
        ('Reconciled Depreciation', '折舊與攤銷（調整後）'),
        ('Depreciation', '折舊'),
        ('EBITDA', '稅息折舊攤銷前盈餘'),
        ('Normalized EBITDA', '正常化EBITDA'),
        ('EBIT', '息前稅前盈餘'),
        ('Pretax Income', '稅前淨利'),
        ('Tax Provision', '所得稅費用'),
        ('Tax Rate For Calcs', '計算用稅率'),
        ('Net Income', '淨利'),
        ('Minority Interests', '少數股東權益'),
        ('Net Income Common Stockholders', '普通股股東淨利'),
        ('Net Income From Continuing Operation Net Minority Interest', '持續經營業務淨利（不含少數股權）'),
        ('Net Income Continuous Operations', '持續經營業務淨利'),
        ('Net Income From Continuing And Discontinued Operation', '持續與非持續業務淨利'),
        ('Net Income Including Noncontrolling Interests', '淨利（含非控制權益）'),
        ('Diluted NI Availto Com Stockholders', '攤薄後普通股可得淨利'),
        ('Otherunder Preferred Stock Dividend', '優先股股利（其他）'),
        ('Diluted EPS', '攤薄每股盈餘'),
        ('Basic EPS', '基本每股盈餘'),
        ('Diluted Average Shares', '攤薄後平均股數'),
        ('Basic Average Shares', '基本平均股數'),
        ('Total Unusual Items', '非經常性項目總額'),
        ('Total Unusual Items Excluding Goodwill', '非經常性項目（不含商譽）'),
        ('Tax Effect Of Unusual Items', '非經常性項目的稅務影響'),
        ('Normalized Income', '正常化後淨利'),
        ('Special Income Charges', '特別收益／損失'),
        ('Other Special Charges', '其他特殊損失'),
        ('Write Off', '資產沖銷'),
        ('Other Non Operating Income Expenses', '其他非營業收入／費用'),
        ('Interest Expense', '利息費用'),
        ('Interest Income', '利息收入'),
        ('Net Interest Income', '淨利息收入'),
        ('Net Non Operating Interest Income Expense', '非營業利息收支淨額'),
        ('Interest Expense Non Operating', '非營業利息費用'),
        ('Interest Income Non Operating', '非營業利息收入'),
    ]
}

def remove_timezone(df):
    """移除 DataFrame 或 Series 裡的 timezone 資訊"""
    if isinstance(df, pd.Series):
        if pd.api.types.is_datetime64_any_dtype(df):
            return df.dt.tz_localize(None)
        return df
    elif isinstance(df, pd.DataFrame):
        for col in df.select_dtypes(include=['datetimetz']).columns:
            df[col] = df[col].dt.tz_localize(None)
        if isinstance(df.index, pd.DatetimeIndex):
            df.index = df.index.tz_localize(None)
        return df
    return df

def flatten_dict(d, parent_key=()):
    """把多層 dict 攤平成 [(path_tuple, value)]"""
    items = []
    for k, v in d.items():
        new_key = parent_key + (str(k),)
        if isinstance(v, MutableMapping):
            items.extend(flatten_dict(v, new_key))
        else:
            items.append((new_key, v))
    return items

def collapse_repeated_keys(flat_items):
    """對相同層級的重複 key 留白，只顯示第一次"""
    rows = []
    last_keys = []
    for path, value in flat_items:
        row = list(path) + [value]
        for i in range(len(path)):
            if len(last_keys) > i and last_keys[i] == path[i]:
                row[i] = ''
            else:
                break
        rows.append(row)
        last_keys = path
    return rows

def adjust_column_width(worksheet):
    """自動調整 Excel 工作表的欄寬以適應內容"""
    for col in worksheet.columns:
        max_length = 0
        column = col[0].column_letter  # 獲取欄位字母（如 A, B）
        for cell in col:
            try:
                # 計算儲存格內容的長度（考慮中文字符）
                cell_value = str(cell.value) if cell.value is not None else ""
                length = sum(2 if ord(char) > 127 else 1 for char in cell_value)  # 中文字符算2個單位
                max_length = max(max_length, length)
            except:
                pass
        adjusted_width = min(max_length + 2, 100)  # 增加一點間距，最大寬度限制為100
        worksheet.column_dimensions[column].width = adjusted_width

@app.route('/')
def get_stock_data():
    ticker = request.args.get('code')
    if not ticker:
        return jsonify({'error': '請提供 ?code= 股票代號，如 2330.TW'}), 400

    try:
        stock = yf.Ticker(ticker)
        company = {
            'data': {
                'info': stock.info,
                'income_statement': stock.income_stmt,
                'balance_sheet': stock.balance_sheet,
                'cash_flow': stock.cashflow,
                'dividends': stock.dividends,
                'earnings_history': stock.earnings_history,
            }
        }

        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            for key, value in company['data'].items():
                try:
                    if isinstance(value, pd.DataFrame):
                        df = remove_timezone(value.copy())
                        # 根據 FIELD_ORDER 重新排序並翻譯欄位名稱
                        if key in FIELD_ORDER:
                            ordered_cols = [col for col, _ in FIELD_ORDER[key] if col in df.index]
                            df = df.loc[ordered_cols]
                            df.index = [FIELD_ORDER[key][[c[0] for c in FIELD_ORDER[key]].index(idx)][1] for idx in df.index]
                        df.to_excel(writer, sheet_name=key)
                    elif isinstance(value, pd.Series):
                        df = remove_timezone(value.to_frame())
                        df.to_excel(writer, sheet_name=key)
                    elif isinstance(value, dict):
                        # 展開 dict 並根據 FIELD_ORDER 排序
                        flat_items = flatten_dict(value)
                        if key in FIELD_ORDER:
                            ordered_items = []
                            for field, _ in FIELD_ORDER[key]:
                                for path, val in flat_items:
                                    if path[-1] == field:
                                        ordered_items.append((path, val))
                                        break
                            flat_items = ordered_items
                        collapsed = collapse_repeated_keys(flat_items)
                        df = pd.DataFrame(collapsed)
                        # 將欄位名稱翻譯成中文
                        if key in FIELD_ORDER:
                            headers = ['' for _ in range(len(df.columns) - 1)] + ['數值']
                            if key == 'info':
                                df.columns = headers
                                for i, (path, _) in enumerate(flat_items):
                                    df.iloc[i, -2] = FIELD_ORDER[key][[c[0] for c in FIELD_ORDER[key]].index(path[-1])][1]
                            else:
                                df.columns = headers
                        df.to_excel(writer, sheet_name=key, index=False, header=True)
                    else:
                        try:
                            df = pd.DataFrame([value])
                            df.to_excel(writer, sheet_name=key)
                        except Exception as e:
                            pd.DataFrame({'error': [str(e)]}).to_excel(writer, sheet_name=key)
                    
                    # 自動調整欄寬
                    worksheet = writer.sheets[key]
                    adjust_column_width(worksheet)

                except Exception as e:
                    pd.DataFrame({'error': [str(e)]}).to_excel(writer, sheet_name=key)
                    worksheet = writer.sheets[key]
                    adjust_column_width(worksheet)

        output.seek(0)
        filename = f"{ticker}_data.xlsx"

        return send_file(
            output,
            as_attachment=True,
            download_name=filename,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)