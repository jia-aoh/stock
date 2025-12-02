from flask import Flask, render_template_string, request
from datetime import datetime, timedelta
import yfinance as yf
import pandas as pd
from pypfopt import expected_returns, risk_models, EfficientFrontier
from pypfopt.discrete_allocation import DiscreteAllocation, get_latest_prices

app = Flask(__name__)

# 優化計算邏輯
def calculate_portfolio(tickers, risk_model_choice, total_portfolio_value):
    # 讀取股票數據
    start = datetime.today() - timedelta(days=365)
    df = yf.download(tickers, start=start, auto_adjust=True)["Close"].ffill().dropna()

    # 計算預期回報
    mu = expected_returns.mean_historical_return(df)

    # 根據風險模型選擇不同的協方差矩陣
    if risk_model_choice == 'sample_cov':
        S = risk_models.sample_cov(df)
    elif risk_model_choice == 'semicov':
        S = risk_models.semicovariance(df)
    elif risk_model_choice == 'exp_cov':
        S = risk_models.risk_matrix(df, method="exp_cov")
    elif risk_model_choice == 'oracle':
        S = risk_models.CovarianceShrinkage(df).oracle_approximating()

    # 優化夏普比率
    ef = EfficientFrontier(mu, S, weight_bounds=(0, 1), solver=None)
    w = ef.max_sharpe(risk_free_rate=0.02)

    # 清理權重
    cleaned_weights = ef.clean_weights()

    # 按權重大小排序
    sorted_weights = dict(sorted(cleaned_weights.items(), key=lambda item: item[1], reverse=True))

    # 計算離散配置
    latest_prices = get_latest_prices(df)
    da = DiscreteAllocation(w, latest_prices, total_portfolio_value=total_portfolio_value)
    allocation, leftover = da.lp_portfolio()

    return sorted_weights, allocation, latest_prices

@app.route('/', methods=['GET', 'POST'])
def index():
    sorted_weights = None
    allocation = None
    latest_prices = None
    risk_model_choice = None
    portfolio_value = 10000  # 預設值
    tickers_input = "4527.TWO,3088.TWO,3617.TW,2248.TW,5520.TWO,2748.TW,7516.TWO,6585.TW,6625.TW,4763.TW,4161.TWO,8432.TWO,8487.TW,4979.TWO,6613.TWO,5292.TW,8487.TW,00981A.TW"  # 預設的 tickers 輸入框內容
    error_message = None

    if request.method == 'POST':
        # 從表單中獲取用戶選擇的風險模型
        risk_model_choice = request.form.get('risk_model')

        # 從表單中獲取用戶輸入的 total_portfolio_value
        try:
            portfolio_value = float(request.form.get('portfolio_value', 10000))  # 如果沒有提供，使用預設值
        except ValueError:
            portfolio_value = 10000  # 如果輸入無效，使用預設值

        # 從表單中獲取用戶輸入的 tickers，並將其轉換為列表
        tickers_input = request.form.get('tickers', '').strip()
        if tickers_input:
            tickers = [ticker.strip() for ticker in tickers_input.split(',')]  # 以逗號分隔並清除空格
        else:
            tickers = []

        # 檢查 tickers 是否有效
        if not tickers:
            error_message = "Please enter at least one ticker."
        else:
            # 計算投資組合
            sorted_weights, allocation, latest_prices = calculate_portfolio(tickers, risk_model_choice, portfolio_value)

    # HTML 模板內嵌在 render_template_string 中
    html_template = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Portfolio Optimization</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 20px; }
            table { width: 100%; border-collapse: collapse; }
            table, th, td { border: 1px solid black; }
            th, td { padding: 8px; text-align: left; }
            select, button, input, textarea { margin: 10px; padding: 10px; }
        </style>
    </head>
    <body>
        <h1>Portfolio Optimization</h1>
        <form method="POST">
            <label for="risk_model">Choose a Risk Model:</label>
            <select name="risk_model" id="risk_model">
                <option value="sample_cov" {% if risk_model_choice == 'sample_cov' %}selected{% endif %}>Sample Covariance</option>
                <option value="semicov" {% if risk_model_choice == 'semicov' %}selected{% endif %}>Semicovariance</option>
                <option value="exp_cov" {% if risk_model_choice == 'exp_cov' %}selected{% endif %}>Exponential Covariance</option>
                <option value="oracle" {% if risk_model_choice == 'oracle' %}selected{% endif %}>Oracle Approximation</option>
            </select>
            <br><br>

            <label for="tickers">Enter Tickers (comma separated):</label>
            <textarea name="tickers" id="tickers" rows="4" cols="50" required>{{ tickers_input }}</textarea>
            <br><br>
            
            <label for="portfolio_value">Total Portfolio Value (TWD):</label>
            <input type="number" name="portfolio_value" id="portfolio_value" value="{{ portfolio_value }}" min="0" required>
            <br><br>
            
            <button type="submit">Optimize</button>
        </form>

        {% if error_message %}
            <p style="color: red;">{{ error_message }}</p>
        {% endif %}

        {% if sorted_weights %}
            <h2>Optimized Portfolio Weights:</h2>
            <table>
                <thead>
                    <tr>
                        <th>Ticker</th>
                        <th>Weight (%)</th>
                        <th>Latest Price</th>
                    </tr>
                </thead>
                <tbody>
                    {% for ticker, weight in sorted_weights.items() %}
                        {% if weight != 0 %}
                            <tr>
                                <td>{{ ticker }}</td>
                                <td>{{ weight * 100 | round(2) }}</td>
                                <td>{{ latest_prices[ticker] | round(2) }}</td>
                            </tr>
                        {% endif %}
                    {% endfor %}
                </tbody>
            </table>

            <h2>Discrete Allocation:</h2>
            <table>
                <thead>
                    <tr>
                        <th>Ticker</th>
                        <th>Shares</th>
                        <th>Latest Price</th>
                    </tr>
                </thead>
                <tbody>
                    {% for ticker, shares in allocation.items() %}
                    <tr>
                        <td>{{ ticker }}</td>
                        <td>{{ shares }}</td>
                        <td>{{ latest_prices[ticker] | round(2) }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        {% endif %}
    </body>
    </html>
    """

    return render_template_string(html_template, sorted_weights=sorted_weights, allocation=allocation, latest_prices=latest_prices, risk_model_choice=risk_model_choice, portfolio_value=portfolio_value, tickers_input=tickers_input, error_message=error_message)

if __name__ == '__main__':
    app.run(debug=True)
