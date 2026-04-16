# Growth Optimization Strategy Design

## Overview
Optimize portfolio for growth while managing risk through Sortino ratios and trailing stop-losses.

## Core Philosophy
1. **Maximize risk-adjusted returns** (Sortino ratio) not just absolute returns
2. **Protect gains** through trailing stops
3. **Dynamic rebalancing** based on performance metrics
4. **Position sizing** based on risk profiles

---

## Required Enhancements

### 1. NEW MODULE: `stops.py` - Trailing Stop Management

**Features:**
- Track peak prices for each position
- Calculate trailing stop levels (% or $ based)
- Alert when stops are triggered
- Store stop history in `stops.json`

**Key Functions:**
```python
def set_trailing_stop(symbol, stop_pct=10, stop_type='percentage')
    # Set trailing stop at X% below peak
    
def update_stops()
    # Check current prices vs stops, return triggered positions
    
def get_stop_alerts()
    # Return positions approaching stop levels
    
def calculate_stop_levels()
    # Show current stop levels for all positions
```

**Data Structure:**
```json
{
  "NVDA": {
    "peak_price": 184.07,
    "current_price": 184.07,
    "stop_pct": 10,
    "stop_price": 165.66,
    "distance_to_stop": 10.0,
    "last_updated": "2025-10-20"
  }
}
```

---

### 2. ENHANCED: `analytics.py` - Add Optimization Functions

**New Functions:**

```python
def calculate_position_score(symbol):
    """
    Score each position on multiple factors:
    - Sortino ratio (40% weight)
    - Current return (20% weight)
    - Distance from trailing stop (20% weight)
    - Correlation with portfolio (20% weight)
    
    Returns score 0-100
    """

def identify_rebalancing_opportunities():
    """
    Find positions to trim/add based on:
    - Low Sortino ratios (<1.0)
    - Positions near trailing stops
    - Over-concentrated positions (>30%)
    - Under-performing vs benchmark
    """

def suggest_growth_allocation():
    """
    Recommend optimal allocation based on:
    - High Sortino positions (≥2.0)
    - Low correlation with existing holdings
    - Strong momentum (above 200-day MA)
    """
```

---

### 3. NEW MODULE: `optimizer.py` - Growth Optimization Engine

**Core Algorithm:**

```python
def optimize_for_growth(target_sortino=1.8, max_position_size=25, 
                        min_sortino=1.2, trailing_stop_pct=10):
    """
    Main optimization function:
    
    1. Score all positions
    2. Identify positions to trim:
       - Sortino < min_sortino
       - Position > max_position_size
       - Near trailing stop
       
    3. Identify positions to boost:
       - Sortino > target_sortino
       - Under max_position_size
       - Good distance from stop
       
    4. Generate rebalancing trades
    5. Calculate expected portfolio metrics
    """

def run_optimization_backtest(days=90):
    """
    Simulate how strategy would have performed:
    - Show when stops would have triggered
    - Show rebalancing actions
    - Calculate total return vs buy-and-hold
    """
```

---

### 4. ENHANCED: `reports.py` - Add Growth Reports

**New Reports:**

```python
def generate_risk_alert_report():
    """
    Alert on:
    - Positions within 5% of trailing stop
    - Sortino ratios deteriorating
    - Concentration risk (top 3 > 70%)
    - Positions lagging benchmark by >20%
    """

def generate_optimization_report():
    """
    Show:
    - Current portfolio score
    - Recommended trades
    - Expected improvement metrics
    - Risk/reward analysis
    """

def generate_stop_loss_report():
    """
    Show all trailing stops:
    - Peak prices
    - Current distances
    - Potential losses if triggered
    """
```

---

## Usage Workflow

### Daily/Weekly Routine:
```bash
# 1. Update prices
python prices.py update

# 2. Update trailing stops
python stops.py update

# 3. Check for alerts
python stops.py alerts

# 4. Run optimization analysis
python optimizer.py analyze

# 5. Get recommendations
python optimizer.py recommend
```

### Monthly Rebalancing:
```bash
# 1. Full optimization run
python optimizer.py optimize --target-sortino=1.8 --max-position=25

# 2. Review recommendations
python reports.py optimization

# 3. Execute trades
python optimizer.py execute --confirm
```

---

## Example Optimization Rules

### Growth Optimization Criteria:

**TRIM/SELL when:**
- Sortino ratio < 1.0 AND position > 5% of portfolio
- Position within 2% of trailing stop
- Position > 30% of portfolio (concentration risk)
- Underperforming benchmark by >30% over 90 days

**HOLD when:**
- Sortino ratio 1.0-1.8
- Position 5-25% of portfolio
- No stop alerts
- Performing within 20% of benchmark

**INCREASE when:**
- Sortino ratio > 2.0
- Position < 20% of portfolio
- >10% distance from trailing stop
- Outperforming benchmark

### Position Sizing Formula:
```
target_size = base_size * (sortino_ratio / portfolio_avg_sortino) * safety_factor

where:
  base_size = 100% / num_positions (equal weight baseline)
  safety_factor = 1 - (correlation_with_portfolio * 0.3)
  
Max cap: 25%
Min floor: 2%
```

---

## Risk Management Features

### Trailing Stop Strategies:

1. **Fixed Percentage**: 10% below peak (default)
2. **Volatility-Adjusted**: Stop = peak - (2 * ATR)
3. **Sortino-Based**: Higher Sortino = wider stop
   - Sortino > 2.0: 15% stop
   - Sortino 1.5-2.0: 10% stop  
   - Sortino < 1.5: 7% stop

### Circuit Breakers:

- Max 3 positions can trigger stops in same week (avoid panic selling)
- No more than 20% of portfolio can be rebalanced per month
- Require 2-week cooldown between major rebalances
- Alert if portfolio Sortino drops below 1.5

---

## Data Files Structure

### New Files:
```
/finance/
  ├── stops.json           # Trailing stop data
  ├── optimization_log.json # History of optimizations
  ├── rebalancing_history.json # Trade history
  └── alerts.json          # Active alerts
```

### Enhanced Files:
```
portfolio.json - Add fields:
  - "peak_price": float
  - "trailing_stop_pct": float
  - "stop_price": float
  - "position_score": float
  - "last_optimized": date
```

---

## Metrics Dashboard

### Key Metrics to Track:
1. **Portfolio Sortino Ratio** (target: >1.8)
2. **Weighted Position Score** (0-100)
3. **Stop Distance Average** (% from stops)
4. **Concentration Risk** (top 3 %)
5. **Correlation Score** (lower = better diversification)

### Alerts:
- 🔴 RED: Position within 2% of stop
- 🟡 YELLOW: Sortino < 1.0 or concentration > 70%
- 🟢 GREEN: All metrics healthy

---

## Implementation Priority

**Phase 1 (Core):**
1. Create `stops.py` with basic trailing stop tracking
2. Add position scoring to `analytics.py`
3. Build simple optimization recommendations

**Phase 2 (Automation):**
4. Create `optimizer.py` with full optimization engine
5. Add automated rebalancing suggestions
6. Build alert system

**Phase 3 (Advanced):**
7. Add backtesting capabilities
8. Implement volatility-adjusted stops
9. Add machine learning for optimization
10. Create web dashboard for monitoring

---

## Sample Output

```
=== GROWTH OPTIMIZATION REPORT ===

Portfolio Score: 78/100 (Good)
Portfolio Sortino: 1.74 (Target: 1.8)
Stop Distance Avg: 12.3% (Healthy)

RECOMMENDATIONS:
┌────────────────────────────────────────┐
│ Action: TRIM                           │
│ Symbol: H                              │
│ Reason: Low Sortino (0.8)              │
│ Current: 5.14% → Target: 2.0%          │
│ Amount: $225 (2.5 shares)              │
└────────────────────────────────────────┘

┌────────────────────────────────────────┐
│ Action: INCREASE                       │
│ Symbol: MSFT                           │
│ Reason: High Sortino (2.2), Low weight│
│ Current: 7.22% → Target: 10.0%         │
│ Amount: $400 (0.77 shares)             │
└────────────────────────────────────────┘

Expected Impact:
  Portfolio Sortino: 1.74 → 1.81 (+0.07)
  Concentration Risk: 67.9% → 65.2% ✓
  Weighted Return: 94.4% → 96.1% (+1.7%)
```

