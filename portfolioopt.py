from pypfopt.efficient_frontier import EfficientFrontier
from pypfopt import risk_models, expected_returns, objective_functions, EfficientSemivariance, black_litterman
from datetime import datetime, timedelta
import pandas as pd
import yfinance as yf
import quantstats as qs

# Read in price data
tickers = ["4527.TWO", "3088.TWO", "3617.TW", "3293.TWO", "2248.TW", "5520.TWO", "2748.TW", "7516.TWO", "6585.TW", "6625.TW", "4763.TW", "4161.TWO", "8432.TWO", "3406.TW", "4979.TWO", "6613.TWO", "5292.TW", "8487.TW", 
           "00981A.TW", "00982A.TW", "2337.TW"]

start = datetime.today() - timedelta(days = 1 * 365)
df = yf.download(tickers, start=start, auto_adjust=True)["Close"].ffill().dropna()

# Calculate expected returns, 
mu = expected_returns.mean_historical_return(df) # 历史收益率
# mu = expected_returns.ema_historical_return(df) # 加权平均值
# mu = expected_returns.capm_return(df) # CAPM
# mu = expected_returns.returns_from_prices(df) # 给定价格

# Historical_returns
historical_returns = expected_returns.returns_from_prices(df)

# Covariance
# 對極端值和短期波動比較敏感，當數據樣本較小或較短時，容易產生估計誤差
# S = risk_models.sample_cov(df, returns_data=False, frequency=252, log_returns=False)
# 忽略正報酬，集中在負報酬的波動，捉到下行風險，對風險厭惡型投資者特別重要
# S = risk_models.semicovariance(df, returns_data=False, benchmark=7.9e-05, frequency=252, log_returns=False)
# 使用加權180天使風險估計更動態，反映最近市場波動的情況，捕捉短期風險變化
# S = risk_models.semicovariance(df, returns_data=False, span=180, frequency=252, log_returns=False)
# 風險估計對近期的市場變化更為敏感
# S = risk_models.risk_matrix(df, method="exp_cov")
# 假設所有資產的波動性相似，有助於在不完全數據下進行更穩定的風險估算
# S = risk_models.CovarianceShrinkage(df).ledoit_wolf(shrinkage_target='constant_variance')
# 假設所有資產的波動性來自某共同因子，更簡化，能夠減少數據噪音，適合於多元資產組合
# S = risk_models.CovarianceShrinkage(df).ledoit_wolf(shrinkage_target='single_factor')
# 從有限的數據中得出最準確的協方差矩陣估計，適合高精度需求的風險管理
S = risk_models.CovarianceShrinkage(df).oracle_approximating()
# delta決定模型收縮程度。較小的delta使得原始協方差矩陣被更多保留，大delta更平滑，減少噪音並提高穩定性。
# S = risk_models.CovarianceShrinkage(df).shrunk_covariance(delta=0.2)

# Optimize for maximal Sharpe ratio
##
ef = EfficientFrontier(mu, S, weight_bounds=(0, 1), solver=None, verbose=False, solver_options=None) # 初始化
# ef.add_objective(objective_functions.L2_reg)  # L2 正则化，来增加非零权重的数量。
# w = ef.min_volatility()  # 最小化波动率
# ef.add_objective(objective_functions.L2_reg, gamma=0.1) # 零权重比前少得多
##
w = ef.max_sharpe(risk_free_rate=0.02) # 对最大夏普比率进行优化（又称切线组合）
# w = ef.max_quadratic_utility(risk_aversion=1, market_neutral=False) # 二次方效用最大化 
# w = ef.efficient_risk(target_volatility, market_neutral=False) # 由此产生的投资组合的波动率将小于目标值
# w = ef.efficient_return(target_return, market_neutral=False) # 给定的目标收益下，使波动率最小

# optional 寻求在 20% 的目标年收益率下，使半方差最小的投资组合
# ef = EfficientSemivariance(mu, historical_returns, frequency=252, benchmark=0, weight_bounds=(0, 1), solver=None, verbose=False, solver_options=None)
# ef.efficient_return(0.20)

# 清除0
cleaned_weights = ef.clean_weights()

# ef.save_weights_to_file("weights.txt")  # saves to file

# Sort the cleaned weights by value (weight) in descending order
sorted_weights = dict(sorted(cleaned_weights.items(), key=lambda item: item[1], reverse=True))

# Print sorted weights as percentages (from largest to smallest)
print("\nOptimized Portfolio Weights (in %):")
for ticker, weight in sorted_weights.items():
    print(f"{ticker}: {weight * 100:.2f}%")

ef.portfolio_performance(verbose=True, risk_free_rate=0.02)

# 下單
from pypfopt.discrete_allocation import DiscreteAllocation, get_latest_prices

latest_prices = get_latest_prices(df)
da = DiscreteAllocation(w, latest_prices, total_portfolio_value=196254)
allocation, leftover = da.lp_portfolio()
print(allocation)