#!/usr/bin/env python3
"""
Portfolio Reporting Module
Generate comprehensive reports and export portfolio data
"""

import json
import csv
import os
from datetime import datetime
from typing import Dict, List, Optional
from portfolio import Portfolio
from analytics import PortfolioAnalytics


class PortfolioReporter:
    def __init__(self):
        self.portfolio = Portfolio()
        self.analytics = PortfolioAnalytics()

    def generate_summary_report(self) -> str:
        """
        Generate a comprehensive portfolio summary report

        Returns:
            Formatted text report with all key metrics
        """
        assets = self.portfolio.list_assets()

        if not assets:
            return "Portfolio is empty. Add assets to generate a report."

        # Get returns data
        returns_data = self.analytics.calculate_returns()

        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("PORTFOLIO SUMMARY REPORT")
        report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("=" * 80)
        report_lines.append("")

        # Portfolio Overview
        summary = returns_data['portfolio_summary']
        report_lines.append("PORTFOLIO OVERVIEW")
        report_lines.append("-" * 80)
        report_lines.append(f"Total Cost Basis:      ${summary['total_cost']:,.2f}")
        report_lines.append(f"Current Value:         ${summary['total_value']:,.2f}")
        report_lines.append(f"Total Gain/Loss:       ${summary['total_gain_loss']:,.2f}")
        report_lines.append(f"Total Return:          {summary['total_return_pct']:.2f}%")
        report_lines.append(f"Number of Assets:      {len(assets)}")
        report_lines.append("")

        # Asset Allocation
        report_lines.append("ASSET ALLOCATION")
        report_lines.append("-" * 80)

        asset_types = {}
        for asset_data in returns_data['assets']:
            asset_type = asset_data['asset_type']
            if asset_type not in asset_types:
                asset_types[asset_type] = {'value': 0, 'cost': 0}
            asset_types[asset_type]['value'] += asset_data['current_value']
            asset_types[asset_type]['cost'] += asset_data['cost_basis']

        for asset_type, values in asset_types.items():
            allocation_pct = (values['value'] / summary['total_value'] * 100) if summary['total_value'] > 0 else 0
            report_lines.append(f"{asset_type.upper():<15} ${values['value']:>12,.2f}  ({allocation_pct:>6.2f}%)")

        report_lines.append("")

        # Individual Holdings
        report_lines.append("INDIVIDUAL HOLDINGS")
        report_lines.append("-" * 80)
        report_lines.append(f"{'Symbol':<10} {'Type':<10} {'Quantity':<12} {'Cost':<12} {'Current':<12} {'Gain/Loss':<15} {'Return':<10}")
        report_lines.append("-" * 80)

        # Sort by value
        sorted_assets = sorted(returns_data['assets'], key=lambda x: x['current_value'], reverse=True)

        for asset_data in sorted_assets:
            symbol = asset_data['symbol']
            asset_type = asset_data['asset_type']
            quantity = asset_data['quantity']
            cost = asset_data['cost_basis']
            value = asset_data['current_value']
            gain_loss = asset_data['gain_loss']
            return_pct = asset_data['return_pct']

            gain_loss_str = f"${gain_loss:,.2f}"
            if gain_loss >= 0:
                gain_loss_str = "+" + gain_loss_str

            report_lines.append(
                f"{symbol:<10} {asset_type:<10} {quantity:<12.4f} "
                f"${cost:<11,.2f} ${value:<11,.2f} {gain_loss_str:<15} {return_pct:>6.2f}%"
            )

        report_lines.append("=" * 80)

        return "\n".join(report_lines)

    def generate_allocation_report(self) -> Dict:
        """
        Generate detailed asset allocation breakdown

        Returns:
            Dictionary with allocation data by type and by asset
        """
        assets = self.portfolio.list_assets()

        if not assets:
            return {'error': 'No assets in portfolio'}

        total_value = self.portfolio.get_total_value()

        # Allocation by type
        by_type = {}
        for asset in assets:
            asset_type = asset['asset_type']
            value = asset['quantity'] * asset['current_price']

            if asset_type not in by_type:
                by_type[asset_type] = {
                    'total_value': 0,
                    'percentage': 0,
                    'assets': []
                }

            by_type[asset_type]['total_value'] += value
            by_type[asset_type]['assets'].append(asset['symbol'])

        # Calculate percentages
        for asset_type in by_type:
            by_type[asset_type]['percentage'] = (by_type[asset_type]['total_value'] / total_value * 100) if total_value > 0 else 0

        # Allocation by individual asset
        by_asset = []
        for asset in assets:
            value = asset['quantity'] * asset['current_price']
            percentage = (value / total_value * 100) if total_value > 0 else 0

            by_asset.append({
                'symbol': asset['symbol'],
                'asset_type': asset['asset_type'],
                'value': value,
                'percentage': percentage
            })

        # Sort by value
        by_asset = sorted(by_asset, key=lambda x: x['value'], reverse=True)

        return {
            'total_portfolio_value': total_value,
            'allocation_by_type': by_type,
            'allocation_by_asset': by_asset,
            'timestamp': datetime.now().isoformat()
        }

    def generate_performance_report(self, days: int = 365) -> Dict:
        """
        Generate detailed performance analysis

        Args:
            days: Number of days for analysis

        Returns:
            Dictionary with comprehensive performance metrics
        """
        returns = self.analytics.calculate_returns()
        growth = self.analytics.calculate_growth_metrics(days)
        sortino = self.analytics.calculate_sortino_ratio(days=min(days, 252))

        return {
            'returns': returns,
            'growth_metrics': growth,
            'sortino_ratios': sortino,
            'period_days': days,
            'timestamp': datetime.now().isoformat()
        }

    def generate_risk_report(self, days: int = 90) -> Dict:
        """
        Generate risk analysis report

        Args:
            days: Number of days for analysis

        Returns:
            Dictionary with risk metrics
        """
        correlation = self.analytics.calculate_correlation_matrix(days)
        beta = self.analytics.calculate_portfolio_beta(days=min(days, 252))
        growth = self.analytics.calculate_growth_metrics(days)

        # Extract volatility and max drawdown
        risk_metrics = []
        if 'assets' in growth:
            for asset_data in growth['assets']:
                if 'error' not in asset_data:
                    risk_metrics.append({
                        'symbol': asset_data['symbol'],
                        'volatility': asset_data.get('volatility', 0),
                        'max_drawdown': asset_data.get('max_drawdown', 0),
                        'sharpe_ratio': asset_data.get('sharpe_ratio', 0)
                    })

        return {
            'risk_metrics': risk_metrics,
            'correlation_matrix': correlation,
            'beta_analysis': beta,
            'period_days': days,
            'timestamp': datetime.now().isoformat()
        }

    def export_to_csv(self, filename: Optional[str] = None) -> str:
        """
        Export portfolio data to CSV file

        Args:
            filename: Output filename (default: portfolio_YYYY-MM-DD.csv)

        Returns:
            Path to exported file
        """
        if filename is None:
            filename = f"portfolio_{datetime.now().strftime('%Y-%m-%d')}.csv"

        filepath = os.path.join(os.path.dirname(__file__), filename)

        returns_data = self.analytics.calculate_returns()

        if 'error' in returns_data:
            return f"Error: {returns_data['error']}"

        with open(filepath, 'w', newline='') as csvfile:
            fieldnames = [
                'Symbol', 'Asset Type', 'Quantity', 'Purchase Price',
                'Current Price', 'Cost Basis', 'Current Value',
                'Gain/Loss', 'Return %'
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()
            for asset_data in returns_data['assets']:
                writer.writerow({
                    'Symbol': asset_data['symbol'],
                    'Asset Type': asset_data['asset_type'],
                    'Quantity': asset_data['quantity'],
                    'Purchase Price': f"${asset_data['purchase_price']:.2f}",
                    'Current Price': f"${asset_data['current_price']:.2f}",
                    'Cost Basis': f"${asset_data['cost_basis']:.2f}",
                    'Current Value': f"${asset_data['current_value']:.2f}",
                    'Gain/Loss': f"${asset_data['gain_loss']:.2f}",
                    'Return %': f"{asset_data['return_pct']:.2f}%"
                })

            # Add summary row
            summary = returns_data['portfolio_summary']
            writer.writerow({})
            writer.writerow({
                'Symbol': 'TOTAL',
                'Asset Type': '',
                'Quantity': '',
                'Purchase Price': '',
                'Current Price': '',
                'Cost Basis': f"${summary['total_cost']:.2f}",
                'Current Value': f"${summary['total_value']:.2f}",
                'Gain/Loss': f"${summary['total_gain_loss']:.2f}",
                'Return %': f"{summary['total_return_pct']:.2f}%"
            })

        return filepath

    def export_to_json(self, filename: Optional[str] = None,
                      include_analytics: bool = True) -> str:
        """
        Export comprehensive portfolio data to JSON

        Args:
            filename: Output filename (default: portfolio_report_YYYY-MM-DD.json)
            include_analytics: Whether to include analytics data

        Returns:
            Path to exported file
        """
        if filename is None:
            filename = f"portfolio_report_{datetime.now().strftime('%Y-%m-%d')}.json"

        filepath = os.path.join(os.path.dirname(__file__), filename)

        data = {
            'export_date': datetime.now().isoformat(),
            'portfolio': {
                'assets': self.portfolio.list_assets(),
                'total_value': self.portfolio.get_total_value(),
                'total_cost': self.portfolio.get_total_cost()
            }
        }

        if include_analytics:
            data['analytics'] = {
                'returns': self.analytics.calculate_returns(),
                'allocation': self.generate_allocation_report()
            }

            # Try to get growth metrics (may fail for new portfolio)
            try:
                data['analytics']['growth_metrics'] = self.analytics.calculate_growth_metrics(days=90)
            except:
                pass

        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)

        return filepath

    def print_quick_summary(self) -> str:
        """
        Generate a quick one-line portfolio summary

        Returns:
            Brief summary string
        """
        returns_data = self.analytics.calculate_returns()

        if 'error' in returns_data:
            return "Portfolio is empty"

        summary = returns_data['portfolio_summary']
        gain_loss_indicator = "▲" if summary['total_gain_loss'] >= 0 else "▼"

        return (f"Portfolio: ${summary['total_value']:,.2f} | "
                f"Cost: ${summary['total_cost']:,.2f} | "
                f"{gain_loss_indicator} ${abs(summary['total_gain_loss']):,.2f} "
                f"({summary['total_return_pct']:.2f}%) | "
                f"{len(returns_data['assets'])} assets")


def main():
    """Command line interface for testing"""
    import sys

    reporter = PortfolioReporter()

    if len(sys.argv) < 2:
        print("Usage: python reports.py [summary|allocation|performance|risk|csv|json|quick]")
        sys.exit(1)

    command = sys.argv[1].lower()

    if command == "summary":
        print(reporter.generate_summary_report())

    elif command == "allocation":
        result = reporter.generate_allocation_report()
        print(json.dumps(result, indent=2))

    elif command == "performance":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 365
        result = reporter.generate_performance_report(days)
        print(json.dumps(result, indent=2))

    elif command == "risk":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 90
        result = reporter.generate_risk_report(days)
        print(json.dumps(result, indent=2))

    elif command == "csv":
        filename = sys.argv[2] if len(sys.argv) > 2 else None
        filepath = reporter.export_to_csv(filename)
        print(f"Exported to: {filepath}")

    elif command == "json":
        filename = sys.argv[2] if len(sys.argv) > 2 else None
        filepath = reporter.export_to_json(filename)
        print(f"Exported to: {filepath}")

    elif command == "quick":
        print(reporter.print_quick_summary())

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
