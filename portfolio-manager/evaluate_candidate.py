#!/usr/bin/env python3
"""
Candidate Evaluation Tool

Evaluates any stock symbol against your current portfolio to determine:
- Portfolio fit score
- Optimal position sizing
- Expected impact on metrics
- Risk assessment
- Actionable recommendation
"""

import sys
import json
from datetime import datetime
from typing import Dict, Optional
import numpy as np

from portfolio import Portfolio
from analytics import PortfolioAnalytics
from prices import get_stock_price, get_historical_prices
from optimizer import GrowthOptimizer


class CandidateEvaluator:
    def __init__(self):
        self.portfolio = Portfolio()
        self.analytics = PortfolioAnalytics()
        self.optimizer = GrowthOptimizer()

    def evaluate_symbol(self, symbol: str, days: int = 30) -> Dict:
        """
        Comprehensive evaluation of a candidate symbol

        Args:
            symbol: Stock ticker to evaluate
            days: Days of historical data to analyze

        Returns:
            Complete evaluation report
        """
        symbol = symbol.upper()

        print("=" * 100)
        print(f"CANDIDATE EVALUATION: {symbol}")
        print("=" * 100)
        print()

        # Get current portfolio state
        current_assets = self.portfolio.list_assets()
        total_portfolio_value = sum(a['quantity'] * a['current_price'] for a in current_assets)

        print("STEP 1: Fetching candidate data...")
        print("-" * 100)

        # Get candidate price data
        current_price_data = get_stock_price(symbol)
        if 'error' in current_price_data or current_price_data.get('price', 0) <= 0:
            return {
                'symbol': symbol,
                'error': 'Unable to fetch price data',
                'recommendation': 'SKIP - Data unavailable'
            }

        current_price = current_price_data['price']
        print(f"✓ Current Price: ${current_price:.2f}")

        # Get historical data
        hist_data = get_historical_prices(symbol, days + 10, 'stock')
        if 'error' in hist_data or not hist_data.get('prices'):
            return {
                'symbol': symbol,
                'error': 'Unable to fetch historical data',
                'recommendation': 'SKIP - Insufficient data'
            }

        prices = hist_data['prices']
        print(f"✓ Historical Data: {len(prices)} days")
        print()

        # Calculate candidate metrics
        print("STEP 2: Calculating candidate metrics...")
        print("-" * 100)

        candidate_metrics = self._calculate_candidate_metrics(symbol, prices, days)

        print(f"30-day Return: {candidate_metrics['period_return_pct']:>6.1f}%")
        print(f"Sortino Ratio: {candidate_metrics['sortino']:>6.2f}")
        print(f"Volatility: {candidate_metrics['volatility']*100:>6.1f}% (annualized)")
        print(f"Max Drawdown: {candidate_metrics['max_drawdown']*100:>6.1f}%")
        print()

        # Calculate portfolio fit
        print("STEP 3: Analyzing portfolio fit...")
        print("-" * 100)

        fit_analysis = self._calculate_portfolio_fit(symbol, candidate_metrics, current_assets)

        print(f"Portfolio Fit Score: {fit_analysis['fit_score']:.1f}/100")
        print(f"  • Incremental Sortino: {fit_analysis['sortino_component']:.1f}/30")
        print(f"  • Diversification: {fit_analysis['diversification_component']:.1f}/30")
        print(f"  • Growth Potential: {fit_analysis['growth_component']:.1f}/20")
        print(f"  • Replacement Opportunity: {fit_analysis['replacement_component']:.1f}/20")
        print()

        # Calculate optimal position sizing
        print("STEP 4: Determining optimal position size...")
        print("-" * 100)

        sizing = self._calculate_optimal_sizing(
            symbol,
            current_price,
            candidate_metrics,
            total_portfolio_value,
            current_assets
        )

        print(f"Recommended Position Size: ${sizing['dollar_amount']:,.2f} ({sizing['percent_of_portfolio']:.1f}%)")
        print(f"Shares to Buy: {sizing['shares']:.4f}")
        print(f"Reasoning: {sizing['reasoning']}")
        print()

        # Expected impact analysis
        print("STEP 5: Projecting portfolio impact...")
        print("-" * 100)

        impact = self._project_impact(
            symbol,
            sizing['dollar_amount'],
            candidate_metrics,
            total_portfolio_value,
            current_assets
        )

        # Get current portfolio Sortino using optimizer's calculation
        analysis_current = self.optimizer.analyze_portfolio()
        current_sortino = analysis_current.get('portfolio_sortino', 1.0)

        current_div = self.analytics.calculate_diversification_score()

        print(f"Current Portfolio Sortino: {current_sortino:.2f}")
        print(f"Projected Portfolio Sortino: {impact['projected_sortino']:.2f} ({impact['sortino_change']:+.2f})")
        print()
        print(f"Current Diversification: {current_div.get('diversification_score', 0):.3f}")
        print(f"Projected Diversification: {impact['projected_diversification']:.3f} ({impact['diversification_change']:+.3f})")
        print()
        print(f"Position Count: {len(current_assets)} → {len(current_assets) + (0 if sizing['action'] == 'REPLACE' else 1)}")
        print()

        # Risk assessment
        print("STEP 6: Risk assessment...")
        print("-" * 100)

        risk = self._assess_risk(symbol, candidate_metrics, sizing, current_assets)

        print(f"Risk Level: {risk['risk_level']}")
        print(f"Recommended Stop-Loss: {risk['stop_loss_pct']:.1f}% (${risk['stop_loss_price']:.2f})")
        print(f"Correlation Risk: {risk['correlation_risk']}")
        print()

        if risk['warnings']:
            print("⚠️  Risk Warnings:")
            for warning in risk['warnings']:
                print(f"  • {warning}")
            print()

        # Final recommendation
        print("=" * 100)
        print("RECOMMENDATION:")
        print("=" * 100)

        recommendation = self._generate_recommendation(
            symbol,
            current_price,
            candidate_metrics,
            fit_analysis,
            sizing,
            impact,
            risk
        )

        print(f"Action: {recommendation['action']}")
        print(f"Priority: {recommendation['priority']}")
        print()
        print(f"{recommendation['summary']}")
        print()

        if recommendation['action'] != 'PASS':
            print(f"Trade Details:")
            if sizing['action'] == 'REPLACE' and sizing.get('replace_symbol'):
                print(f"  SELL: All shares of {sizing['replace_symbol']}")
            print(f"  BUY: {sizing['shares']:.4f} shares {symbol} @ ${current_price:.2f}")
            print(f"  Total Investment: ${sizing['dollar_amount']:,.2f}")
            print(f"  Set Stop-Loss: ${risk['stop_loss_price']:.2f}")

        print()
        print("=" * 100)

        return {
            'symbol': symbol,
            'current_price': current_price,
            'metrics': candidate_metrics,
            'fit_analysis': fit_analysis,
            'sizing': sizing,
            'impact': impact,
            'risk': risk,
            'recommendation': recommendation
        }

    def _calculate_candidate_metrics(self, symbol: str, prices: list, days: int) -> Dict:
        """Calculate key metrics for the candidate"""

        if len(prices) < days + 1:
            return {'error': 'Insufficient price history'}

        # Get price series
        close_prices = []
        for p in prices[-(days+1):]:
            close = p.get('close', p.get('price'))
            if close:
                close_prices.append(float(close))

        if len(close_prices) < days:
            return {'error': 'Insufficient valid prices'}

        # Calculate returns
        returns = []
        for i in range(1, len(close_prices)):
            ret = (close_prices[i] - close_prices[i-1]) / close_prices[i-1]
            returns.append(ret)

        returns_array = np.array(returns)

        # Period return
        period_return = (close_prices[-1] - close_prices[0]) / close_prices[0]

        # Volatility
        daily_vol = np.std(returns_array)
        annual_vol = daily_vol * np.sqrt(252)

        # Sortino ratio
        downside_returns = returns_array[returns_array < 0]
        if len(downside_returns) > 0:
            downside_std = np.std(downside_returns)
            if downside_std > 0:
                mean_return = np.mean(returns_array)
                sortino = (mean_return * 252) / (downside_std * np.sqrt(252))
            else:
                sortino = 10.0  # No downside volatility
        else:
            sortino = 10.0  # No negative returns

        # Max drawdown
        cumulative = [1.0]
        for ret in returns:
            cumulative.append(cumulative[-1] * (1 + ret))

        running_max = cumulative[0]
        max_dd = 0
        for val in cumulative:
            if val > running_max:
                running_max = val
            dd = (val - running_max) / running_max
            if dd < max_dd:
                max_dd = dd

        return {
            'period_return': period_return,
            'period_return_pct': period_return * 100,
            'volatility': annual_vol,
            'sortino': sortino,
            'max_drawdown': max_dd,
            'returns': returns,
            'data_points': len(returns)
        }

    def _calculate_portfolio_fit(self, symbol: str, candidate_metrics: Dict, current_assets: list) -> Dict:
        """Calculate how well this candidate fits the portfolio"""

        # Get portfolio Sortino - use optimizer's weighted calculation
        analysis = self.optimizer.analyze_portfolio()
        current_sortino = analysis.get('portfolio_sortino', 1.0)

        # 1. Incremental Sortino (30 points)
        candidate_sortino = candidate_metrics['sortino']

        # Estimate new portfolio Sortino if we add 5% position
        estimated_new_sortino = current_sortino * 0.95 + candidate_sortino * 0.05
        sortino_improvement = (estimated_new_sortino - current_sortino) / current_sortino if current_sortino > 0 else 0
        sortino_score = min(sortino_improvement * 1000, 30)  # Cap at 30

        # 2. Diversification (30 points)
        # Estimate correlation (simplified - based on sector/volatility similarity)
        avg_correlation = self._estimate_correlation(symbol, current_assets)
        diversification_score = (1 - avg_correlation) * 30

        # 3. Growth Potential (20 points)
        return_score = min(candidate_metrics['period_return_pct'] / 2, 10)  # Up to 10 pts
        sortino_quality_score = min(candidate_sortino / 2, 5)  # Up to 5 pts
        vol_penalty = max(5 - (candidate_metrics['volatility'] * 10), 0)  # Up to 5 pts
        growth_score = return_score + sortino_quality_score + vol_penalty

        # 4. Replacement Opportunity (20 points)
        analysis = self.optimizer.analyze_portfolio()
        positions = analysis.get('positions', [])

        replacement_score = 0
        if positions:
            # Find weakest position (lowest total score)
            weakest = min(positions, key=lambda x: x.get('total_score', 0))

            if candidate_sortino > weakest.get('sortino', 0):
                replacement_score += 10
            if candidate_metrics['period_return'] > 0.05:  # > 5% return
                replacement_score += 10
            weakest_symbol = weakest.get('symbol')
        else:
            weakest_symbol = None

        fit_score = sortino_score + diversification_score + growth_score + replacement_score

        return {
            'fit_score': fit_score,
            'sortino_component': sortino_score,
            'diversification_component': diversification_score,
            'growth_component': growth_score,
            'replacement_component': replacement_score,
            'estimated_correlation': avg_correlation,
            'weakest_position': weakest_symbol,
            'can_replace_weakest': replacement_score >= 15
        }

    def _estimate_correlation(self, symbol: str, current_assets: list) -> float:
        """Estimate correlation with existing portfolio (simplified)"""
        # Simplified correlation estimate based on sector and volatility
        # In production, would calculate actual correlation from price histories

        # Tech stocks typically have higher correlation
        tech_symbols = ['AAPL', 'MSFT', 'GOOGL', 'GOOG', 'NVDA', 'AMD', 'INTC', 'META', 'AMZN']

        is_tech = symbol in tech_symbols
        tech_count = sum(1 for a in current_assets if a['symbol'] in tech_symbols)

        if is_tech and tech_count > 0:
            base_correlation = 0.65  # Moderate-high correlation
        elif is_tech:
            base_correlation = 0.45  # Moderate correlation
        else:
            base_correlation = 0.35  # Lower correlation

        return base_correlation

    def _calculate_optimal_sizing(
        self,
        symbol: str,
        price: float,
        metrics: Dict,
        portfolio_value: float,
        current_assets: list
    ) -> Dict:
        """Determine optimal position size based on risk and portfolio balance"""

        analysis = self.optimizer.analyze_portfolio()
        positions = analysis.get('positions', [])
        weakest = min(positions, key=lambda x: x.get('total_score', 0)) if positions else None

        # Base sizing on volatility and portfolio size
        vol = metrics['volatility']
        sortino = metrics['sortino']

        # Risk-adjusted sizing
        if vol > 0.50:  # High volatility
            base_pct = 0.03  # 3%
            reasoning = "High volatility - conservative sizing"
        elif vol > 0.35:  # Medium-high volatility
            base_pct = 0.05  # 5%
            reasoning = "Medium-high volatility - moderate sizing"
        elif vol > 0.25:  # Medium volatility
            base_pct = 0.07  # 7%
            reasoning = "Medium volatility - standard sizing"
        else:  # Low volatility
            base_pct = 0.10  # 10%
            reasoning = "Low volatility - larger sizing"

        # Adjust for Sortino quality
        if sortino > 2.0:
            base_pct *= 1.2
            reasoning += " (increased for excellent Sortino)"
        elif sortino < 1.0:
            base_pct *= 0.7
            reasoning += " (reduced for low Sortino)"

        # Check if should replace weakest position
        action = 'ADD'
        replace_symbol = None

        if weakest and sortino > weakest.get('sortino', 0) * 1.3:
            # Replace weakest position
            weakest_value = weakest['quantity'] * weakest['current_price']
            dollar_amount = weakest_value
            action = 'REPLACE'
            replace_symbol = weakest['symbol']
            reasoning = f"Replace {weakest['symbol']} (weaker metrics)"
        else:
            # Add new position
            dollar_amount = portfolio_value * base_pct

        # Cap at 15% of portfolio
        max_position = portfolio_value * 0.15
        if dollar_amount > max_position:
            dollar_amount = max_position
            reasoning += " (capped at 15% max)"

        shares = dollar_amount / price
        pct_of_portfolio = (dollar_amount / portfolio_value) * 100

        return {
            'action': action,
            'dollar_amount': dollar_amount,
            'shares': shares,
            'percent_of_portfolio': pct_of_portfolio,
            'reasoning': reasoning,
            'replace_symbol': replace_symbol
        }

    def _project_impact(
        self,
        symbol: str,
        investment: float,
        metrics: Dict,
        portfolio_value: float,
        current_assets: list
    ) -> Dict:
        """Project impact on portfolio metrics"""

        # Get current portfolio Sortino using optimizer's calculation
        analysis = self.optimizer.analyze_portfolio()
        current_sortino = analysis.get('portfolio_sortino', 1.0)

        current_div = self.analytics.calculate_diversification_score()

        # Estimate new Sortino (weighted average)
        weight = investment / portfolio_value
        candidate_sortino = metrics['sortino']

        projected_sortino = current_sortino * (1 - weight) + candidate_sortino * weight
        sortino_change = projected_sortino - current_sortino

        # Estimate diversification change
        # Adding a new position generally improves diversification
        estimated_correlation = self._estimate_correlation(symbol, current_assets)

        if estimated_correlation < 0.5:
            div_change = 0.02  # Good diversification benefit
        elif estimated_correlation < 0.7:
            div_change = 0.01  # Moderate benefit
        else:
            div_change = 0.005  # Small benefit

        projected_div = current_div.get('diversification_score', 0) + div_change

        return {
            'projected_sortino': projected_sortino,
            'sortino_change': sortino_change,
            'projected_diversification': projected_div,
            'diversification_change': div_change,
            'estimated_correlation': estimated_correlation
        }

    def _assess_risk(
        self,
        symbol: str,
        metrics: Dict,
        sizing: Dict,
        current_assets: list
    ) -> Dict:
        """Assess risk factors"""

        vol = metrics['volatility']
        sortino = metrics['sortino']
        max_dd = abs(metrics['max_drawdown'])

        warnings = []

        # Determine risk level
        if vol > 0.50 or sortino < 1.0 or max_dd > 0.30:
            risk_level = "HIGH"
            warnings.append(f"High volatility ({vol*100:.0f}%) requires tight monitoring")
        elif vol > 0.35 or sortino < 1.5 or max_dd > 0.20:
            risk_level = "MEDIUM-HIGH"
            warnings.append("Above-average volatility - use trailing stops")
        elif vol > 0.25:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"

        # Set stop-loss based on volatility
        if vol > 0.50:
            stop_pct = 15.0
        elif vol > 0.35:
            stop_pct = 12.0
        elif vol > 0.25:
            stop_pct = 10.0
        else:
            stop_pct = 8.0

        # Correlation risk
        estimated_corr = self._estimate_correlation(symbol, current_assets)
        if estimated_corr > 0.7:
            correlation_risk = "HIGH - Similar to existing holdings"
            warnings.append(f"High correlation ({estimated_corr:.2f}) with portfolio - limited diversification benefit")
        elif estimated_corr > 0.5:
            correlation_risk = "MODERATE - Some overlap with portfolio"
        else:
            correlation_risk = "LOW - Good diversification potential"

        # Position size risk
        if sizing['percent_of_portfolio'] > 12:
            warnings.append(f"Large position size ({sizing['percent_of_portfolio']:.1f}%) - monitor concentration")

        # Calculate stop price
        # Assuming we're buying - stop is below entry
        entry_price = sizing['dollar_amount'] / sizing['shares']
        stop_loss_price = entry_price * (1 - stop_pct/100)

        return {
            'risk_level': risk_level,
            'stop_loss_pct': stop_pct,
            'stop_loss_price': stop_loss_price,
            'correlation_risk': correlation_risk,
            'warnings': warnings
        }

    def _generate_recommendation(
        self,
        symbol: str,
        price: float,
        metrics: Dict,
        fit: Dict,
        sizing: Dict,
        impact: Dict,
        risk: Dict
    ) -> Dict:
        """Generate final recommendation"""

        fit_score = fit['fit_score']
        sortino = metrics['sortino']

        # Determine action and priority
        if fit_score >= 60 and sortino >= 1.5:
            action = sizing['action']  # ADD or REPLACE
            priority = "HIGH"
            summary = f"{symbol} is an excellent fit for your portfolio. "
            if action == 'REPLACE':
                summary += f"Recommend replacing {sizing['replace_symbol']} to improve risk-adjusted returns."
            else:
                summary += f"Recommend adding a {sizing['percent_of_portfolio']:.1f}% position."
        elif fit_score >= 45 and sortino >= 1.2:
            action = "CONSIDER"
            priority = "MEDIUM"
            summary = f"{symbol} is a decent fit but not exceptional. Consider adding if you have available capital and want exposure to this sector."
        elif fit_score >= 30:
            action = "WATCH"
            priority = "LOW"
            summary = f"{symbol} shows some potential but fit score is moderate. Add to watchlist and re-evaluate in 1-2 weeks."
        else:
            action = "PASS"
            priority = "NONE"
            summary = f"{symbol} is not a good fit for your portfolio at this time. Low fit score and/or poor risk-adjusted returns."

        # Add impact summary
        if action in ['ADD', 'REPLACE', 'CONSIDER']:
            if impact['sortino_change'] > 0:
                summary += f" Expected to improve portfolio Sortino by {impact['sortino_change']:+.2f}."

            if risk['warnings']:
                summary += f" Note: {len(risk['warnings'])} risk factor(s) identified."

        return {
            'action': action,
            'priority': priority,
            'summary': summary,
            'fit_score': fit_score,
            'confidence': 'HIGH' if fit_score >= 60 else 'MEDIUM' if fit_score >= 45 else 'LOW'
        }


def main():
    """Command line interface"""
    if len(sys.argv) < 2:
        print("Usage: python evaluate_candidate.py SYMBOL [days]")
        print()
        print("Examples:")
        print("  python evaluate_candidate.py TSLA")
        print("  python evaluate_candidate.py AAPL 60")
        sys.exit(1)

    symbol = sys.argv[1].upper()
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 30

    evaluator = CandidateEvaluator()
    result = evaluator.evaluate_symbol(symbol, days)

    # Optionally save results
    output_file = f"candidate_eval_{symbol}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w') as f:
        json.dump(result, f, indent=2, default=str)

    print(f"Full evaluation saved to: {output_file}")


if __name__ == "__main__":
    main()
