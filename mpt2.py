from pypfopt.efficient_frontier import EfficientFrontier
from pypfopt import risk_models, expected_returns, objective_functions
from datetime import datetime, timedelta
import pandas as pd
import yfinance as yf
import quantstats as qs

# Read in price data
tickers = ["4527.TWO", "3088.TWO", "3617.TW", "3293.TWO", "2248.TW", "5520.TWO", "2748.TW", "7516.TWO", "6585.TW", "6625.TW", "4763.TW", "4161.TWO", "8432.TWO", "3406.TW", "4979.TWO", "6613.TWO", "5292.TW", "8487.TW", 
           "00981A.TW", "00982A.TW", "2337.TW"]

start = datetime.today() - timedelta(days=365)
df = yf.download(tickers, start=start, auto_adjust=True)["Close"].ffill().dropna()

# Historical returns
historical_returns = expected_returns.returns_from_prices(df)

# Calculate expected returns (mean historical return as example)
mu = expected_returns.mean_historical_return(df)

# Covariance Estimations
print("\nCovariance Estimation Methods:")

# 1. Sample covariance matrix
S_sample_cov = risk_models.sample_cov(df, returns_data=False, frequency=252, log_returns=False)

# 2. Semi-Covariance (Focus on downside risk)
S_semi_cov = risk_models.semicovariance(df, returns_data=False, benchmark=7.9e-05, frequency=252, log_returns=False)

# 3. Semi-Covariance (using a 180-day rolling window)
S_semi_cov_180 = risk_models.semicovariance(df, returns_data=False, span=180, frequency=252, log_returns=False)

# 4. Exponentially Weighted Covariance Matrix (Exp-Cov)
S_exp_cov = risk_models.risk_matrix(df, method="exp_cov")

# 5. Shrinkage method with constant variance assumption
S_shrink_constant = risk_models.CovarianceShrinkage(df).ledoit_wolf(shrinkage_target='constant_variance')

# 6. Shrinkage method with single-factor assumption
S_shrink_single_factor = risk_models.CovarianceShrinkage(df).ledoit_wolf(shrinkage_target='single_factor')

# 7. Oracle Approximating Covariance Matrix
S_oracle = risk_models.CovarianceShrinkage(df).oracle_approximating()

# 8. Shrinkage with delta = 0.2
S_shrink_delta = risk_models.CovarianceShrinkage(df).shrunk_covariance(delta=0.2)

# Now, let's optimize the portfolio using the different covariance methods and print the portfolio returns.

def optimize_and_performance(mu, S, risk_free_rate=0.02):
    ef = EfficientFrontier(mu, S, weight_bounds=(0, 1), solver=None, verbose=False)
    weights = ef.max_sharpe(risk_free_rate=risk_free_rate)  # Optimize for max Sharpe ratio
    cleaned_weights = ef.clean_weights()  # Clean weights (remove near-zero weights)
    performance = ef.portfolio_performance(verbose=True, risk_free_rate=risk_free_rate)
    return cleaned_weights, performance

# Example optimizations and results for each covariance matrix:

# 1. Sample Covariance
weights_sample, performance_sample = optimize_and_performance(mu, S_sample_cov)
print("\nPortfolio Weights using Sample Covariance:")
print(weights_sample)
print("Portfolio Performance using Sample Covariance:")
print(performance_sample)

# 2. Semi-Covariance (downside risk)
weights_semi, performance_semi = optimize_and_performance(mu, S_semi_cov)
print("\nPortfolio Weights using Semi-Covariance (downside risk):")
print(weights_semi)
print("Portfolio Performance using Semi-Covariance (downside risk):")
print(performance_semi)

# 3. Semi-Covariance (180-day rolling window)
weights_semi_180, performance_semi_180 = optimize_and_performance(mu, S_semi_cov_180)
print("\nPortfolio Weights using Semi-Covariance (180-day rolling window):")
print(weights_semi_180)
print("Portfolio Performance using Semi-Covariance (180-day rolling window):")
print(performance_semi_180)

# 4. Exponentially Weighted Covariance
weights_exp, performance_exp = optimize_and_performance(mu, S_exp_cov)
print("\nPortfolio Weights using Exponentially Weighted Covariance:")
print(weights_exp)
print("Portfolio Performance using Exponentially Weighted Covariance:")
print(performance_exp)

# 5. Shrinkage with constant variance
weights_shrink_constant, performance_shrink_constant = optimize_and_performance(mu, S_shrink_constant)
print("\nPortfolio Weights using Shrinkage (constant variance):")
print(weights_shrink_constant)
print("Portfolio Performance using Shrinkage (constant variance):")
print(performance_shrink_constant)

# 6. Shrinkage with single-factor assumption
weights_shrink_single_factor, performance_shrink_single_factor = optimize_and_performance(mu, S_shrink_single_factor)
print("\nPortfolio Weights using Shrinkage (single factor):")
print(weights_shrink_single_factor)
print("Portfolio Performance using Shrinkage (single factor):")
print(performance_shrink_single_factor)

# 7. Oracle Approximating Covariance
weights_oracle, performance_oracle = optimize_and_performance(mu, S_oracle)
print("\nPortfolio Weights using Oracle Approximating Covariance:")
print(weights_oracle)
print("Portfolio Performance using Oracle Approximating Covariance:")
print(performance_oracle)

# 8. Shrinkage with delta = 0.2
weights_shrink_delta, performance_shrink_delta = optimize_and_performance(mu, S_shrink_delta)
print("\nPortfolio Weights using Shrinkage with delta=0.2:")
print(weights_shrink_delta)
print("Portfolio Performance using Shrinkage with delta=0.2:")
print(performance_shrink_delta)

# Discrete Allocation for a given portfolio value (using one covariance method for example)
from pypfopt.discrete_allocation import DiscreteAllocation, get_latest_prices

latest_prices = get_latest_prices(df)
da = DiscreteAllocation(weights_oracle, latest_prices, total_portfolio_value=196254)  # Using Oracle covariance example
allocation, leftover = da.lp_portfolio()
print("\nDiscrete Allocation of Portfolio (using Oracle Covariance):")
print(allocation)
print(f"Leftover funds: ${leftover:.2f}")
