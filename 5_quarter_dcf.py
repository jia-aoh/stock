from flask import Flask
import yfinance as yf
import pandas as pd

app = Flask(__name__)

# ==== 財務資料抓取函數 ====
def fetch_financials(ticker_symbol):
    ticker = yf.Ticker(ticker_symbol)
    df = ticker.quarterly_financials
    df.index = df.index.astype(str)
    df.columns = df.columns.astype(str)
    return df.to_dict()

def fetch_shares(ticker_symbol):
    ticker = yf.Ticker(ticker_symbol)
    info = ticker.info
    shares = info.get("sharesOutstanding") or info.get("floatShares")
    return shares

def fetch_cash_and_debt(ticker_symbol):
    ticker = yf.Ticker(ticker_symbol)
    info = ticker.info
    cash = info.get("totalCash", 0) or 0
    debt = info.get("totalDebt", 0) or 0
    return cash, debt

def fetch_current_price(ticker_symbol):
    ticker = yf.Ticker(ticker_symbol)
    price = ticker.info.get("currentPrice") or ticker.history(period="1d")['Close'][-1]
    return price

def calculate_quarterly_dcf_variable(ticker_symbol, financial_json, shares, annual_growth=0.05, annual_discount=0.1, terminal_growth=0.03):
    df = pd.DataFrame(financial_json).T
    df.index = pd.to_datetime(df.index)
    
    df['EBIT'] = df.get('EBIT', 0).fillna(0)
    df['Tax Rate For Calcs'] = df.get('Tax Rate For Calcs', 0).fillna(0)
    df['Reconciled Depreciation'] = df.get('Reconciled Depreciation', 0).fillna(0)
    
    df['NOPAT'] = df['EBIT'] * (1 - df['Tax Rate For Calcs'])
    df['FCF'] = df['NOPAT'] + df['Reconciled Depreciation']
    
    q_growth = (1 + annual_growth) ** (1/4) - 1
    q_discount = (1 + annual_discount) ** (1/4) - 1

    df = df.sort_index()
    num_quarters = len(df)
    
    fcf = df.iloc[-1]['FCF']
    
    dcf = 0
    for t in range(1, num_quarters + 1):
        dcf += fcf * ((1 + q_growth) ** t) / ((1 + q_discount) ** t)
    
    fcf_last = fcf * ((1 + q_growth) ** num_quarters)
    terminal_value = fcf_last * (1 + terminal_growth) / (q_discount - terminal_growth/4)
    terminal_value /= (1 + q_discount) ** num_quarters
    
    total_dcf = dcf + terminal_value
    
    cash, debt = fetch_cash_and_debt(ticker_symbol)
    
    price_per_share = (total_dcf + cash - debt) / shares if shares else None
    
    return total_dcf, price_per_share

# ==== Flask 路由 ====
@app.route("/")
def index():
    tickers = ["4527.TWO","3088.TWO","3617.TW","2248.TW","5520.TWO","2748.TW","7516.TWO",
               "6585.TW","6625.TW","4763.TW","4161.TWO","8432.TWO","8487.TW","4979.TWO",
               "6613.TWO","5292.TW","8487.TW","00981A.TW"]
    
    html = "<h1>Quarterly DCF Results</h1>"
    html += "<table border='1' cellpadding='5'>"
    html += "<tr><th>Ticker</th><th>Total DCF</th><th>Estimated Price per Share</th><th>Current Price</th><th>Margin of Safety (%)</th><th>Error</th></tr>"
    
    for ticker_symbol in tickers:
        try:
            financial_json = fetch_financials(ticker_symbol)
            shares = fetch_shares(ticker_symbol)
            total_dcf, price_per_share = calculate_quarterly_dcf_variable(
                ticker_symbol,
                financial_json,
                shares
            )
            current_price = fetch_current_price(ticker_symbol)
            margin = ((price_per_share - current_price) / price_per_share * 100) if price_per_share and current_price else None
            
            html += f"<tr><td>{ticker_symbol}</td><td>{round(total_dcf,2)}</td><td>{round(price_per_share,2) if price_per_share else 'N/A'}</td><td>{round(current_price,2) if current_price else 'N/A'}</td><td>{round(margin,2) if margin else 'N/A'}</td><td></td></tr>"
        except Exception as e:
            html += f"<tr><td>{ticker_symbol}</td><td></td><td></td><td></td><td></td><td>{str(e)}</td></tr>"
    
    html += "</table>"
    return html

# ==== 主程式 ====
if __name__ == "__main__":
    app.run(debug=True)
