# Portfolio Candidate Selection System

## Goal
Find high-growth, risk-adjusted candidates to improve portfolio returns while maintaining/improving Sortino ratio and diversification.

## Multi-Stage Screening Process

### Stage 1: Growth Screening (Top 500 → 100)
**Objective:** Find momentum + growth

1. **Universe:** S&P 500 + Russell 1000 + actively traded stocks
2. **30-day performance filter:**
   - Calculate 30-day return for each stock
   - Rank by return
   - Take top 500 performers

3. **Risk-adjusted screening:**
   - Calculate Sortino ratio (30-90 day window)
   - Sort by Sortino
   - Take top 100 with Sortino ≥ 1.5

**Output:** Top 100 high-growth, decent Sortino stocks

---

### Stage 2: Portfolio Fit Scoring (100 → 25)
**Objective:** Find candidates that improve YOUR portfolio

For each of the 100 candidates, calculate **Portfolio Fit Score (0-100)**:

#### Factor 1: Incremental Sortino (30%)
*Would adding this improve portfolio Sortino?*

```
Test: Temporarily add 5% position, recalculate portfolio Sortino
Score = (New Sortino - Current Sortino) / Current Sortino * 1000
Cap at 30 points
```

#### Factor 2: Diversification Improvement (30%)
*Would this reduce correlation and improve diversification?*

```
Calculate average correlation with existing holdings
Diversification Score = (1 - avg_correlation) * 30

Low correlation = high score
```

#### Factor 3: Growth Potential (20%)
*Is growth strong and sustainable?*

```
Factors:
- 30-day return (10 pts)
- Sortino ratio (5 pts)
- Volatility (5 pts - penalize extreme volatility)
```

#### Factor 4: Replacement Opportunity (20%)
*Can this replace a weak position?*

```
Compare to your worst position:
- If candidate Sortino > worst position Sortino: +10 pts
- If candidate return > worst position return: +10 pts
```

**Output:** Top 25 candidates ranked by Portfolio Fit Score

---

### Stage 3: Replacement Recommendations (25 → 5)
**Objective:** Generate actionable trades

For each top candidate, determine:

#### A. Should we ADD (without selling)?
```
Criteria:
- Portfolio has < 12 positions
- Adding 3-5% wouldn't over-concentrate
- Would improve portfolio Sortino by ≥0.05
- Diversification score would improve

Action: BUY $X worth (3-5% of portfolio)
```

#### B. Should we REPLACE an existing position?
```
Criteria:
- Existing position has Sortino < 1.2 OR near stop
- Candidate Sortino ≥ existing + 0.3
- Correlation with candidate < 0.7 (not too similar)
- Would improve portfolio metrics

Action: SELL position X, BUY candidate Y
```

#### C. Should we REBALANCE into this?
```
Criteria:
- Have overweight position (>25%)
- Candidate would improve diversification
- Trim overweight by 5%, add to candidate

Action: TRIM position X by 5%, BUY candidate Y
```

**Output:** 5 specific, actionable trade recommendations

---

## Scoring Formula Details

### Portfolio Fit Score (0-100)
```python
score = (
    incremental_sortino_score * 0.30 +
    diversification_improvement * 0.30 +
    growth_score * 0.20 +
    replacement_opportunity * 0.20
)
```

### Example Calculation

**Candidate: GOOGL**

Current portfolio:
- Sortino: 1.74
- Diversification: 0.15
- Worst position: H (Sortino 0.8)

GOOGL metrics:
- 30-day return: 12%
- Sortino: 2.1
- Avg correlation with portfolio: 0.65

**Scoring:**

1. **Incremental Sortino (30%):**
   - Test add 5% GOOGL
   - New portfolio Sortino: 1.79
   - Improvement: (1.79 - 1.74) / 1.74 = 2.87%
   - Score: 2.87 * 10 = 28.7 → **28 pts**

2. **Diversification (30%):**
   - Avg correlation: 0.65
   - Score: (1 - 0.65) * 30 = **10.5 pts**

3. **Growth (20%):**
   - 30-day return: 12% → 8 pts
   - Sortino 2.1 → 5 pts
   - Volatility moderate → 5 pts
   - Total: **18 pts**

4. **Replacement (20%):**
   - GOOGL Sortino (2.1) > H (0.8) → 10 pts
   - GOOGL return (12%) > H (3%) → 10 pts
   - Total: **20 pts**

**Total: 76.5/100** ⭐⭐⭐ Strong candidate

---

## Implementation

### File: `candidates.py`

```python
class CandidateSelector:
    def screen_candidates(universe, days=30):
        """Stage 1: Screen for growth + Sortino"""
        
    def score_portfolio_fit(candidates):
        """Stage 2: Score each candidate's portfolio fit"""
        
    def generate_recommendations(top_candidates):
        """Stage 3: Create actionable trade recommendations"""
        
    def backtest_candidate(symbol, action):
        """Test what would happen if we make this trade"""
```

### Usage Flow

```bash
# Weekly workflow
python candidates.py screen --universe sp500  # Screen universe
python candidates.py score                    # Score top 100
python candidates.py recommend               # Get top 5 recommendations
```

---

## Recommendation Output Format

```
=== TOP 5 PORTFOLIO CANDIDATES ===

1. REPLACE: H → GOOGL
   Portfolio Fit: 76.5/100
   
   Why:
   • GOOGL Sortino (2.1) >> H (0.8)
   • 30-day momentum: +12% vs H: +3%
   • Low correlation (0.65) improves diversification
   
   Expected Impact:
   • Portfolio Sortino: 1.74 → 1.81 (+0.07)
   • Diversification: 0.15 → 0.18 (+3 pts)
   • Position count: 9 → 9
   
   Action: SELL 5 shares H ($735), BUY 2 shares GOOGL ($735)
   Priority: HIGH

2. ADD: MSFT
   Portfolio Fit: 68.2/100
   
   Why:
   • Already have 7.2%, increase to 12%
   • High Sortino (2.2), strong growth
   • Would improve portfolio-weighted Sortino
   
   Expected Impact:
   • Portfolio Sortino: 1.74 → 1.78 (+0.04)
   • Concentration: Stays under 25%
   
   Action: BUY $686 MSFT (1.33 shares)
   Priority: MEDIUM

[... 3 more recommendations ...]
```

---

## Advanced Features (Future)

### Dynamic Universe
```python
# Not just S&P 500
universes = {
    'sp500': 500,
    'russell1000': 1000,
    'nasdaq100': 100,
    'sector_rotation': ['XLF', 'XLE', 'XLV', ...]  # Sector ETFs
}
```

### Sector Constraints
```python
# Prevent over-concentration in single sector
max_sector_weight = 0.40  # Max 40% in any sector
```

### Market Regime Detection
```python
# Adjust criteria based on market conditions
if market_volatility_high:
    min_sortino = 2.0  # More conservative
    prefer_low_correlation = True
```

### Weekly Tracking
```python
# Track candidates over time
candidate_history = {
    'GOOGL': {
        'week1': 76.5,
        'week2': 78.1,
        'week3': 80.2  # Improving - strong signal
    }
}
```

---

## Key Principles

1. **Quality over quantity:** Better to add 1 great position than 5 mediocre ones

2. **Portfolio-centric:** Don't just find good stocks, find stocks that improve YOUR portfolio

3. **Diversification matters:** High-return but highly correlated stocks don't help much

4. **Risk-adjusted always:** Never sacrifice Sortino for pure growth

5. **Actionable recommendations:** Every recommendation includes specific trade details

6. **Testable:** Backtest every recommendation before suggesting

---

## Success Metrics

Track these weekly:

1. **Hit rate:** % of recommendations that improve portfolio after 1 month
2. **Sortino improvement:** Average change in portfolio Sortino
3. **Diversification improvement:** Change in diversification score
4. **Return improvement:** Portfolio return vs benchmark

Target:
- 60%+ hit rate
- +0.05 avg Sortino improvement
- +5% diversification improvement
