# Portfolio Manager - Claude Code Skill

A comprehensive portfolio management skill for Claude Code that helps you track and analyze your investment and cryptocurrency portfolios.

## Features

- **Portfolio Management**: Add, remove, and track assets (stocks, ETFs, cryptocurrencies)
- **Live Price Fetching**: Get real-time prices from Yahoo Finance and CoinGecko
- **Volatility-Based Trailing Stops**: Dynamic stop-loss management based on historical volatility
  - Automatic ATR (Average True Range) calculation
  - Adaptive stops: 8% for stable stocks, 15% for volatile stocks
  - Real-time stop alerts and triggers
- **Growth Optimization Engine**: AI-powered portfolio optimization
  - Multi-factor position scoring (Sortino, returns, stop distance, diversification)
  - Automatic rebalancing recommendations
  - Risk-adjusted growth targeting
- **Advanced Analytics**:
  - Calculate returns, profit/loss, and percentage gains
  - Sortino ratio (downside risk measurement)
  - Correlation matrix between assets
  - Growth metrics (CAGR, volatility, Sharpe ratio, max drawdown)
  - Portfolio beta vs market benchmarks
- **Comprehensive Reports**: Generate summary, allocation, performance, and risk reports
- **Export Capabilities**: Export portfolio data to CSV and JSON

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. The skill comes pre-configured with a Finnhub API key for stock data. If you need to use your own key, you can update the `FINNHUB_API_KEY` variable in `prices.py`.

Note: The skill uses Finnhub for stock data (with automatic Yahoo Finance fallback) and CoinGecko for cryptocurrency data.

## Usage

### With Claude Code

Once installed, invoke the skill in Claude Code:

```
/finance
```

Then interact naturally:
- "Add 10 shares of AAPL at $150"
- "Show me my portfolio"
- "Calculate my returns"
- "Generate a correlation matrix"
- "What's my Sortino ratio?"
- "Export my portfolio to CSV"

### Command Line Usage

Each script can be run independently:

```bash
# Portfolio operations
python portfolio.py add AAPL 10 150.00 stock
python portfolio.py remove AAPL 5
python portfolio.py list

# Price updates
python prices.py stock AAPL
python prices.py crypto BTC
python prices.py update

# Analytics
python analytics.py returns
python analytics.py sortino 252
python analytics.py correlation 90
python analytics.py growth 365
python analytics.py beta SPY 252

# Trailing Stops (NEW!)
python stops.py initialize    # Set up volatility-based stops
python stops.py update        # Update stops with current prices
python stops.py report        # Show all stop levels
python stops.py alerts        # Check for stop alerts

# Growth Optimization (NEW!)
python optimizer.py analyze      # Analyze portfolio scores
python optimizer.py recommend    # Get rebalancing recommendations
python optimizer.py full         # Full analysis + recommendations

# Reports
python reports.py summary
python reports.py allocation
python reports.py performance 365
python reports.py risk 90
python reports.py csv
python reports.py json
python reports.py quick
```

## Script Overview

### portfolio.py
Core portfolio operations for managing assets.

**Key Functions**:
- `add_asset(symbol, quantity, purchase_price, asset_type)` - Add or update position
- `remove_asset(symbol, quantity)` - Remove position (partial or full)
- `list_assets()` - List all holdings
- `get_total_value()` - Get portfolio value
- `get_total_cost()` - Get cost basis

### prices.py
Fetch live and historical prices from free APIs.

**Key Functions**:
- `get_stock_price(symbol)` - Current stock price (Yahoo Finance/Alpha Vantage)
- `get_crypto_price(symbol)` - Current crypto price (CoinGecko)
- `get_historical_prices(symbol, days, asset_type)` - Historical price data
- `update_all_prices()` - Update all portfolio positions

**Data Sources**:
- Stocks: Finnhub (primary), Yahoo Finance (fallback)
- Crypto: CoinGecko (no API key required)

### analytics.py
Advanced financial metrics and risk analysis.

**Key Functions**:
- `calculate_returns()` - Profit/loss and percentage returns
- `calculate_sortino_ratio()` - Downside risk-adjusted return
- `calculate_correlation_matrix()` - Asset correlation analysis
- `calculate_growth_metrics()` - CAGR, volatility, Sharpe ratio, max drawdown
- `calculate_portfolio_beta()` - Beta vs benchmark (default: SPY)

**Metrics Explained**:
- **Sortino Ratio**: Measures excess return per unit of downside risk. Higher is better. >2 is excellent, >1 is good, <0 is poor.
- **Sharpe Ratio**: Risk-adjusted return. >1 is good, >2 is very good, >3 is excellent.
- **Beta**: Volatility vs market. 1.0 = market volatility, >1.0 = more volatile, <1.0 = less volatile.
- **Max Drawdown**: Largest peak-to-trough decline. Indicates worst-case scenario.
- **CAGR**: Compound Annual Growth Rate. Smoothed average annual return.

### stops.py (NEW!)
Volatility-based trailing stop management with dynamic risk adaptation.

**Key Features**:
- Calculates historical volatility (annualized standard deviation)
- Computes ATR (Average True Range) for each position
- Sets adaptive stops: 8% (low vol) to 15% (high vol)
- Automatically raises stops as prices make new peaks
- Provides alerts when positions approach stop levels

**Key Functions**:
- `initialize_stops()` - Set up stops for all positions
- `update_stops()` - Update with current prices, check triggers
- `calculate_volatility_metrics()` - Get volatility, ATR, recommended stop
- `get_stop_report()` - Generate formatted stop report

**Stop Categories**:
- Low Volatility (<20%): 8% stop (e.g., SPY, WMT)
- Medium (20-30%): 10% stop (e.g., AAPL, MSFT)
- Medium-High (30-50%): 12% stop (e.g., NVDA, H)
- High (>50%): 15% stop (e.g., RBLX, BELFA)

### optimizer.py (NEW!)
AI-powered growth optimization engine for risk-adjusted portfolio management.

**Key Features**:
- Multi-factor position scoring (0-100 scale)
- Identifies overweight/underweight positions
- Generates specific rebalancing recommendations
- Considers Sortino ratios, correlations, and stop distances

**Scoring Factors** (weighted):
- Sortino ratio (40%) - Risk-adjusted returns
- Current return (20%) - Performance
- Stop distance (20%) - Risk proximity
- Diversification (20%) - Low correlation bonus

**Key Functions**:
- `calculate_position_score()` - Score individual position
- `analyze_portfolio()` - Comprehensive portfolio analysis
- `generate_recommendations()` - Get rebalancing trades
- `print_analysis_report()` - Formatted analysis
- `print_recommendations_report()` - Actionable trades

**Optimization Rules**:
- TRIM: Sortino < 1.2 or position > 25%
- INCREASE: Sortino > 1.8 and position < 15%
- SELL: Within 2% of stop loss

### reports.py
Generate comprehensive reports and export data.

**Key Functions**:
- `generate_summary_report()` - Comprehensive text report
- `generate_allocation_report()` - Asset allocation breakdown
- `generate_performance_report()` - Detailed performance analysis
- `generate_risk_report()` - Risk metrics compilation
- `export_to_csv()` - Export to CSV file
- `export_to_json()` - Export to JSON file
- `print_quick_summary()` - One-line summary

## Data Storage

- **portfolio.json**: Stores your portfolio holdings and positions
- **price_cache.json**: Caches price data (5-minute expiry) to minimize API calls
- **stops.json**: Stores trailing stop data for all positions
- **optimization_log.json**: History of optimization runs (future feature)
- **rebalancing_history.json**: Trade execution history (future feature)

All files are created automatically in the skill directory and are git-ignored.

## Daily Workflow

### Morning Routine (5 minutes)
```bash
cd /path/to/finance/skill

# 1. Update all prices
python prices.py update

# 2. Update trailing stops
python stops.py update

# 3. Check for alerts
python stops.py alerts
```

### Weekly Review (15 minutes)
```bash
# 1. Generate portfolio summary
python reports.py summary

# 2. Run optimization analysis
python optimizer.py full

# 3. Review recommendations and execute trades
```

### Monthly Deep Dive (30 minutes)
```bash
# 1. Full performance report
python reports.py performance 90

# 2. Risk analysis
python reports.py risk 90

# 3. Correlation check
python analytics.py correlation 90

# 4. Export for records
python reports.py csv
python reports.py json
```

## Supported Asset Types

- `stock` - Individual stocks (AAPL, MSFT, GOOGL, etc.)
- `etf` - Exchange-traded funds (SPY, QQQ, VTI, etc.)
- `crypto` - Cryptocurrencies (BTC, ETH, SOL, etc.)
- `bond` - Bonds and fixed income

## Examples

### Building a Portfolio

```python
# Add stocks
portfolio.add_asset("AAPL", 10, 150.00, "stock")
portfolio.add_asset("MSFT", 5, 300.00, "stock")

# Add crypto
portfolio.add_asset("BTC", 0.5, 45000.00, "crypto")
portfolio.add_asset("ETH", 2.0, 2500.00, "crypto")

# Add ETFs
portfolio.add_asset("SPY", 20, 450.00, "etf")
```

### Setting Up Growth Optimization

```python
# 1. Initialize trailing stops
stops = TrailingStopManager()
stops.initialize_stops()

# 2. View stop report
print(stops.get_stop_report())

# 3. Run optimization
optimizer = GrowthOptimizer()
analysis = optimizer.analyze_portfolio()
recommendations = optimizer.generate_recommendations()

# 4. Print recommendations
print(optimizer.print_recommendations_report())
```

### Analyzing Performance

```python
# Get current returns
analytics = PortfolioAnalytics()
returns = analytics.calculate_returns()

# Calculate risk metrics
sortino = analytics.calculate_sortino_ratio(days=252)
growth = analytics.calculate_growth_metrics(days=365)

# Check correlations
correlation = analytics.calculate_correlation_matrix(days=90)
```

### Daily Stop Management

```python
# Update stops with current prices
stops = TrailingStopManager()
result = stops.update_stops()

# Check for triggered stops
if result['triggered']:
    print("⚠️ Stops triggered:")
    for stop in result['triggered']:
        print(f"  {stop['symbol']}: Sell at ${stop['stop_price']:.2f}")

# Check for alerts
if result['alerts']:
    print("⚠️ Approaching stops:")
    for alert in result['alerts']:
        print(f"  {alert['symbol']}: {alert['distance_pct']:.1f}% from stop")
```

### Generating Reports

```python
reporter = PortfolioReporter()

# Print summary to console
print(reporter.generate_summary_report())

# Export to files
reporter.export_to_csv("my_portfolio.csv")
reporter.export_to_json("my_portfolio.json")
```

## API Rate Limits

- **Finnhub**: 60 calls/minute on free tier (cache minimizes usage)
- **Yahoo Finance**: No official limits (used as fallback)
- **CoinGecko**: 10-30 calls/minute on free tier

The built-in 5-minute cache minimizes API calls automatically.

## Troubleshooting

**"Could not fetch price data"**
- Check your internet connection
- Verify the ticker symbol is correct
- Some assets may not be available on free APIs
- API may be temporarily unavailable

**"Insufficient historical data"**
- Try a shorter time period
- Some newly listed assets have limited history
- Check if the asset is still trading

**"Error calculating metrics"**
- Ensure portfolio has at least 2 assets (for correlation)
- Update prices before calculating metrics
- Check that assets have sufficient historical data

## Contributing

This is a Claude Code skill. To modify:

1. Edit the Python scripts directly
2. Update `skill.md` to reflect changes
3. Test with `python <script>.py` command line interface
4. Use with Claude Code by invoking `/finance`

## License

MIT License - feel free to modify and extend for your needs.

## Disclaimer

This tool is for informational purposes only. It does not constitute financial advice. Always do your own research and consult with a qualified financial advisor before making investment decisions.

Price data is provided by third-party APIs and may not be 100% accurate or real-time. Always verify prices before making trades.
