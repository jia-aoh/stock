import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from pypfopt import expected_returns, risk_models, EfficientFrontier
from pypfopt.discrete_allocation import DiscreteAllocation, get_latest_prices

# === 1. 台股標的 ===
tickers = ["4527.TWO", "3088.TWO", "3617.TW", "3293.TWO", "2248.TW", "5520.TWO", "2748.TW", "7516.TWO", "6585.TW", "6625.TW", "4763.TW", "4161.TWO", "8432.TWO", "3406.TW", "4979.TWO", "6613.TWO", "5292.TW", "8487.TW", 
           "00981A.TW", "00982A.TW", "2337.TW"]

# === 2. 不同期間設定（單位：年） ===
periods = [1, 3]

# === 3. 建立 Excel 輸出檔 ===
with pd.ExcelWriter("mpt.xlsx", engine="xlsxwriter") as writer:
    for years in periods:
        print(f"📈 正在分析過去 {years} 年的資料...")

        # 計算起始日
        start = datetime.today() - timedelta(days=years * 365)
        prices = yf.download(tickers, start=start, auto_adjust=True)["Close"].ffill().dropna()

        # === 4. 計算期望報酬與共變異矩陣 ===
        mu = expected_returns.mean_historical_return(prices)
        S = risk_models.sample_cov(prices)

        # === 5. 三種投資組合 ===
        
        # 创建一个新的 EfficientFrontier 实例用于最大夏普比
        ef_sharpe = EfficientFrontier(mu, S)
        w_sharpe = ef_sharpe.max_sharpe(risk_free_rate=0.01)
        ret_sharpe, vol_sharpe, sharpe_sharpe = ef_sharpe.portfolio_performance(risk_free_rate=0.01)
        print("sharpe:", ef_sharpe)

        # 创建一个新的 EfficientFrontier 实例用于最小波动率
        ef_min = EfficientFrontier(mu, S)
        w_min = ef_min.min_volatility()
        ret_min, vol_min, sharpe_min = ef_min.portfolio_performance()
        print("min:", ef_min)

        # 创建一个新的 EfficientFrontier 实例用于最大二次效用
        ef_max_utility = EfficientFrontier(mu, S)
        ef_max_utility.max_quadratic_utility(risk_aversion=0.000001)
        max_ret, _, _ = ef_max_utility.portfolio_performance()
        print("max:", ef_max_utility)

        # 创建一个新的 EfficientFrontier 实例用于目标报酬
        ef_target = EfficientFrontier(mu, S)
        target = min(0.12, 0.9 * max_ret)  # 避免超過上限
        w_target = ef_target.efficient_return(target_return=target)
        ret_target, vol_target, sharpe_target = ef_target.portfolio_performance()
        print("target:", ef_target)

        # === 6. 權重與績效表 ===
        weights_df = pd.DataFrame({
            "最大夏普比": w_sharpe,
            "最小波動率": w_min,
            "目標報酬": w_target
        })
        weights_df.index.name = "股票代碼"

        performance_df = pd.DataFrame({
            "組合": ["最大夏普比", "最小波動率", "目標報酬"],
            "年化報酬率": [ret_sharpe, ret_min, ret_target],
            "波動度": [vol_sharpe, vol_min, vol_target],
            "夏普比": [sharpe_sharpe, sharpe_min, sharpe_target]
        })

        # === 7. 計算離散配置 ===
        # 使用最新的股價
        latest_prices = get_latest_prices(prices)

        # 計算每個組合的離散配置
        for strategy, weights in zip(["最大夏普比", "最小波動率", "目標報酬"], [w_sharpe, w_min, w_target]):
            # 進行離散化配置
            da = DiscreteAllocation(weights, latest_prices, total_portfolio_value=196254)
            allocation, leftover = da.greedy_portfolio()

            # print(f"Discrete allocation for {strategy} portfolio:")
            # print("Allocation:", allocation)
            # print(f"Funds remaining: ${leftover:.2f}\n")

            # 把結果加到 DataFrame
            allocation_df = pd.DataFrame(list(allocation.items()), columns=["Ticker", "Shares"])
            allocation_df["Strategy"] = strategy
            if strategy == "最大夏普比":
                all_allocations = allocation_df
            else:
                all_allocations = pd.concat([all_allocations, allocation_df], ignore_index=True)

        # === 8. 輸出到 Excel ===
        sheet_name = f"{years}年"
        weights_df.to_excel(writer, sheet_name=f"{sheet_name}_權重")
        performance_df.to_excel(writer, sheet_name=f"{sheet_name}_績效", index=False)
        all_allocations.to_excel(writer, sheet_name=f"{sheet_name}_離散配置", index=False)

        wb = writer.book
        ws_w = writer.sheets[f"{sheet_name}_權重"]
        ws_p = writer.sheets[f"{sheet_name}_績效"]
        ws_a = writer.sheets[f"{sheet_name}_離散配置"]

        # === 9. 權重圓餅圖 ===
        for i, col in enumerate(weights_df.columns):
            chart_pie = wb.add_chart({'type': 'pie'})
            chart_pie.add_series({
                'name': f'{col} 組合權重',
                'categories': [f"{sheet_name}_權重", 1, 0, len(weights_df), 0],
                'values': [f"{sheet_name}_權重", 1, i + 1, len(weights_df), i + 1],
                'data_labels': {'percentage': True},
            })
            chart_pie.set_title({'name': f'{col} 組合權重'})
            ws_w.insert_chart(f'G{2 + 18*i}', chart_pie)

        # === 10. 績效長條圖 ===
        chart_perf = wb.add_chart({'type': 'column'})
        for i, col in enumerate(["年化報酬率", "波動度", "夏普比"]):
            chart_perf.add_series({
                'name': col,
                'categories': [f"{sheet_name}_績效", 1, 0, 3, 0],
                'values': [f"{sheet_name}_績效", 1, i + 1, 3, i + 1],
            })
        chart_perf.set_title({'name': f'{years} 年組合績效'})
        ws_p.insert_chart('F2', chart_perf)

print("✅ 已輸出 mpt.xlsx")
