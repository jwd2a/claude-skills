#!/usr/bin/env python3
"""Execute H → GOOGL trade and analyze impact"""

import sys
sys.path.insert(0, '/Users/justin/.claude/skills/finance')

from portfolio import Portfolio
from analytics import PortfolioAnalytics
from prices import get_stock_price

print("=" * 100)
print("PORTFOLIO ANALYSIS: H → GOOGL TRADE")
print("=" * 100)
print()

# BEFORE TRADE
print("BEFORE TRADE:")
print("-" * 100)

portfolio = Portfolio()
analytics = PortfolioAnalytics()

sortino_before = analytics.calculate_sortino_ratio()
div_before = analytics.calculate_diversification_score()

print(f"Sortino Ratio: {sortino_before}")
print(f"Diversification Score: {div_before}")
print()

# EXECUTE TRADE
print("EXECUTING TRADE...")
print("-" * 100)

googl_data = get_stock_price('GOOGL')
googl_price = googl_data['price']
googl_shares = 735 / googl_price

print(f"Sell: 5 shares H")
print(f"Buy: {googl_shares:.4f} shares GOOGL @ ${googl_price:.2f}")
print()

portfolio.remove_asset('H')
portfolio.add_asset('GOOGL', googl_shares, googl_price, 'stock')
portfolio.save_portfolio()

print("✓ Trade executed and saved")
print()

# AFTER TRADE
print("AFTER TRADE:")
print("-" * 100)

portfolio = Portfolio()
analytics = PortfolioAnalytics()

sortino_after = analytics.calculate_sortino_ratio()
div_after = analytics.calculate_diversification_score()

print(f"Sortino Ratio: {sortino_after}")
print(f"Diversification Score: {div_after}")
print()

# IMPACT
print("=" * 100)
print("IMPACT SUMMARY:")
print("=" * 100)
print(f"Sortino: {sortino_before} → {sortino_after}")
print(f"Diversification: {div_before} → {div_after}")
print()

print("✅ Trade complete!")
