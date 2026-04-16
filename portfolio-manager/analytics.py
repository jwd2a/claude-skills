#!/usr/bin/env python3
"""
Portfolio Analytics Module
Calculate advanced financial metrics including returns, Sortino ratio,
correlation matrix, and growth metrics
"""

import json
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from portfolio import Portfolio
from prices import get_historical_prices


class PortfolioAnalytics:
    def __init__(self):
        self.portfolio = Portfolio()

    def calculate_returns(self) -> Dict:
        """
        Calculate profit/loss and percentage returns for all assets

        Returns:
            Dictionary with return metrics for each asset and portfolio total
        """
        assets = self.portfolio.list_assets()

        if not assets:
            return {'error': 'No assets in portfolio'}

        results = {
            'assets': [],
            'portfolio_summary': {
                'total_cost': 0,
                'total_value': 0,
                'total_gain_loss': 0,
                'total_return_pct': 0
            }
        }

        total_cost = 0
        total_value = 0

        for asset in assets:
            cost_basis = asset['quantity'] * asset['purchase_price']
            current_value = asset['quantity'] * asset['current_price']
            gain_loss = current_value - cost_basis
            return_pct = ((current_value / cost_basis) - 1) * 100 if cost_basis > 0 else 0

            asset_result = {
                'symbol': asset['symbol'],
                'asset_type': asset['asset_type'],
                'quantity': asset['quantity'],
                'purchase_price': asset['purchase_price'],
                'current_price': asset['current_price'],
                'cost_basis': cost_basis,
                'current_value': current_value,
                'gain_loss': gain_loss,
                'return_pct': return_pct
            }

            results['assets'].append(asset_result)
            total_cost += cost_basis
            total_value += current_value

        total_gain_loss = total_value - total_cost
        total_return_pct = ((total_value / total_cost) - 1) * 100 if total_cost > 0 else 0

        results['portfolio_summary'] = {
            'total_cost': total_cost,
            'total_value': total_value,
            'total_gain_loss': total_gain_loss,
            'total_return_pct': total_return_pct
        }

        return results

    def calculate_sortino_ratio(self, risk_free_rate: float = 0.02,
                                 days: int = 252) -> Dict:
        """
        Calculate Sortino ratio (downside risk-adjusted return)

        The Sortino ratio measures excess return per unit of downside risk.
        Higher values indicate better risk-adjusted returns.

        Args:
            risk_free_rate: Annual risk-free rate (default 2%)
            days: Number of days for historical data (default 252 trading days)

        Returns:
            Dictionary with Sortino ratios for each asset and portfolio
        """
        assets = self.portfolio.list_assets()

        if not assets:
            return {'error': 'No assets in portfolio'}

        results = {
            'assets': [],
            'risk_free_rate': risk_free_rate,
            'period_days': days
        }

        for asset in assets:
            symbol = asset['symbol']
            asset_type = asset['asset_type']

            # Get historical prices
            hist_data = get_historical_prices(symbol, days, asset_type)

            if 'error' in hist_data or not hist_data.get('prices'):
                results['assets'].append({
                    'symbol': symbol,
                    'error': 'Could not fetch historical data'
                })
                continue

            # Calculate daily returns
            prices = hist_data['prices']
            daily_returns = []

            for i in range(1, len(prices)):
                if asset_type == 'crypto':
                    prev_price = prices[i-1]['price']
                    curr_price = prices[i]['price']
                else:
                    prev_price = prices[i-1]['close']
                    curr_price = prices[i]['close']

                if prev_price and curr_price:
                    daily_return = (curr_price - prev_price) / prev_price
                    daily_returns.append(daily_return)

            if len(daily_returns) < 10:
                results['assets'].append({
                    'symbol': symbol,
                    'error': 'Insufficient historical data'
                })
                continue

            # Calculate Sortino ratio
            returns_array = np.array(daily_returns)
            mean_return = np.mean(returns_array)

            # Downside deviation (only negative returns)
            downside_returns = returns_array[returns_array < 0]
            downside_std = np.std(downside_returns) if len(downside_returns) > 0 else 0.0001

            # Annualize
            daily_rf_rate = risk_free_rate / 252
            annualized_return = mean_return * 252
            annualized_downside_std = downside_std * np.sqrt(252)

            sortino_ratio = (annualized_return - risk_free_rate) / annualized_downside_std if annualized_downside_std > 0 else 0

            results['assets'].append({
                'symbol': symbol,
                'sortino_ratio': sortino_ratio,
                'annualized_return': annualized_return,
                'downside_deviation': annualized_downside_std,
                'data_points': len(daily_returns)
            })

        return results

    def calculate_correlation_matrix(self, days: int = 90) -> Dict:
        """
        Generate correlation matrix between portfolio assets

        Shows how asset prices move in relation to each other.
        Values range from -1 (perfect negative correlation) to 1 (perfect positive correlation).

        Args:
            days: Number of days for historical data

        Returns:
            Dictionary with correlation matrix
        """
        assets = self.portfolio.list_assets()

        if len(assets) < 2:
            return {'error': 'Need at least 2 assets for correlation analysis'}

        # Fetch historical data for all assets
        price_data = {}
        common_dates = None

        for asset in assets:
            symbol = asset['symbol']
            asset_type = asset['asset_type']

            hist_data = get_historical_prices(symbol, days, asset_type)

            if 'error' not in hist_data and hist_data.get('prices'):
                prices = hist_data['prices']
                dates_prices = {}

                for price_point in prices:
                    date = price_point['date']
                    price = price_point.get('close', price_point.get('price'))
                    if price:
                        dates_prices[date] = price

                price_data[symbol] = dates_prices

                # Track common dates across all assets
                if common_dates is None:
                    common_dates = set(dates_prices.keys())
                else:
                    common_dates = common_dates.intersection(set(dates_prices.keys()))

        if not common_dates or len(common_dates) < 10:
            return {'error': 'Insufficient overlapping historical data'}

        # Sort dates
        common_dates = sorted(list(common_dates))

        # Build return matrix
        symbols = list(price_data.keys())
        returns_matrix = []

        for symbol in symbols:
            returns = []
            for i in range(1, len(common_dates)):
                prev_date = common_dates[i-1]
                curr_date = common_dates[i]
                prev_price = price_data[symbol][prev_date]
                curr_price = price_data[symbol][curr_date]
                daily_return = (curr_price - prev_price) / prev_price
                returns.append(daily_return)
            returns_matrix.append(returns)

        # Calculate correlation matrix
        returns_array = np.array(returns_matrix)
        correlation_matrix = np.corrcoef(returns_array)

        # Format results
        matrix_dict = {}
        for i, symbol1 in enumerate(symbols):
            matrix_dict[symbol1] = {}
            for j, symbol2 in enumerate(symbols):
                matrix_dict[symbol1][symbol2] = float(correlation_matrix[i][j])

        return {
            'correlation_matrix': matrix_dict,
            'symbols': symbols,
            'data_points': len(common_dates) - 1,
            'period_days': days
        }

    def calculate_growth_metrics(self, days: int = 365) -> Dict:
        """
        Calculate CAGR, volatility, and other growth metrics

        Metrics include:
        - CAGR: Compound Annual Growth Rate
        - Volatility: Standard deviation of returns (annualized)
        - Sharpe Ratio: Risk-adjusted return
        - Max Drawdown: Largest peak-to-trough decline

        Args:
            days: Number of days for analysis (default 365)

        Returns:
            Dictionary with growth metrics for each asset
        """
        assets = self.portfolio.list_assets()

        if not assets:
            return {'error': 'No assets in portfolio'}

        results = {
            'assets': [],
            'period_days': days
        }

        for asset in assets:
            symbol = asset['symbol']
            asset_type = asset['asset_type']

            # Get historical prices
            hist_data = get_historical_prices(symbol, days, asset_type)

            if 'error' in hist_data or not hist_data.get('prices'):
                results['assets'].append({
                    'symbol': symbol,
                    'error': 'Could not fetch historical data'
                })
                continue

            prices = hist_data['prices']

            if len(prices) < 2:
                results['assets'].append({
                    'symbol': symbol,
                    'error': 'Insufficient data'
                })
                continue

            # Extract price values
            price_values = []
            for price_point in prices:
                price = price_point.get('close', price_point.get('price'))
                if price:
                    price_values.append(price)

            # Calculate CAGR
            start_price = price_values[0]
            end_price = price_values[-1]
            years = len(price_values) / 252  # Assuming 252 trading days per year
            cagr = ((end_price / start_price) ** (1 / years) - 1) if years > 0 and start_price > 0 else 0

            # Calculate daily returns and volatility
            daily_returns = []
            for i in range(1, len(price_values)):
                if price_values[i-1] > 0:
                    daily_return = (price_values[i] - price_values[i-1]) / price_values[i-1]
                    daily_returns.append(daily_return)

            returns_array = np.array(daily_returns)
            volatility = np.std(returns_array) * np.sqrt(252)  # Annualized
            mean_return = np.mean(returns_array) * 252

            # Calculate Sharpe Ratio (assuming 2% risk-free rate)
            risk_free_rate = 0.02
            sharpe_ratio = (mean_return - risk_free_rate) / volatility if volatility > 0 else 0

            # Calculate Max Drawdown
            peak = price_values[0]
            max_drawdown = 0

            for price in price_values:
                if price > peak:
                    peak = price
                drawdown = (price - peak) / peak
                if drawdown < max_drawdown:
                    max_drawdown = drawdown

            results['assets'].append({
                'symbol': symbol,
                'cagr': cagr,
                'volatility': volatility,
                'sharpe_ratio': sharpe_ratio,
                'max_drawdown': max_drawdown,
                'mean_annual_return': mean_return,
                'data_points': len(daily_returns)
            })

        return results

    def calculate_diversification_score(self, days: int = 90) -> Dict:
        """
        Calculate diversification score - measures how well diversification reduces volatility

        Formula:
        Diversification Score = (Sum of Individual Volatilities - Portfolio Volatility) / Sum of Individual Volatilities

        A higher score means better diversification benefit:
        - 0.0 = No diversification benefit (perfectly correlated)
        - 0.5 = Good diversification (50% volatility reduction)
        - 0.8+ = Excellent diversification (80%+ volatility reduction)

        Args:
            days: Number of days for analysis (default: 90)

        Returns:
            Dictionary with diversification score and component volatilities
        """
        assets = self.portfolio.list_assets()

        if len(assets) < 2:
            return {'error': 'Need at least 2 assets for diversification analysis'}

        total_value = self.portfolio.get_total_value()

        # Get historical data for all assets and calculate weighted volatilities
        asset_volatilities = []
        portfolio_returns_data = {}
        common_dates = None

        for asset in assets:
            symbol = asset['symbol']
            asset_type = asset['asset_type']
            weight = (asset['quantity'] * asset['current_price']) / total_value

            # Get historical prices
            hist_data = get_historical_prices(symbol, days, asset_type)

            if 'error' in hist_data or not hist_data.get('prices'):
                # Use default volatility estimates if historical data unavailable
                default_vol = self._get_default_volatility(symbol)
                asset_volatilities.append({
                    'symbol': symbol,
                    'volatility': default_vol,
                    'weight': weight,
                    'weighted_volatility': default_vol * weight,
                    'note': 'Using default estimate'
                })
                continue

            prices = hist_data['prices']
            if len(prices) < 10:
                continue

            # Extract price values and dates
            price_values = []
            dates = []
            for price_point in prices:
                price = price_point.get('close', price_point.get('price'))
                date = price_point.get('date')
                if price and date:
                    price_values.append(price)
                    dates.append(date)

            # Calculate daily returns for this asset
            daily_returns = []
            returns_by_date = {}
            for i in range(1, len(price_values)):
                if price_values[i-1] > 0:
                    daily_return = (price_values[i] - price_values[i-1]) / price_values[i-1]
                    daily_returns.append(daily_return)
                    returns_by_date[dates[i]] = daily_return

            if len(daily_returns) < 10:
                continue

            # Calculate annualized volatility
            returns_array = np.array(daily_returns)
            daily_vol = np.std(returns_array)
            annualized_vol = daily_vol * np.sqrt(252)

            asset_volatilities.append({
                'symbol': symbol,
                'volatility': annualized_vol,
                'weight': weight,
                'weighted_volatility': annualized_vol * weight,
                'data_points': len(daily_returns)
            })

            # Store returns for portfolio calculation
            portfolio_returns_data[symbol] = returns_by_date

            # Track common dates
            if common_dates is None:
                common_dates = set(returns_by_date.keys())
            else:
                common_dates = common_dates.intersection(set(returns_by_date.keys()))

        if not asset_volatilities:
            return {'error': 'Insufficient historical data for diversification calculation'}

        # Calculate sum of weighted individual volatilities
        sum_weighted_volatilities = sum(av['weighted_volatility'] for av in asset_volatilities)

        # Calculate portfolio volatility (actual combined volatility)
        if common_dates and len(common_dates) >= 10:
            common_dates_sorted = sorted(list(common_dates))

            # Calculate portfolio daily returns (weighted sum of asset returns)
            portfolio_daily_returns = []
            for date in common_dates_sorted:
                portfolio_return = 0
                for asset_data in asset_volatilities:
                    symbol = asset_data['symbol']
                    weight = asset_data['weight']
                    if symbol in portfolio_returns_data and date in portfolio_returns_data[symbol]:
                        portfolio_return += weight * portfolio_returns_data[symbol][date]
                portfolio_daily_returns.append(portfolio_return)

            # Calculate portfolio volatility
            portfolio_returns_array = np.array(portfolio_daily_returns)
            portfolio_daily_vol = np.std(portfolio_returns_array)
            portfolio_volatility = portfolio_daily_vol * np.sqrt(252)
        else:
            # Fallback: estimate portfolio volatility using weighted average
            # (This underestimates diversification benefit)
            portfolio_volatility = sum_weighted_volatilities * 0.85  # Assume 15% reduction

        # Calculate diversification score
        if sum_weighted_volatilities > 0:
            diversification_score = (sum_weighted_volatilities - portfolio_volatility) / sum_weighted_volatilities
        else:
            diversification_score = 0

        # Calculate volatility reduction
        volatility_reduction_pct = diversification_score * 100

        # Rating
        if diversification_score >= 0.40:
            rating = "Excellent"
        elif diversification_score >= 0.25:
            rating = "Good"
        elif diversification_score >= 0.15:
            rating = "Fair"
        else:
            rating = "Poor"

        return {
            'diversification_score': diversification_score,
            'volatility_reduction_pct': volatility_reduction_pct,
            'rating': rating,
            'sum_weighted_volatilities': sum_weighted_volatilities,
            'portfolio_volatility': portfolio_volatility,
            'asset_volatilities': asset_volatilities,
            'data_points': len(common_dates) if common_dates else 0,
            'period_days': days
        }

    def _get_default_volatility(self, symbol: str) -> float:
        """Get default volatility estimate for a symbol"""
        default_vols = {
            'NVDA': 0.45, 'RBLX': 0.60, 'BELFA': 0.50,
            'AAPL': 0.25, 'MSFT': 0.23, 'SPY': 0.18,
            'AZO': 0.28, 'H': 0.35, 'WMT': 0.20
        }
        return default_vols.get(symbol, 0.30)

    def calculate_portfolio_beta(self, benchmark: str = "SPY", days: int = 252) -> Dict:
        """
        Calculate portfolio beta relative to a benchmark

        Beta measures portfolio volatility relative to the market.
        Beta = 1: Moves with market
        Beta > 1: More volatile than market
        Beta < 1: Less volatile than market

        Args:
            benchmark: Benchmark symbol (default SPY for S&P 500)
            days: Number of days for analysis

        Returns:
            Dictionary with beta calculations
        """
        assets = self.portfolio.list_assets()

        if not assets:
            return {'error': 'No assets in portfolio'}

        # Get benchmark historical data
        benchmark_data = get_historical_prices(benchmark, days, "stock")

        if 'error' in benchmark_data or not benchmark_data.get('prices'):
            return {'error': f'Could not fetch benchmark data for {benchmark}'}

        benchmark_prices = benchmark_data['prices']
        benchmark_dates_prices = {p['date']: p.get('close', p.get('price'))
                                 for p in benchmark_prices if p.get('close') or p.get('price')}

        results = {
            'benchmark': benchmark,
            'assets': [],
            'period_days': days
        }

        for asset in assets:
            symbol = asset['symbol']
            asset_type = asset['asset_type']

            hist_data = get_historical_prices(symbol, days, asset_type)

            if 'error' in hist_data or not hist_data.get('prices'):
                results['assets'].append({
                    'symbol': symbol,
                    'error': 'Could not fetch historical data'
                })
                continue

            # Find common dates
            asset_dates_prices = {p['date']: p.get('close', p.get('price'))
                                 for p in hist_data['prices'] if p.get('close') or p.get('price')}

            common_dates = sorted(list(set(asset_dates_prices.keys()).intersection(
                                      set(benchmark_dates_prices.keys()))))

            if len(common_dates) < 10:
                results['assets'].append({
                    'symbol': symbol,
                    'error': 'Insufficient overlapping data with benchmark'
                })
                continue

            # Calculate returns
            asset_returns = []
            benchmark_returns = []

            for i in range(1, len(common_dates)):
                prev_date = common_dates[i-1]
                curr_date = common_dates[i]

                asset_return = (asset_dates_prices[curr_date] - asset_dates_prices[prev_date]) / asset_dates_prices[prev_date]
                bench_return = (benchmark_dates_prices[curr_date] - benchmark_dates_prices[prev_date]) / benchmark_dates_prices[prev_date]

                asset_returns.append(asset_return)
                benchmark_returns.append(bench_return)

            # Calculate beta using covariance
            asset_returns_array = np.array(asset_returns)
            benchmark_returns_array = np.array(benchmark_returns)

            covariance = np.cov(asset_returns_array, benchmark_returns_array)[0][1]
            benchmark_variance = np.var(benchmark_returns_array)

            beta = covariance / benchmark_variance if benchmark_variance > 0 else 0

            results['assets'].append({
                'symbol': symbol,
                'beta': beta,
                'correlation': np.corrcoef(asset_returns_array, benchmark_returns_array)[0][1],
                'data_points': len(asset_returns)
            })

        return results


def main():
    """Command line interface for testing"""
    import sys

    analytics = PortfolioAnalytics()

    if len(sys.argv) < 2:
        print("Usage: python analytics.py [returns|sortino|correlation|growth|beta|diversification]")
        sys.exit(1)

    command = sys.argv[1].lower()

    if command == "returns":
        result = analytics.calculate_returns()
        print(json.dumps(result, indent=2))

    elif command == "sortino":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 252
        result = analytics.calculate_sortino_ratio(days=days)
        print(json.dumps(result, indent=2))

    elif command == "correlation":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 90
        result = analytics.calculate_correlation_matrix(days=days)
        print(json.dumps(result, indent=2))

    elif command == "growth":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 365
        result = analytics.calculate_growth_metrics(days=days)
        print(json.dumps(result, indent=2))

    elif command == "beta":
        benchmark = sys.argv[2] if len(sys.argv) > 2 else "SPY"
        days = int(sys.argv[3]) if len(sys.argv) > 3 else 252
        result = analytics.calculate_portfolio_beta(benchmark, days)
        print(json.dumps(result, indent=2))

    elif command == "diversification":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 90
        result = analytics.calculate_diversification_score(days=days)
        print(json.dumps(result, indent=2))

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
