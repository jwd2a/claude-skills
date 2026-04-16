#!/usr/bin/env python3
"""
Trailing Stop Management with Volatility-Based Dynamic Stops

Uses ATR (Average True Range) and historical volatility to set
intelligent stop levels that adapt to each stock's characteristics.
"""

import json
import os
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from portfolio import Portfolio
from prices import get_historical_prices


STOPS_FILE = os.path.join(os.path.dirname(__file__), "stops.json")
DEFAULT_ATR_MULTIPLIER = 2.0  # Stop at 2x ATR below peak
DEFAULT_ATR_PERIOD = 14  # 14-day ATR


class TrailingStopManager:
    def __init__(self):
        self.portfolio = Portfolio()
        self.stops = self.load_stops()

    def load_stops(self) -> Dict:
        """Load trailing stop data from file"""
        if os.path.exists(STOPS_FILE):
            try:
                with open(STOPS_FILE, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, KeyError):
                return {}
        return {}

    def save_stops(self) -> None:
        """Save trailing stop data to file"""
        with open(STOPS_FILE, 'w') as f:
            json.dump(self.stops, f, indent=2)

    def calculate_volatility_metrics(self, symbol: str, asset_type: str,
                                     days: int = 90) -> Dict:
        """
        Calculate volatility metrics for a symbol

        Returns:
            Dict with volatility, ATR, and recommended stop distance
        """
        hist_data = get_historical_prices(symbol, days, asset_type)

        if 'error' in hist_data or not hist_data.get('prices'):
            # Fallback to default volatility estimates
            return self._get_default_volatility(symbol)

        prices = hist_data['prices']

        if len(prices) < 20:
            return self._get_default_volatility(symbol)

        # Calculate historical volatility (annualized standard deviation)
        close_prices = []
        for price_point in prices:
            close_price = price_point.get('close', price_point.get('price'))
            if close_price:
                close_prices.append(close_price)

        if len(close_prices) < 20:
            return self._get_default_volatility(symbol)

        # Daily returns
        returns = []
        for i in range(1, len(close_prices)):
            daily_return = (close_prices[i] - close_prices[i-1]) / close_prices[i-1]
            returns.append(daily_return)

        returns_array = np.array(returns)
        daily_volatility = np.std(returns_array)
        annualized_volatility = daily_volatility * np.sqrt(252)

        # Calculate ATR (Average True Range)
        atr = self._calculate_atr(prices)

        # Determine stop distance based on volatility
        # More volatile = wider stop
        if annualized_volatility > 0.50:  # >50% annual vol
            stop_pct = 15.0
            category = "High Volatility"
        elif annualized_volatility > 0.30:  # 30-50% vol
            stop_pct = 12.0
            category = "Medium-High Volatility"
        elif annualized_volatility > 0.20:  # 20-30% vol
            stop_pct = 10.0
            category = "Medium Volatility"
        else:  # <20% vol
            stop_pct = 8.0
            category = "Low Volatility"

        return {
            'annualized_volatility': annualized_volatility,
            'daily_volatility': daily_volatility,
            'atr': atr,
            'atr_pct': (atr / close_prices[-1]) * 100 if close_prices[-1] > 0 else 0,
            'recommended_stop_pct': stop_pct,
            'volatility_category': category,
            'data_points': len(returns)
        }

    def _calculate_atr(self, prices: List[Dict], period: int = 14) -> float:
        """
        Calculate Average True Range (ATR)

        ATR measures volatility by looking at the range of price movement
        """
        if len(prices) < period + 1:
            return 0.0

        true_ranges = []

        for i in range(1, len(prices)):
            if 'high' in prices[i] and 'low' in prices[i] and 'close' in prices[i-1]:
                high = prices[i]['high']
                low = prices[i]['low']
                prev_close = prices[i-1]['close']

                # True Range = max of:
                # 1. Current High - Current Low
                # 2. |Current High - Previous Close|
                # 3. |Current Low - Previous Close|
                tr = max(
                    high - low,
                    abs(high - prev_close),
                    abs(low - prev_close)
                )
                true_ranges.append(tr)
            elif 'price' in prices[i]:
                # For crypto data without OHLC, use price changes
                curr_price = prices[i]['price']
                prev_price = prices[i-1]['price']
                tr = abs(curr_price - prev_price)
                true_ranges.append(tr)

        if len(true_ranges) < period:
            return 0.0

        # ATR is the moving average of true ranges
        atr = np.mean(true_ranges[-period:])
        return atr

    def _get_default_volatility(self, symbol: str) -> Dict:
        """
        Fallback volatility estimates when historical data unavailable
        """
        # Educated guesses based on typical stock characteristics
        default_volatility = {
            'NVDA': {'vol': 0.45, 'stop_pct': 12.0, 'category': 'Medium-High Volatility'},
            'RBLX': {'vol': 0.60, 'stop_pct': 15.0, 'category': 'High Volatility'},
            'BELFA': {'vol': 0.50, 'stop_pct': 13.0, 'category': 'High Volatility'},
            'AAPL': {'vol': 0.25, 'stop_pct': 10.0, 'category': 'Medium Volatility'},
            'MSFT': {'vol': 0.23, 'stop_pct': 9.0, 'category': 'Medium Volatility'},
            'SPY': {'vol': 0.18, 'stop_pct': 8.0, 'category': 'Low Volatility'},
            'AZO': {'vol': 0.28, 'stop_pct': 10.0, 'category': 'Medium Volatility'},
            'H': {'vol': 0.35, 'stop_pct': 11.0, 'category': 'Medium-High Volatility'},
            'WMT': {'vol': 0.20, 'stop_pct': 8.0, 'category': 'Low Volatility'},
        }

        defaults = default_volatility.get(symbol, {'vol': 0.30, 'stop_pct': 10.0, 'category': 'Medium Volatility'})

        return {
            'annualized_volatility': defaults['vol'],
            'daily_volatility': defaults['vol'] / np.sqrt(252),
            'atr': 0.0,
            'atr_pct': 0.0,
            'recommended_stop_pct': defaults['stop_pct'],
            'volatility_category': defaults['category'],
            'data_points': 0,
            'note': 'Using default estimates'
        }

    def initialize_stops(self, atr_multiplier: float = DEFAULT_ATR_MULTIPLIER) -> Dict:
        """
        Initialize trailing stops for all portfolio positions

        Args:
            atr_multiplier: Multiplier for ATR-based stops (2.0 = 2x ATR)

        Returns:
            Dictionary of initialized stops
        """
        assets = self.portfolio.list_assets()

        print(f"Initializing trailing stops for {len(assets)} positions...")
        print()

        for asset in assets:
            symbol = asset['symbol']
            current_price = asset['current_price']
            asset_type = asset['asset_type']

            # Calculate volatility metrics
            vol_metrics = self.calculate_volatility_metrics(symbol, asset_type)

            # Set stop based on volatility
            stop_pct = vol_metrics['recommended_stop_pct']
            stop_price = current_price * (1 - stop_pct / 100)

            # Initialize or update stop
            if symbol not in self.stops:
                self.stops[symbol] = {
                    'peak_price': current_price,
                    'peak_date': datetime.now().isoformat(),
                    'current_price': current_price,
                    'stop_pct': stop_pct,
                    'stop_price': stop_price,
                    'distance_to_stop_pct': stop_pct,
                    'distance_to_stop_dollar': current_price - stop_price,
                    'volatility_metrics': vol_metrics,
                    'last_updated': datetime.now().isoformat(),
                    'status': 'active'
                }
                print(f"✓ {symbol}: Set {stop_pct:.1f}% stop at ${stop_price:.2f} ({vol_metrics['volatility_category']})")
            else:
                # Update existing stop if price is at new peak
                if current_price > self.stops[symbol]['peak_price']:
                    self.stops[symbol]['peak_price'] = current_price
                    self.stops[symbol]['peak_date'] = datetime.now().isoformat()
                    self.stops[symbol]['stop_pct'] = stop_pct
                    self.stops[symbol]['stop_price'] = current_price * (1 - stop_pct / 100)
                    print(f"↑ {symbol}: New peak ${current_price:.2f}, stop raised to ${self.stops[symbol]['stop_price']:.2f}")

                self.stops[symbol]['current_price'] = current_price
                self.stops[symbol]['volatility_metrics'] = vol_metrics
                self.stops[symbol]['last_updated'] = datetime.now().isoformat()

        self.save_stops()
        return self.stops

    def update_stops(self) -> Dict:
        """
        Update trailing stops with current prices

        Returns:
            Dictionary with triggered stops and alerts
        """
        assets = self.portfolio.list_assets()

        triggered = []
        alerts = []
        updated = []

        for asset in assets:
            symbol = asset['symbol']
            current_price = asset['current_price']

            if symbol not in self.stops:
                # Initialize if missing
                continue

            stop_data = self.stops[symbol]
            peak_price = stop_data['peak_price']
            stop_price = stop_data['stop_price']
            stop_pct = stop_data['stop_pct']

            # Update current price
            self.stops[symbol]['current_price'] = current_price

            # Check for new peak
            if current_price > peak_price:
                self.stops[symbol]['peak_price'] = current_price
                self.stops[symbol]['peak_date'] = datetime.now().isoformat()
                self.stops[symbol]['stop_price'] = current_price * (1 - stop_pct / 100)
                updated.append({
                    'symbol': symbol,
                    'new_peak': current_price,
                    'new_stop': self.stops[symbol]['stop_price']
                })

            # Calculate distance to stop
            distance_pct = ((current_price - stop_price) / current_price) * 100
            distance_dollar = current_price - stop_price

            self.stops[symbol]['distance_to_stop_pct'] = distance_pct
            self.stops[symbol]['distance_to_stop_dollar'] = distance_dollar

            # Check if stop triggered
            if current_price <= stop_price:
                triggered.append({
                    'symbol': symbol,
                    'current_price': current_price,
                    'stop_price': stop_price,
                    'peak_price': peak_price,
                    'loss_from_peak_pct': ((current_price - peak_price) / peak_price) * 100
                })
                self.stops[symbol]['status'] = 'triggered'
            # Check if approaching stop (within 2%)
            elif distance_pct < 2.0:
                alerts.append({
                    'symbol': symbol,
                    'current_price': current_price,
                    'stop_price': stop_price,
                    'distance_pct': distance_pct,
                    'alert_level': 'critical'
                })
            # Check if approaching stop (within 5%)
            elif distance_pct < 5.0:
                alerts.append({
                    'symbol': symbol,
                    'current_price': current_price,
                    'stop_price': stop_price,
                    'distance_pct': distance_pct,
                    'alert_level': 'warning'
                })

            self.stops[symbol]['last_updated'] = datetime.now().isoformat()

        self.save_stops()

        return {
            'triggered': triggered,
            'alerts': alerts,
            'updated': updated,
            'timestamp': datetime.now().isoformat()
        }

    def get_stop_report(self) -> str:
        """
        Generate formatted report of all trailing stops
        """
        lines = []
        lines.append("=" * 100)
        lines.append("TRAILING STOP REPORT - VOLATILITY-BASED DYNAMIC STOPS")
        lines.append("=" * 100)
        lines.append("")

        if not self.stops:
            lines.append("No stops configured. Run 'initialize_stops()' first.")
            return "\n".join(lines)

        # Sort by distance to stop (closest first)
        sorted_stops = sorted(
            self.stops.items(),
            key=lambda x: x[1].get('distance_to_stop_pct', 100)
        )

        lines.append(f"{'Symbol':<8} {'Current':<10} {'Peak':<10} {'Stop':<10} {'Distance':<12} {'Stop %':<8} {'Volatility'}")
        lines.append("-" * 100)

        for symbol, stop_data in sorted_stops:
            current = stop_data['current_price']
            peak = stop_data['peak_price']
            stop_price = stop_data['stop_price']
            distance_pct = stop_data.get('distance_to_stop_pct', 0)
            stop_pct = stop_data['stop_pct']
            vol_cat = stop_data.get('volatility_metrics', {}).get('volatility_category', 'Unknown')
            status = stop_data.get('status', 'active')

            # Status indicator
            if status == 'triggered':
                indicator = "🔴 TRIGGERED"
            elif distance_pct < 2.0:
                indicator = "🟡 ALERT"
            elif distance_pct < 5.0:
                indicator = "⚠️  WARNING"
            else:
                indicator = "✓"

            lines.append(
                f"{symbol:<8} ${current:<9.2f} ${peak:<9.2f} ${stop_price:<9.2f} "
                f"{distance_pct:>6.2f}%      {stop_pct:>5.1f}%   {vol_cat:<20} {indicator}"
            )

        lines.append("")
        lines.append("=" * 100)
        lines.append("VOLATILITY CATEGORIES:")
        lines.append("-" * 100)

        # Group by volatility
        volatility_groups = {}
        for symbol, stop_data in self.stops.items():
            vol_cat = stop_data.get('volatility_metrics', {}).get('volatility_category', 'Unknown')
            if vol_cat not in volatility_groups:
                volatility_groups[vol_cat] = []
            volatility_groups[vol_cat].append({
                'symbol': symbol,
                'stop_pct': stop_data['stop_pct'],
                'vol': stop_data.get('volatility_metrics', {}).get('annualized_volatility', 0)
            })

        for vol_cat in sorted(volatility_groups.keys()):
            stocks = volatility_groups[vol_cat]
            lines.append(f"\n{vol_cat}:")
            for stock in sorted(stocks, key=lambda x: x['symbol']):
                lines.append(f"  {stock['symbol']}: {stock['stop_pct']:.1f}% stop (Vol: {stock['vol']*100:.1f}%)")

        lines.append("")
        lines.append("=" * 100)
        lines.append("LEGEND:")
        lines.append("  ✓ = Healthy distance from stop")
        lines.append("  ⚠️  = Within 5% of stop")
        lines.append("  🟡 = Within 2% of stop (CRITICAL)")
        lines.append("  🔴 = Stop triggered - Consider selling")
        lines.append("")
        lines.append("Stop % = Percentage below peak where stop is set (based on volatility)")
        lines.append("Distance = Current distance from stop level")
        lines.append("")
        lines.append("=" * 100)

        return "\n".join(lines)


def main():
    """Command line interface"""
    import sys

    manager = TrailingStopManager()

    if len(sys.argv) < 2:
        print("Usage: python stops.py [initialize|update|report|alerts]")
        sys.exit(1)

    command = sys.argv[1].lower()

    if command == "initialize":
        manager.initialize_stops()
        print("\n" + manager.get_stop_report())

    elif command == "update":
        result = manager.update_stops()

        print("\n" + manager.get_stop_report())

        if result['triggered']:
            print("\n🔴 STOPS TRIGGERED:")
            print("-" * 60)
            for t in result['triggered']:
                print(f"{t['symbol']}: ${t['current_price']:.2f} hit stop ${t['stop_price']:.2f}")
                print(f"  Loss from peak: {t['loss_from_peak_pct']:.2f}%")

        if result['alerts']:
            print("\n⚠️  STOP ALERTS:")
            print("-" * 60)
            for a in result['alerts']:
                level = "CRITICAL" if a['alert_level'] == 'critical' else "WARNING"
                print(f"{a['symbol']}: {a['distance_pct']:.2f}% from stop ({level})")

    elif command == "report":
        print(manager.get_stop_report())

    elif command == "alerts":
        result = manager.update_stops()

        if result['triggered'] or result['alerts']:
            if result['triggered']:
                print("🔴 TRIGGERED STOPS:")
                for t in result['triggered']:
                    print(f"  {t['symbol']}: Stop triggered at ${t['stop_price']:.2f}")

            if result['alerts']:
                print("\n⚠️  ALERTS:")
                for a in result['alerts']:
                    print(f"  {a['symbol']}: {a['distance_pct']:.2f}% from stop")
        else:
            print("✓ No alerts - All positions healthy")

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
