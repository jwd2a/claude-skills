#!/usr/bin/env python3
"""
Portfolio Candidate Selection System

Multi-stage screening to find high-growth, risk-adjusted candidates
that would specifically improve YOUR portfolio.
"""

import json
import os
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from portfolio import Portfolio
from analytics import PortfolioAnalytics
from prices import get_stock_price, get_historical_prices
from optimizer import GrowthOptimizer


# Quick test universe - top 20 liquid stocks
QUICK_UNIVERSE = [
    'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', 'TSLA', 'BRK.B', 'V', 'JPM',
    'UNH', 'JNJ', 'WMT', 'MA', 'PG', 'HD', 'CVX', 'MRK', 'COST', 'ABBV'
]

# S&P 500 sample universe (you can expand this)
SP500_UNIVERSE = [
    # Tech
    'AAPL', 'MSFT', 'GOOGL', 'GOOG', 'AMZN', 'NVDA', 'META', 'TSLA', 'AVGO', 'ORCL',
    'ADBE', 'CRM', 'CSCO', 'INTC', 'AMD', 'QCOM', 'TXN', 'INTU', 'IBM', 'NOW',
    # Healthcare
    'UNH', 'JNJ', 'LLY', 'ABBV', 'MRK', 'TMO', 'ABT', 'PFE', 'DHR', 'AMGN',
    'BMY', 'GILD', 'CVS', 'MDT', 'ISRG', 'VRTX', 'CI', 'REGN', 'HUM', 'ZTS',
    # Financials
    'JPM', 'BAC', 'WFC', 'GS', 'MS', 'BLK', 'SCHW', 'C', 'AXP', 'USB',
    'PNC', 'TFC', 'COF', 'BK', 'STT', 'DFS', 'FIS', 'AIG', 'MET', 'PRU',
    # Consumer
    'AMZN', 'TSLA', 'HD', 'MCD', 'NKE', 'SBUX', 'TGT', 'LOW', 'TJX', 'CMG',
    'MAR', 'BKNG', 'ABNB', 'F', 'GM', 'DG', 'ROST', 'YUM', 'DHI', 'LEN',
    # Industrials
    'HON', 'UPS', 'BA', 'CAT', 'RTX', 'GE', 'LMT', 'DE', 'MMM', 'UNP',
    'FDX', 'NSC', 'CSX', 'WM', 'EMR', 'ETN', 'NOC', 'ITW', 'PH', 'GD',
    # Energy
    'XOM', 'CVX', 'COP', 'EOG', 'SLB', 'MPC', 'PSX', 'VLO', 'OXY', 'HAL',
    # Other
    'BRK.B', 'V', 'MA', 'PG', 'KO', 'PEP', 'COST', 'WMT', 'DIS', 'NFLX'
]


class CandidateSelector:
    def __init__(self):
        self.portfolio = Portfolio()
        self.analytics = PortfolioAnalytics()
        self.optimizer = GrowthOptimizer()

        self.min_sortino = 1.5
        self.min_30day_return = 0.05  # 5%
        self.max_volatility = 0.70  # 70% annual

    def screen_universe(self, universe: List[str] = None, days: int = 30) -> List[Dict]:
        """
        Stage 1: Screen universe for growth + Sortino

        Args:
            universe: List of symbols to screen (default: SP500_UNIVERSE)
            days: Lookback period for returns (default: 30)

        Returns:
            List of candidates with metrics
        """
        if universe is None:
            universe = SP500_UNIVERSE

        print(f"Screening {len(universe)} candidates...")
        print()

        candidates = []

        for i, symbol in enumerate(universe):
            if (i + 1) % 20 == 0:
                print(f"  Processed {i + 1}/{len(universe)}...")

            # Rate limiting - wait between requests
            if i > 0 and i % 5 == 0:
                import time
                time.sleep(2)  # Pause every 5 requests

            try:
                # Get current price
                price_data = get_stock_price(symbol)
                if 'error' in price_data or price_data.get('price', 0) <= 0:
                    continue

                current_price = price_data['price']

                # Get historical data
                hist_data = get_historical_prices(symbol, days + 10, 'stock')
                if 'error' in hist_data or not hist_data.get('prices'):
                    continue

                prices = hist_data['prices']
                if len(prices) < days:
                    continue

                # Calculate 30-day return
                if len(prices) >= days + 1:
                    start_price = prices[-(days+1)].get('close', prices[-(days+1)].get('price'))
                    end_price = prices[-1].get('close', prices[-1].get('price'))

                    if start_price and end_price and start_price > 0:
                        period_return = (end_price - start_price) / start_price
                    else:
                        continue
                else:
                    continue

                # Skip if return too low
                if period_return < self.min_30day_return:
                    continue

                # Calculate volatility and Sortino
                close_prices = []
                for p in prices:
                    price = p.get('close', p.get('price'))
                    if price:
                        close_prices.append(price)

                if len(close_prices) < 20:
                    continue

                # Daily returns
                daily_returns = []
                for i in range(1, len(close_prices)):
                    if close_prices[i-1] > 0:
                        ret = (close_prices[i] - close_prices[i-1]) / close_prices[i-1]
                        daily_returns.append(ret)

                if len(daily_returns) < 10:
                    continue

                returns_array = np.array(daily_returns)

                # Volatility
                daily_vol = np.std(returns_array)
                annual_vol = daily_vol * np.sqrt(252)

                # Skip if too volatile
                if annual_vol > self.max_volatility:
                    continue

                # Sortino ratio
                mean_return = np.mean(returns_array)
                downside_returns = returns_array[returns_array < 0]

                if len(downside_returns) > 0:
                    downside_std = np.std(downside_returns)
                else:
                    downside_std = daily_vol * 0.5  # Estimate

                if downside_std > 0:
                    daily_rf = 0.02 / 252
                    annualized_return = mean_return * 252
                    annualized_downside = downside_std * np.sqrt(252)
                    sortino = (annualized_return - 0.02) / annualized_downside
                else:
                    sortino = 0

                # Skip if Sortino too low
                if sortino < self.min_sortino:
                    continue

                candidates.append({
                    'symbol': symbol,
                    'current_price': current_price,
                    'period_return': period_return,
                    'period_return_pct': period_return * 100,
                    'sortino': sortino,
                    'volatility': annual_vol,
                    'data_points': len(daily_returns)
                })

            except Exception as e:
                # Skip on any error
                continue

        print()
        print(f"Found {len(candidates)} candidates passing initial screen")

        # Sort by Sortino
        candidates.sort(key=lambda x: x['sortino'], reverse=True)

        # Take top 100
        top_candidates = candidates[:100]

        print(f"Selected top {len(top_candidates)} by Sortino ratio")

        return top_candidates

    def calculate_portfolio_fit_score(self, candidate: Dict) -> Dict:
        """
        Stage 2: Calculate how well this candidate fits YOUR portfolio

        Returns score 0-100 based on:
        - Incremental Sortino improvement (30%)
        - Diversification improvement (30%)
        - Growth potential (20%)
        - Replacement opportunity (20%)
        """
        symbol = candidate['symbol']

        # Get current portfolio analysis
        current_analysis = self.optimizer.analyze_portfolio()
        current_sortino = current_analysis['portfolio_sortino']
        current_diversification = current_analysis['diversification_score']

        # Current positions
        current_positions = {p['symbol']: p for p in current_analysis['positions']}

        # Skip if already in portfolio
        if symbol in current_positions:
            return {
                'symbol': symbol,
                'fit_score': 0,
                'note': 'Already in portfolio',
                **candidate
            }

        # Calculate scores

        # 1. Incremental Sortino (30 points max)
        # Simulate adding 5% position
        total_value = current_analysis['total_value']
        test_value = total_value * 0.05

        # Estimate new portfolio Sortino (weighted average)
        candidate_sortino = candidate['sortino']
        new_sortino = current_sortino * 0.95 + candidate_sortino * 0.05

        sortino_improvement = (new_sortino - current_sortino) / current_sortino
        sortino_score = min(sortino_improvement * 1000, 30)

        # 2. Diversification improvement (30 points max)
        # Estimate correlation with portfolio
        # For now, use a heuristic - lower score if symbol is in same sector
        avg_correlation = self._estimate_correlation(symbol, current_positions)
        diversification_score = (1 - avg_correlation) * 30

        # 3. Growth potential (20 points max)
        return_score = min((candidate['period_return_pct'] / 30) * 10, 10)  # 30% return = 10pts
        sortino_growth_score = min((candidate['sortino'] / 3.0) * 5, 5)  # 3.0 = 5pts

        # Volatility penalty
        if candidate['volatility'] < 0.30:
            vol_score = 5
        elif candidate['volatility'] < 0.45:
            vol_score = 3
        else:
            vol_score = 1

        growth_score = return_score + sortino_growth_score + vol_score

        # 4. Replacement opportunity (20 points max)
        # Compare to worst position
        worst_position = current_analysis['positions'][-1]  # Already sorted
        worst_sortino = worst_position['sortino']
        worst_return = worst_position['return_pct']

        replacement_score = 0
        if candidate_sortino > worst_sortino:
            replacement_score += 10
        if candidate['period_return_pct'] > worst_return:
            replacement_score += 10

        # Total fit score
        fit_score = sortino_score + diversification_score + growth_score + replacement_score

        return {
            'symbol': symbol,
            'fit_score': fit_score,
            'sortino_score': sortino_score,
            'diversification_score': diversification_score,
            'growth_score': growth_score,
            'replacement_score': replacement_score,
            'estimated_new_sortino': new_sortino,
            'estimated_correlation': avg_correlation,
            'can_replace': worst_position['symbol'],
            **candidate
        }

    def _estimate_correlation(self, symbol: str, current_positions: Dict) -> float:
        """
        Estimate correlation with current portfolio

        Uses simple heuristics based on sector and market cap
        """
        # Tech stocks - high correlation with each other
        tech_stocks = ['AAPL', 'MSFT', 'GOOGL', 'GOOG', 'AMZN', 'NVDA', 'META',
                       'TSLA', 'AMD', 'INTC', 'QCOM', 'ORCL', 'CRM', 'ADBE']

        # Mega cap - high correlation with market
        mega_cap = ['AAPL', 'MSFT', 'GOOGL', 'GOOG', 'AMZN', 'NVDA', 'META', 'TSLA']

        # Defensive - lower correlation
        defensive = ['WMT', 'PG', 'KO', 'PEP', 'JNJ', 'UNH', 'MCD', 'KMB', 'CL']

        correlations = []

        for pos_symbol in current_positions.keys():
            # Same symbol
            if symbol == pos_symbol:
                correlations.append(1.0)
                continue

            # Both tech
            if symbol in tech_stocks and pos_symbol in tech_stocks:
                correlations.append(0.75)
            # One tech, one not
            elif symbol in tech_stocks or pos_symbol in tech_stocks:
                correlations.append(0.60)
            # Both defensive
            elif symbol in defensive and pos_symbol in defensive:
                correlations.append(0.50)
            # One defensive
            elif symbol in defensive or pos_symbol in defensive:
                correlations.append(0.40)
            # Both mega cap
            elif symbol in mega_cap and pos_symbol in mega_cap:
                correlations.append(0.70)
            # Default moderate correlation
            else:
                correlations.append(0.55)

        return np.mean(correlations) if correlations else 0.50

    def generate_recommendations(self, scored_candidates: List[Dict], top_n: int = 5) -> List[Dict]:
        """
        Stage 3: Generate actionable trade recommendations

        For each top candidate, determine specific action:
        - ADD: Add new position
        - REPLACE: Swap weak position
        - INCREASE: Add to existing underweight position
        """
        # Get current portfolio state
        current_analysis = self.optimizer.analyze_portfolio()
        current_positions = {p['symbol']: p for p in current_analysis['positions']}
        num_positions = len(current_positions)
        total_value = current_analysis['total_value']

        recommendations = []

        for candidate in scored_candidates[:top_n * 2]:  # Check more to find best actions
            symbol = candidate['symbol']

            # Skip if already in portfolio
            if symbol in current_positions:
                continue

            rec = {
                'candidate': symbol,
                'fit_score': candidate['fit_score'],
                'candidate_sortino': candidate['sortino'],
                'candidate_return': candidate['period_return_pct']
            }

            # Determine action type

            # Option 1: REPLACE weak position
            worst_position = current_analysis['positions'][-1]
            if (worst_position['sortino'] < 1.2 or
                worst_position['distance_from_stop'] < 5.0):

                # Good candidate for replacement
                if candidate['sortino'] >= worst_position['sortino'] + 0.3:
                    position_value = worst_position['weight'] / 100 * total_value
                    shares_to_buy = position_value / candidate['current_price']

                    rec.update({
                        'action': 'REPLACE',
                        'replace_symbol': worst_position['symbol'],
                        'replace_shares': current_positions[worst_position['symbol']],
                        'buy_shares': shares_to_buy,
                        'trade_value': position_value,
                        'reason': f"Replace low Sortino ({worst_position['sortino']:.1f}) with high Sortino ({candidate['sortino']:.1f})",
                        'priority': 'HIGH' if worst_position['sortino'] < 1.0 else 'MEDIUM',
                        'expected_sortino_change': candidate['estimated_new_sortino'] - current_analysis['portfolio_sortino']
                    })
                    recommendations.append(rec)
                    continue

            # Option 2: ADD new position (if < 12 positions)
            if num_positions < 12:
                target_weight = 0.05  # 5%
                trade_value = total_value * target_weight
                shares_to_buy = trade_value / candidate['current_price']

                sortino_improvement = candidate['estimated_new_sortino'] - current_analysis['portfolio_sortino']

                if sortino_improvement >= 0.03:  # Meaningful improvement
                    rec.update({
                        'action': 'ADD',
                        'buy_shares': shares_to_buy,
                        'trade_value': trade_value,
                        'target_weight': target_weight * 100,
                        'reason': f"Add high-performing candidate (Sortino {candidate['sortino']:.1f}, {candidate['period_return_pct']:.1f}% return)",
                        'priority': 'MEDIUM',
                        'expected_sortino_change': sortino_improvement
                    })
                    recommendations.append(rec)
                    continue

            # Option 3: REBALANCE from overweight position
            overweight_positions = [p for p in current_analysis['positions'] if p['weight'] > 25]

            if overweight_positions:
                overweight = overweight_positions[0]
                trim_amount = total_value * 0.05  # Trim 5%
                shares_to_buy = trim_amount / candidate['current_price']

                rec.update({
                    'action': 'REBALANCE',
                    'trim_symbol': overweight['symbol'],
                    'trim_weight': 5.0,
                    'buy_shares': shares_to_buy,
                    'trade_value': trim_amount,
                    'reason': f"Trim overweight position ({overweight['weight']:.1f}%), add diversification",
                    'priority': 'LOW',
                    'expected_sortino_change': sortino_improvement if 'sortino_improvement' in locals() else 0
                })
                recommendations.append(rec)

        # Sort by priority and fit score
        priority_order = {'HIGH': 0, 'MEDIUM': 1, 'LOW': 2}
        recommendations.sort(key=lambda x: (priority_order.get(x['priority'], 3), -x['fit_score']))

        return recommendations[:top_n]

    def print_recommendations_report(self, recommendations: List[Dict]) -> str:
        """Generate formatted recommendations report"""
        lines = []
        lines.append("=" * 100)
        lines.append("TOP PORTFOLIO CANDIDATES - WEEKLY RECOMMENDATIONS")
        lines.append("=" * 100)
        lines.append("")

        if not recommendations:
            lines.append("No recommendations at this time.")
            lines.append("")
            lines.append("This means your portfolio is well-optimized!")
            lines.append("=" * 100)
            return "\n".join(lines)

        current_analysis = self.optimizer.analyze_portfolio()

        lines.append("CURRENT PORTFOLIO:")
        lines.append("-" * 100)
        lines.append(f"Sortino: {current_analysis['portfolio_sortino']:.2f}")
        lines.append(f"Diversification: {current_analysis['diversification_score']:.3f}")
        lines.append(f"Positions: {len(current_analysis['positions'])}")
        lines.append("")

        for i, rec in enumerate(recommendations, 1):
            priority_emoji = {'HIGH': '🔴', 'MEDIUM': '🟡', 'LOW': '🟢'}.get(rec['priority'], '')

            lines.append(f"{i}. {rec['action']}: {rec['candidate']}")
            lines.append(f"   {priority_emoji} Priority: {rec['priority']} | Fit Score: {rec['fit_score']:.1f}/100")
            lines.append("")

            if rec['action'] == 'REPLACE':
                lines.append(f"   Replace: {rec['replace_symbol']} → {rec['candidate']}")
                lines.append(f"   Why: {rec['reason']}")
                lines.append("")
                lines.append(f"   Candidate Metrics:")
                lines.append(f"     • Sortino: {rec['candidate_sortino']:.2f}")
                lines.append(f"     • 30-day return: {rec['candidate_return']:.1f}%")
                lines.append("")
                lines.append(f"   Expected Impact:")
                lines.append(f"     • Portfolio Sortino: {current_analysis['portfolio_sortino']:.2f} → {current_analysis['portfolio_sortino'] + rec['expected_sortino_change']:.2f} ({rec['expected_sortino_change']:+.2f})")
                lines.append("")
                lines.append(f"   Action: SELL {rec['replace_symbol']}, BUY ${rec['trade_value']:,.0f} {rec['candidate']} ({rec['buy_shares']:.2f} shares)")

            elif rec['action'] == 'ADD':
                lines.append(f"   Add: {rec['candidate']} ({rec['target_weight']:.1f}% position)")
                lines.append(f"   Why: {rec['reason']}")
                lines.append("")
                lines.append(f"   Candidate Metrics:")
                lines.append(f"     • Sortino: {rec['candidate_sortino']:.2f}")
                lines.append(f"     • 30-day return: {rec['candidate_return']:.1f}%")
                lines.append("")
                lines.append(f"   Expected Impact:")
                lines.append(f"     • Portfolio Sortino: {current_analysis['portfolio_sortino']:.2f} → {current_analysis['portfolio_sortino'] + rec['expected_sortino_change']:.2f} ({rec['expected_sortino_change']:+.2f})")
                lines.append(f"     • Positions: {len(current_analysis['positions'])} → {len(current_analysis['positions']) + 1}")
                lines.append("")
                lines.append(f"   Action: BUY ${rec['trade_value']:,.0f} {rec['candidate']} ({rec['buy_shares']:.2f} shares)")

            elif rec['action'] == 'REBALANCE':
                lines.append(f"   Trim: {rec['trim_symbol']} | Add: {rec['candidate']}")
                lines.append(f"   Why: {rec['reason']}")
                lines.append("")
                lines.append(f"   Action: TRIM {rec['trim_symbol']} by {rec['trim_weight']:.1f}%, BUY ${rec['trade_value']:,.0f} {rec['candidate']}")

            lines.append("")
            lines.append("-" * 100)
            lines.append("")

        lines.append("=" * 100)

        return "\n".join(lines)


def main():
    """Command line interface"""
    import sys

    selector = CandidateSelector()

    if len(sys.argv) < 2:
        print("Usage: python candidates.py [screen|score|recommend|full|quick|demo]")
        print()
        print("Commands:")
        print("  quick - Fast screening with top 20 stocks (~2 min)")
        print("  full  - Complete screening with 120 stocks (~6 min)")
        print("  demo  - Demo mode with simulated data")
        sys.exit(1)

    command = sys.argv[1].lower()

    # Demo mode with simulated data
    if command == "demo":
        print("Running in DEMO mode with simulated candidate data...")
        print("=" * 80)
        print()

        # Simulated candidates (as if we screened S&P 500)
        demo_candidates = [
            {'symbol': 'GOOGL', 'current_price': 142.50, 'period_return': 0.15, 'period_return_pct': 15.0, 'sortino': 2.3, 'volatility': 0.28, 'data_points': 30},
            {'symbol': 'META', 'current_price': 485.20, 'period_return': 0.18, 'period_return_pct': 18.0, 'sortino': 2.1, 'volatility': 0.32, 'data_points': 30},
            {'symbol': 'UNH', 'current_price': 525.80, 'period_return': 0.12, 'period_return_pct': 12.0, 'sortino': 2.5, 'volatility': 0.22, 'data_points': 30},
            {'symbol': 'JPM', 'current_price': 195.50, 'period_return': 0.10, 'period_return_pct': 10.0, 'sortino': 1.9, 'volatility': 0.25, 'data_points': 30},
            {'symbol': 'CAT', 'current_price': 365.20, 'period_return': 0.08, 'period_return_pct': 8.0, 'sortino': 1.7, 'volatility': 0.30, 'data_points': 30},
            {'symbol': 'NFLX', 'current_price': 680.30, 'period_return': 0.20, 'period_return_pct': 20.0, 'sortino': 1.8, 'volatility': 0.42, 'data_points': 30},
            {'symbol': 'DIS', 'current_price': 112.40, 'period_return': 0.07, 'period_return_pct': 7.0, 'sortino': 1.6, 'volatility': 0.35, 'data_points': 30},
        ]

        print("Stage 1: Top candidates by Sortino")
        print("-" * 80)
        for i, c in enumerate(demo_candidates, 1):
            print(f"{i}. {c['symbol']:<6} Sortino: {c['sortino']:.2f} | Return: {c['period_return_pct']:>5.1f}% | Vol: {c['volatility']*100:>5.1f}%")

        print("\nStage 2: Scoring portfolio fit...")
        print("-" * 80)
        scored = []
        for candidate in demo_candidates:
            score_data = selector.calculate_portfolio_fit_score(candidate)
            if score_data['fit_score'] > 0:
                scored.append(score_data)

        scored.sort(key=lambda x: x['fit_score'], reverse=True)

        print("\nTop 5 by Portfolio Fit Score:")
        for i, c in enumerate(scored[:5], 1):
            print(f"{i}. {c['symbol']:<6} Fit: {c['fit_score']:>5.1f}/100 | Sortino: {c['sortino']:.2f} | Est. Corr: {c['estimated_correlation']:.2f}")

        print("\nStage 3: Generating recommendations...")
        print("=" * 80)
        recommendations = selector.generate_recommendations(scored, top_n=5)

        print()
        print(selector.print_recommendations_report(recommendations))

        return

    if command == "screen":
        # Stage 1: Screen universe
        candidates = selector.screen_universe()

        print("\nTop 10 by Sortino:")
        print("-" * 80)
        for i, c in enumerate(candidates[:10], 1):
            print(f"{i:2}. {c['symbol']:<6} Sortino: {c['sortino']:>5.2f} | Return: {c['period_return_pct']:>6.1f}% | Vol: {c['volatility']*100:>5.1f}%")

        # Save for next stage
        with open('candidate_screen.json', 'w') as f:
            json.dump(candidates, f, indent=2)

        print(f"\nSaved {len(candidates)} candidates to candidate_screen.json")

    elif command == "score":
        # Stage 2: Score portfolio fit
        try:
            with open('candidate_screen.json', 'r') as f:
                candidates = json.load(f)
        except FileNotFoundError:
            print("Error: Run 'screen' first to generate candidates")
            sys.exit(1)

        print("Scoring portfolio fit for candidates...")
        scored = []
        for candidate in candidates:
            score_data = selector.calculate_portfolio_fit_score(candidate)
            if score_data['fit_score'] > 0:
                scored.append(score_data)

        scored.sort(key=lambda x: x['fit_score'], reverse=True)

        print("\nTop 10 by Portfolio Fit:")
        print("-" * 80)
        for i, c in enumerate(scored[:10], 1):
            print(f"{i:2}. {c['symbol']:<6} Fit: {c['fit_score']:>5.1f} | Sortino: {c['sortino']:>5.2f} | Can replace: {c['can_replace']}")

        # Save for next stage
        with open('candidate_scores.json', 'w') as f:
            json.dump(scored, f, indent=2)

        print(f"\nSaved {len(scored)} scored candidates to candidate_scores.json")

    elif command == "recommend":
        # Stage 3: Generate recommendations
        try:
            with open('candidate_scores.json', 'r') as f:
                scored_candidates = json.load(f)
        except FileNotFoundError:
            print("Error: Run 'score' first to score candidates")
            sys.exit(1)

        recommendations = selector.generate_recommendations(scored_candidates)

        print(selector.print_recommendations_report(recommendations))

        # Save recommendations
        with open('candidate_recommendations.json', 'w') as f:
            json.dump(recommendations, f, indent=2)

    elif command == "quick":
        # Run all stages with small universe (fast)
        print("STAGE 1: Quick screening (20 stocks)...")
        print("=" * 100)
        candidates = selector.screen_universe(universe=QUICK_UNIVERSE)

        print("\nSTAGE 2: Scoring portfolio fit...")
        print("=" * 100)
        scored = []
        for candidate in candidates:
            score_data = selector.calculate_portfolio_fit_score(candidate)
            if score_data['fit_score'] > 0:
                scored.append(score_data)

        scored.sort(key=lambda x: x['fit_score'], reverse=True)

        print(f"Scored {len(scored)} candidates")

        print("\nSTAGE 3: Generating recommendations...")
        print("=" * 100)
        recommendations = selector.generate_recommendations(scored)

        print()
        print(selector.print_recommendations_report(recommendations))

    elif command == "full":
        # Run all stages
        print("STAGE 1: Screening universe...")
        print("=" * 100)
        candidates = selector.screen_universe()

        print("\nSTAGE 2: Scoring portfolio fit...")
        print("=" * 100)
        scored = []
        for candidate in candidates:
            score_data = selector.calculate_portfolio_fit_score(candidate)
            if score_data['fit_score'] > 0:
                scored.append(score_data)

        scored.sort(key=lambda x: x['fit_score'], reverse=True)

        print(f"Scored {len(scored)} candidates")

        print("\nSTAGE 3: Generating recommendations...")
        print("=" * 100)
        recommendations = selector.generate_recommendations(scored)

        print()
        print(selector.print_recommendations_report(recommendations))

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
