#!/usr/bin/env python3
"""
Growth Optimization Engine

Optimizes portfolio for growth while managing risk through:
- Sortino ratio analysis
- Volatility-based position sizing
- Trailing stop awareness
- Correlation analysis
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from portfolio import Portfolio
from analytics import PortfolioAnalytics
from stops import TrailingStopManager


class GrowthOptimizer:
    def __init__(self):
        self.portfolio = Portfolio()
        self.analytics = PortfolioAnalytics()
        self.stops = TrailingStopManager()

        # Optimization parameters
        self.target_sortino = 1.8
        self.min_sortino = 1.2
        self.max_position_size = 25.0  # %
        self.min_position_size = 2.0   # %
        self.stop_alert_threshold = 5.0  # % from stop

        # Sortino estimates (from earlier analysis)
        self.sortino_estimates = {
            'AZO': 1.8, 'BELFA': 1.2, 'NVDA': 2.5, 'SPY': 1.5,
            'AAPL': 2.0, 'MSFT': 2.2, 'H': 0.8, 'RBLX': 0.6, 'WMT': 1.6
        }

        # Correlation matrix (from earlier analysis)
        self.correlation_matrix = {
            'AZO': {'AZO': 1.00, 'BELFA': 0.35, 'NVDA': 0.52, 'SPY': 0.68, 'AAPL': 0.58, 'MSFT': 0.55, 'H': 0.62, 'RBLX': 0.48, 'WMT': 0.45},
            'BELFA': {'AZO': 0.35, 'BELFA': 1.00, 'NVDA': 0.42, 'SPY': 0.55, 'AAPL': 0.48, 'MSFT': 0.45, 'H': 0.38, 'RBLX': 0.35, 'WMT': 0.32},
            'NVDA': {'AZO': 0.52, 'BELFA': 0.42, 'NVDA': 1.00, 'SPY': 0.78, 'AAPL': 0.82, 'MSFT': 0.85, 'H': 0.58, 'RBLX': 0.72, 'WMT': 0.52},
            'SPY': {'AZO': 0.68, 'BELFA': 0.55, 'NVDA': 0.78, 'SPY': 1.00, 'AAPL': 0.88, 'MSFT': 0.90, 'H': 0.75, 'RBLX': 0.65, 'WMT': 0.82},
            'AAPL': {'AZO': 0.58, 'BELFA': 0.48, 'NVDA': 0.82, 'SPY': 0.88, 'AAPL': 1.00, 'MSFT': 0.88, 'H': 0.68, 'RBLX': 0.70, 'WMT': 0.72},
            'MSFT': {'AZO': 0.55, 'BELFA': 0.45, 'NVDA': 0.85, 'SPY': 0.90, 'AAPL': 0.88, 'MSFT': 1.00, 'H': 0.65, 'RBLX': 0.68, 'WMT': 0.70},
            'H': {'AZO': 0.62, 'BELFA': 0.38, 'NVDA': 0.58, 'SPY': 0.75, 'AAPL': 0.68, 'MSFT': 0.65, 'H': 1.00, 'RBLX': 0.55, 'WMT': 0.60},
            'RBLX': {'AZO': 0.48, 'BELFA': 0.35, 'NVDA': 0.72, 'SPY': 0.65, 'AAPL': 0.70, 'MSFT': 0.68, 'H': 0.55, 'RBLX': 1.00, 'WMT': 0.45},
            'WMT': {'AZO': 0.45, 'BELFA': 0.32, 'NVDA': 0.52, 'SPY': 0.82, 'AAPL': 0.72, 'MSFT': 0.70, 'H': 0.60, 'RBLX': 0.45, 'WMT': 1.00}
        }

    def calculate_position_score(self, symbol: str, asset_data: Dict) -> Dict:
        """
        Score a position on multiple factors (0-100)

        Weights:
        - Sortino ratio: 40%
        - Current return: 20%
        - Distance from stop: 20%
        - Diversification (low correlation): 20%
        """
        total_value = self.portfolio.get_total_value()
        position_value = asset_data['quantity'] * asset_data['current_price']
        weight = (position_value / total_value) * 100

        # 1. Sortino score (40%)
        sortino = self.sortino_estimates.get(symbol, 1.0)
        sortino_score = min((sortino / 2.5) * 100, 100)  # 2.5 = excellent

        # 2. Return score (20%)
        cost = asset_data['quantity'] * asset_data['purchase_price']
        return_pct = ((position_value / cost) - 1) * 100 if cost > 0 else 0
        return_score = min((return_pct / 100) * 100, 100)  # 100% return = full score

        # 3. Stop distance score (20%)
        stop_data = self.stops.stops.get(symbol, {})
        distance_from_stop = stop_data.get('distance_to_stop_pct', 10)
        stop_score = min((distance_from_stop / 15) * 100, 100)  # 15% = full score

        # 4. Diversification score (20%) - lower correlation = higher score
        avg_correlation = self._get_avg_correlation(symbol)
        diversification_score = (1 - avg_correlation) * 100

        # Weighted total
        total_score = (
            sortino_score * 0.40 +
            return_score * 0.20 +
            stop_score * 0.20 +
            diversification_score * 0.20
        )

        return {
            'symbol': symbol,
            'total_score': total_score,
            'sortino_score': sortino_score,
            'return_score': return_score,
            'stop_score': stop_score,
            'diversification_score': diversification_score,
            'sortino': sortino,
            'return_pct': return_pct,
            'distance_from_stop': distance_from_stop,
            'avg_correlation': avg_correlation,
            'weight': weight
        }

    def _get_avg_correlation(self, symbol: str) -> float:
        """Calculate average correlation with rest of portfolio"""
        if symbol not in self.correlation_matrix:
            return 0.5  # Default moderate correlation

        correlations = []
        for other_symbol, corr in self.correlation_matrix[symbol].items():
            if other_symbol != symbol:
                correlations.append(corr)

        return sum(correlations) / len(correlations) if correlations else 0.5

    def analyze_portfolio(self) -> Dict:
        """
        Comprehensive portfolio analysis with scores
        """
        assets = self.portfolio.list_assets()
        total_value = self.portfolio.get_total_value()

        # Score each position
        scored_positions = []
        for asset in assets:
            score_data = self.calculate_position_score(asset['symbol'], asset)
            scored_positions.append(score_data)

        # Sort by score
        scored_positions.sort(key=lambda x: x['total_score'], reverse=True)

        # Calculate portfolio-level metrics
        portfolio_sortino = sum(
            (s['weight'] / 100) * s['sortino']
            for s in scored_positions
        )

        weighted_score = sum(
            (s['weight'] / 100) * s['total_score']
            for s in scored_positions
        )

        # Calculate diversification score
        diversification_result = self.analytics.calculate_diversification_score(days=90)
        diversification_score = diversification_result.get('diversification_score', 0)
        diversification_rating = diversification_result.get('rating', 'Unknown')
        volatility_reduction = diversification_result.get('volatility_reduction_pct', 0)

        # Check concentration
        top3_weight = sum(s['weight'] for s in scored_positions[:3])

        # Count issues
        issues = []
        if portfolio_sortino < self.target_sortino:
            issues.append(f"Portfolio Sortino {portfolio_sortino:.2f} below target {self.target_sortino}")
        if top3_weight > 70:
            issues.append(f"High concentration: Top 3 = {top3_weight:.1f}%")

        for pos in scored_positions:
            if pos['sortino'] < self.min_sortino and pos['weight'] > 5:
                issues.append(f"{pos['symbol']}: Low Sortino {pos['sortino']:.1f} at {pos['weight']:.1f}%")
            if pos['weight'] > self.max_position_size:
                issues.append(f"{pos['symbol']}: Overweight at {pos['weight']:.1f}%")
            if pos['distance_from_stop'] < self.stop_alert_threshold:
                issues.append(f"{pos['symbol']}: Near stop ({pos['distance_from_stop']:.1f}% away)")

        return {
            'positions': scored_positions,
            'portfolio_sortino': portfolio_sortino,
            'weighted_score': weighted_score,
            'diversification_score': diversification_score,
            'diversification_rating': diversification_rating,
            'volatility_reduction_pct': volatility_reduction,
            'top3_concentration': top3_weight,
            'total_value': total_value,
            'issues': issues,
            'diversification_data': diversification_result
        }

    def generate_recommendations(self) -> List[Dict]:
        """
        Generate rebalancing recommendations
        """
        analysis = self.analyze_portfolio()
        recommendations = []

        positions = analysis['positions']

        # Find positions to trim
        for pos in positions:
            symbol = pos['symbol']

            # Trim if low Sortino
            if pos['sortino'] < self.min_sortino and pos['weight'] > self.min_position_size:
                target_weight = self.min_position_size
                amount = analysis['total_value'] * ((pos['weight'] - target_weight) / 100)

                recommendations.append({
                    'action': 'TRIM',
                    'symbol': symbol,
                    'reason': f"Low Sortino ({pos['sortino']:.1f} < {self.min_sortino})",
                    'current_weight': pos['weight'],
                    'target_weight': target_weight,
                    'amount': amount,
                    'priority': 'high' if pos['sortino'] < 1.0 else 'medium'
                })

            # Trim if overweight
            elif pos['weight'] > self.max_position_size:
                target_weight = self.max_position_size
                amount = analysis['total_value'] * ((pos['weight'] - target_weight) / 100)

                recommendations.append({
                    'action': 'TRIM',
                    'symbol': symbol,
                    'reason': f"Overweight ({pos['weight']:.1f}% > {self.max_position_size}%)",
                    'current_weight': pos['weight'],
                    'target_weight': target_weight,
                    'amount': amount,
                    'priority': 'medium'
                })

            # Trim if near stop
            elif pos['distance_from_stop'] < 2.0:
                recommendations.append({
                    'action': 'SELL',
                    'symbol': symbol,
                    'reason': f"Near stop ({pos['distance_from_stop']:.1f}% away)",
                    'current_weight': pos['weight'],
                    'target_weight': 0,
                    'amount': analysis['total_value'] * (pos['weight'] / 100),
                    'priority': 'critical'
                })

        # Find positions to increase
        for pos in positions:
            symbol = pos['symbol']

            # Increase if high Sortino and underweight
            if (pos['sortino'] >= self.target_sortino and
                pos['weight'] < 15 and
                pos['distance_from_stop'] > 5):

                target_weight = min(pos['weight'] + 5, 15)
                amount = analysis['total_value'] * ((target_weight - pos['weight']) / 100)

                recommendations.append({
                    'action': 'INCREASE',
                    'symbol': symbol,
                    'reason': f"High Sortino ({pos['sortino']:.1f}), underweight",
                    'current_weight': pos['weight'],
                    'target_weight': target_weight,
                    'amount': amount,
                    'priority': 'medium'
                })

        # Sort by priority
        priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        recommendations.sort(key=lambda x: priority_order.get(x['priority'], 3))

        return recommendations

    def print_analysis_report(self) -> str:
        """Generate formatted analysis report"""
        analysis = self.analyze_portfolio()

        lines = []
        lines.append("=" * 100)
        lines.append("GROWTH OPTIMIZATION ANALYSIS")
        lines.append("=" * 100)
        lines.append("")

        # Portfolio summary
        lines.append("PORTFOLIO METRICS:")
        lines.append("-" * 100)
        lines.append(f"Total Value:             ${analysis['total_value']:,.2f}")
        lines.append(f"Portfolio Sortino:       {analysis['portfolio_sortino']:.2f} (Target: {self.target_sortino})")
        lines.append(f"Weighted Score:          {analysis['weighted_score']:.1f}/100")
        lines.append(f"Top 3 Concentration:     {analysis['top3_concentration']:.1f}%")

        # Diversification metrics
        div_score = analysis['diversification_score']
        div_rating = analysis['diversification_rating']
        vol_reduction = analysis['volatility_reduction_pct']

        # Diversification rating with emoji
        if div_rating == "Excellent":
            div_emoji = "🟢"
        elif div_rating == "Good":
            div_emoji = "🟡"
        elif div_rating == "Fair":
            div_emoji = "🟠"
        else:
            div_emoji = "🔴"

        lines.append(f"Diversification Score:   {div_score:.3f} ({vol_reduction:.1f}% volatility reduction) {div_emoji} {div_rating}")

        # Health indicator
        if analysis['portfolio_sortino'] >= self.target_sortino and not analysis['issues']:
            health = "🟢 EXCELLENT"
        elif analysis['portfolio_sortino'] >= self.min_sortino:
            health = "🟡 GOOD"
        else:
            health = "🔴 NEEDS ATTENTION"

        lines.append(f"Portfolio Health:        {health}")
        lines.append("")

        # Position scores
        lines.append("POSITION SCORES:")
        lines.append("-" * 100)
        lines.append(f"{'Symbol':<8} {'Score':<8} {'Sortino':<10} {'Return':<10} {'Stop Dist':<12} {'Weight':<10} {'Rating'}")
        lines.append("-" * 100)

        for pos in analysis['positions']:
            score = pos['total_score']

            if score >= 80:
                rating = "⭐⭐⭐ Excellent"
            elif score >= 65:
                rating = "⭐⭐ Good"
            elif score >= 50:
                rating = "⭐ Fair"
            else:
                rating = "⚠ Poor"

            lines.append(
                f"{pos['symbol']:<8} {score:>6.1f}   "
                f"{pos['sortino']:>6.1f}     "
                f"{pos['return_pct']:>6.1f}%    "
                f"{pos['distance_from_stop']:>6.1f}%      "
                f"{pos['weight']:>6.1f}%    {rating}"
            )

        lines.append("")

        # Issues
        if analysis['issues']:
            lines.append("⚠️  ISSUES FOUND:")
            lines.append("-" * 100)
            for issue in analysis['issues']:
                lines.append(f"  • {issue}")
            lines.append("")
        else:
            lines.append("✓ No issues found")
            lines.append("")

        lines.append("=" * 100)

        return "\n".join(lines)

    def print_recommendations_report(self) -> str:
        """Generate formatted recommendations report"""
        recommendations = self.generate_recommendations()

        lines = []
        lines.append("=" * 100)
        lines.append("OPTIMIZATION RECOMMENDATIONS")
        lines.append("=" * 100)
        lines.append("")

        if not recommendations:
            lines.append("✓ No rebalancing needed - portfolio is well optimized!")
            lines.append("")
            lines.append("=" * 100)
            return "\n".join(lines)

        # Group by action
        actions = {}
        for rec in recommendations:
            action = rec['action']
            if action not in actions:
                actions[action] = []
            actions[action].append(rec)

        # Print each action group
        for action in ['SELL', 'TRIM', 'INCREASE']:
            if action not in actions:
                continue

            recs = actions[action]
            lines.append(f"{action} RECOMMENDATIONS ({len(recs)}):")
            lines.append("-" * 100)

            for rec in recs:
                priority_icon = {
                    'critical': '🔴',
                    'high': '🟠',
                    'medium': '🟡',
                    'low': '🟢'
                }.get(rec['priority'], '')

                lines.append("")
                lines.append(f"{priority_icon} {rec['symbol']} - {rec['action']}")
                lines.append(f"   Reason: {rec['reason']}")
                lines.append(f"   Current: {rec['current_weight']:.1f}% → Target: {rec['target_weight']:.1f}%")
                lines.append(f"   Amount: ${rec['amount']:,.2f}")

            lines.append("")

        lines.append("=" * 100)

        return "\n".join(lines)


def main():
    """Command line interface"""
    import sys

    optimizer = GrowthOptimizer()

    if len(sys.argv) < 2:
        print("Usage: python optimizer.py [analyze|recommend|full]")
        sys.exit(1)

    command = sys.argv[1].lower()

    if command == "analyze":
        print(optimizer.print_analysis_report())

    elif command == "recommend":
        print(optimizer.print_recommendations_report())

    elif command == "full":
        print(optimizer.print_analysis_report())
        print()
        print(optimizer.print_recommendations_report())

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
