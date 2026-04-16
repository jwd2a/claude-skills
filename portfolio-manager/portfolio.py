#!/usr/bin/env python3
"""
Portfolio Management Core
Handles adding, removing, and managing portfolio assets
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional

PORTFOLIO_FILE = os.path.join(os.path.dirname(__file__), "portfolio.json")


class Portfolio:
    def __init__(self):
        self.assets = {}
        self.load_portfolio()

    def add_asset(self, symbol: str, quantity: float, purchase_price: float,
                  asset_type: str = "stock", purchase_date: Optional[str] = None) -> Dict:
        """
        Add an asset to the portfolio

        Args:
            symbol: Ticker symbol (e.g., AAPL, BTC)
            quantity: Number of shares/coins
            purchase_price: Price paid per unit
            asset_type: Type of asset (stock, crypto, etf, bond)
            purchase_date: Date of purchase (YYYY-MM-DD), defaults to today

        Returns:
            Dictionary with asset details
        """
        symbol = symbol.upper()

        if purchase_date is None:
            purchase_date = datetime.now().strftime("%Y-%m-%d")

        if symbol in self.assets:
            # Update existing position (average cost)
            existing = self.assets[symbol]
            total_quantity = existing['quantity'] + quantity
            total_cost = (existing['quantity'] * existing['purchase_price'] +
                         quantity * purchase_price)
            avg_price = total_cost / total_quantity

            self.assets[symbol].update({
                'quantity': total_quantity,
                'purchase_price': avg_price,
                'last_updated': datetime.now().isoformat()
            })
        else:
            # Add new position
            self.assets[symbol] = {
                'symbol': symbol,
                'quantity': quantity,
                'purchase_price': purchase_price,
                'asset_type': asset_type.lower(),
                'purchase_date': purchase_date,
                'current_price': purchase_price,  # Will be updated by prices.py
                'added_date': datetime.now().isoformat(),
                'last_updated': datetime.now().isoformat()
            }

        self.save_portfolio()
        return self.assets[symbol]

    def remove_asset(self, symbol: str, quantity: Optional[float] = None) -> Dict:
        """
        Remove an asset from the portfolio

        Args:
            symbol: Ticker symbol
            quantity: Amount to remove (None = remove all)

        Returns:
            Dictionary with removal details
        """
        symbol = symbol.upper()

        if symbol not in self.assets:
            return {'error': f'Asset {symbol} not found in portfolio'}

        if quantity is None:
            # Remove entire position
            removed = self.assets.pop(symbol)
            self.save_portfolio()
            return {'status': 'removed', 'asset': removed}
        else:
            # Reduce position
            if quantity >= self.assets[symbol]['quantity']:
                removed = self.assets.pop(symbol)
                self.save_portfolio()
                return {'status': 'removed_all', 'asset': removed}
            else:
                self.assets[symbol]['quantity'] -= quantity
                self.assets[symbol]['last_updated'] = datetime.now().isoformat()
                self.save_portfolio()
                return {'status': 'reduced', 'asset': self.assets[symbol],
                       'removed_quantity': quantity}

    def list_assets(self) -> List[Dict]:
        """
        Get list of all portfolio assets

        Returns:
            List of asset dictionaries
        """
        return list(self.assets.values())

    def get_asset(self, symbol: str) -> Optional[Dict]:
        """
        Get details for a specific asset

        Args:
            symbol: Ticker symbol

        Returns:
            Asset dictionary or None
        """
        return self.assets.get(symbol.upper())

    def update_asset_price(self, symbol: str, current_price: float) -> None:
        """
        Update the current price of an asset

        Args:
            symbol: Ticker symbol
            current_price: Current market price
        """
        symbol = symbol.upper()
        if symbol in self.assets:
            self.assets[symbol]['current_price'] = current_price
            self.assets[symbol]['last_updated'] = datetime.now().isoformat()

    def get_total_value(self) -> float:
        """
        Calculate total portfolio value at current prices

        Returns:
            Total portfolio value in USD
        """
        total = 0.0
        for asset in self.assets.values():
            total += asset['quantity'] * asset['current_price']
        return total

    def get_total_cost(self) -> float:
        """
        Calculate total cost basis of portfolio

        Returns:
            Total amount invested in USD
        """
        total = 0.0
        for asset in self.assets.values():
            total += asset['quantity'] * asset['purchase_price']
        return total

    def save_portfolio(self) -> None:
        """Save portfolio to JSON file"""
        data = {
            'assets': self.assets,
            'last_saved': datetime.now().isoformat()
        }
        with open(PORTFOLIO_FILE, 'w') as f:
            json.dump(data, f, indent=2)

    def load_portfolio(self) -> None:
        """Load portfolio from JSON file"""
        if os.path.exists(PORTFOLIO_FILE):
            try:
                with open(PORTFOLIO_FILE, 'r') as f:
                    data = json.load(f)
                    self.assets = data.get('assets', {})
            except (json.JSONDecodeError, KeyError):
                self.assets = {}
        else:
            self.assets = {}


def main():
    """Command line interface for testing"""
    import sys

    portfolio = Portfolio()

    if len(sys.argv) < 2:
        print("Usage: python portfolio.py [add|remove|list]")
        sys.exit(1)

    command = sys.argv[1].lower()

    if command == "add":
        if len(sys.argv) < 5:
            print("Usage: python portfolio.py add SYMBOL QUANTITY PRICE [TYPE]")
            sys.exit(1)
        symbol = sys.argv[2]
        quantity = float(sys.argv[3])
        price = float(sys.argv[4])
        asset_type = sys.argv[5] if len(sys.argv) > 5 else "stock"
        result = portfolio.add_asset(symbol, quantity, price, asset_type)
        print(f"Added: {json.dumps(result, indent=2)}")

    elif command == "remove":
        if len(sys.argv) < 3:
            print("Usage: python portfolio.py remove SYMBOL [QUANTITY]")
            sys.exit(1)
        symbol = sys.argv[2]
        quantity = float(sys.argv[3]) if len(sys.argv) > 3 else None
        result = portfolio.remove_asset(symbol, quantity)
        print(f"Removed: {json.dumps(result, indent=2)}")

    elif command == "list":
        assets = portfolio.list_assets()
        print(json.dumps(assets, indent=2))
        print(f"\nTotal Value: ${portfolio.get_total_value():,.2f}")
        print(f"Total Cost: ${portfolio.get_total_cost():,.2f}")

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
