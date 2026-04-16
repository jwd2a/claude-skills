# Portfolio Growth Optimization - Quick Start Guide

## 🚀 New Features

Your portfolio skill now includes **volatility-based trailing stops** and **AI-powered growth optimization**!

## Daily Workflow (5 minutes)

```bash
cd /Users/justin/.claude/skills/finance

# Update prices and check stops
python prices.py update
python stops.py update
python stops.py alerts
```

## Weekly Analysis (10 minutes)

```bash
# Get full optimization report
python optimizer.py full
```

This will show:
- Position scores (0-100)
- Specific rebalancing recommendations
- Expected impact on portfolio metrics

## What Changed?

### 1. Volatility-Based Stops (`stops.py`)

**Automatically sets intelligent stop-losses based on each stock's volatility:**

- **RBLX** (60% volatility) → 15% stop
- **NVDA** (45% volatility) → 12% stop  
- **AAPL** (25% volatility) → 10% stop
- **SPY** (18% volatility) → 8% stop

**Commands:**
```bash
python stops.py initialize   # First time setup
python stops.py update       # Daily price updates
python stops.py report       # View all stops
python stops.py alerts       # Check warnings
```

### 2. Growth Optimizer (`optimizer.py`)

**Scores each position and recommends trades:**

Scoring factors (0-100):
- Sortino ratio (40%) - Risk-adjusted returns
- Current return (20%) - Performance
- Stop distance (20%) - Risk proximity
- Diversification (20%) - Low correlation

**Commands:**
```bash
python optimizer.py analyze     # Position scores
python optimizer.py recommend   # Get trade suggestions
python optimizer.py full        # Complete report
```

## Current Portfolio Status

Based on your latest portfolio:

**Portfolio Score:** 66.5/100 (Good)  
**Sortino Ratio:** 1.74 (Target: 1.8)  
**Health:** 🟡 GOOD

**Top Performers:**
- NVDA: 79.8/100 ⭐⭐
- AZO: 70.5/100 ⭐⭐
- BELFA: 68.3/100 ⭐⭐

**Needs Attention:**
- H: 39.6/100 ⚠ (Low Sortino)

**Current Recommendations:**
1. 🟠 TRIM H: 5.1% → 2.0% ($449)
2. 🟡 TRIM AZO: 32.1% → 25.0% ($1,017)
3. 🟡 INCREASE AAPL: 9.3% → 14.3% ($716)
4. 🟡 INCREASE MSFT: 7.2% → 12.2% ($716)

## Key Concepts

### Sortino Ratio
Measures return per unit of *downside* risk (better than Sharpe ratio):
- **>2.0**: Excellent (NVDA, MSFT)
- **1.5-2.0**: Good (AZO, AAPL, SPY)
- **1.0-1.5**: Fair (BELFA, WMT)
- **<1.0**: Poor (H, RBLX)

### Trailing Stops
Automatically raised as price increases, never lowered:
- Protects gains by selling if price drops X% from peak
- Adapts to volatility: volatile stocks get wider stops
- Alerts you when approaching stop levels

### Position Scoring
Multi-factor analysis combining:
- Risk-adjusted performance (Sortino)
- Absolute returns
- Safety margin (distance from stop)
- Portfolio fit (correlation)

## Integration with Claude Code

When using `/finance` in Claude Code, you can now say:

- "Set up trailing stops"
- "Update my stops"
- "Analyze my portfolio for growth"
- "What are your rebalancing recommendations?"
- "Show me my position scores"
- "Which positions should I trim?"

## Files Created

New data files (auto-generated):
- `stops.json` - Trailing stop data
- `portfolio.json` - Your holdings (already existed)
- `price_cache.json` - Price cache (already existed)

## Customization

Edit optimizer parameters in `optimizer.py`:

```python
self.target_sortino = 1.8       # Target Sortino ratio
self.min_sortino = 1.2          # Minimum acceptable Sortino
self.max_position_size = 25.0   # Max % per position
self.min_position_size = 2.0    # Min % per position
self.stop_alert_threshold = 5.0 # Alert when within 5% of stop
```

## Full Documentation

See `README.md` for complete documentation on all features, or check the design doc at `growth_optimizer_design.md`.

## Questions?

All modules have CLI help:
```bash
python stops.py --help
python optimizer.py --help
```

Or ask Claude when using `/finance`!
