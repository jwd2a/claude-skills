# Candidate Evaluator Tool - Demo Output

## Usage

```bash
# Evaluate any stock against your portfolio
python evaluate_candidate.py TSLA

# With custom lookback period
python evaluate_candidate.py AAPL 60

# From Claude Code
"evaluate TSLA against my portfolio"
```

---

## Example Output: TSLA Evaluation

```
====================================================================================================
CANDIDATE EVALUATION: TSLA
====================================================================================================

STEP 1: Fetching candidate data...
----------------------------------------------------------------------------------------------------
✓ Current Price: $447.43
✓ Historical Data: 40 days

STEP 2: Calculating candidate metrics...
----------------------------------------------------------------------------------------------------
30-day Return:   12.5%
Sortino Ratio:    2.1
Volatility:      45.2% (annualized)
Max Drawdown:   -18.3%

STEP 3: Analyzing portfolio fit...
----------------------------------------------------------------------------------------------------
Portfolio Fit Score: 58.3/100
  • Incremental Sortino: 15.2/30
  • Diversification: 18.0/30
  • Growth Potential: 15.1/20
  • Replacement Opportunity: 10.0/20

STEP 4: Determining optimal position size...
----------------------------------------------------------------------------------------------------
Recommended Position Size: $571.00 (4.0%)
Shares to Buy: 1.2765
Reasoning: Medium-high volatility - moderate sizing

STEP 5: Projecting portfolio impact...
----------------------------------------------------------------------------------------------------
Current Portfolio Sortino: 1.74
Projected Portfolio Sortino: 1.76 (+0.02)

Current Diversification: 0.150
Projected Diversification: 0.160 (+0.010)

Position Count: 9 → 10

STEP 6: Risk assessment...
----------------------------------------------------------------------------------------------------
Risk Level: MEDIUM-HIGH
Recommended Stop-Loss: 12.0% ($393.73)
Correlation Risk: MODERATE - Some overlap with portfolio

⚠️  Risk Warnings:
  • Above-average volatility - use trailing stops

====================================================================================================
RECOMMENDATION:
====================================================================================================
Action: CONSIDER
Priority: MEDIUM

TSLA is a decent fit but not exceptional. Consider adding if you have available capital 
and want exposure to this sector. Expected to improve portfolio Sortino by +0.02. 
Note: 1 risk factor(s) identified.

Trade Details:
  BUY: 1.2765 shares TSLA @ $447.43
  Total Investment: $571.00
  Set Stop-Loss: $393.73

====================================================================================================
```

---

## What It Analyzes

### 1. Candidate Metrics
- **30-day return** - Momentum indicator
- **Sortino ratio** - Risk-adjusted returns (downside focus)
- **Volatility** - Annualized standard deviation
- **Max drawdown** - Worst peak-to-trough decline

### 2. Portfolio Fit Score (0-100)

**Incremental Sortino (30 points)**
- How much would it improve portfolio Sortino?
- Simulates adding 5% position

**Diversification (30 points)**
- Estimated correlation with existing holdings
- Lower correlation = higher score

**Growth Potential (20 points)**
- Recent returns
- Sortino quality
- Volatility penalty

**Replacement Opportunity (20 points)**
- Can it replace your weakest position?
- Is it significantly better?

### 3. Optimal Position Sizing

**Factors Considered:**
- Volatility (higher vol = smaller position)
- Sortino quality (better Sortino = larger position)
- Portfolio concentration limits (max 15%)
- Replacement vs. addition strategy

**Example Rules:**
- High volatility (>50%): 3% position
- Medium volatility (25-35%): 7% position
- Low volatility (<25%): 10% position
- Excellent Sortino (>2.0): +20% size boost

### 4. Expected Impact

**Projected Changes:**
- Portfolio Sortino (weighted average)
- Diversification score (correlation-based estimate)
- Position count
- Concentration metrics

### 5. Risk Assessment

**Risk Levels:**
- **LOW:** Volatility <25%, Sortino >2.0
- **MEDIUM:** Volatility 25-35%, Sortino 1.5-2.0
- **MEDIUM-HIGH:** Volatility 35-50%, Sortino 1.0-1.5
- **HIGH:** Volatility >50% or Sortino <1.0

**Stop-Loss Calculation:**
- Based on volatility bands
- 8% (low vol) to 15% (high vol)
- Dynamic trailing stops recommended

**Correlation Risk:**
- **LOW:** <0.5 correlation - great diversification
- **MODERATE:** 0.5-0.7 - some overlap
- **HIGH:** >0.7 - limited diversification benefit

### 6. Final Recommendation

**Actions:**
- **BUY (HIGH):** Fit score ≥60, Sortino ≥1.5 - Immediate action
- **CONSIDER (MEDIUM):** Fit score 45-60, Sortino ≥1.2 - Good opportunity
- **WATCH (LOW):** Fit score 30-45 - Monitor for improvement
- **PASS:** Fit score <30 - Not a fit

**Specific Trade Details:**
- Exact shares to buy
- Dollar amount
- Stop-loss price
- Replace vs. add strategy

---

## Real-World Examples

### Example 1: High-Quality Tech Stock

```bash
python evaluate_candidate.py MSFT
```

**Expected Result:**
- High fit score (65-75)
- Recommendation: BUY or CONSIDER
- Position size: 5-7% (already hold MSFT, may suggest increasing)
- Risk: MEDIUM (moderate volatility)

### Example 2: High-Growth, High-Volatility

```bash
python evaluate_candidate.py COIN
```

**Expected Result:**
- Medium fit score (45-55)
- Recommendation: CONSIDER or WATCH
- Position size: 3-4% (high volatility)
- Risk: HIGH (crypto exposure)
- Multiple risk warnings

### Example 3: Defensive Stock

```bash
python evaluate_candidate.py JNJ
```

**Expected Result:**
- Medium-low fit score (40-50)
- Recommendation: WATCH or PASS
- Position size: 7-10% (low volatility)
- Risk: LOW
- Note: Lower growth potential vs. portfolio target

---

## Integration with Portfolio System

**Workflow:**
1. **Weekly Screening:** `python candidates.py quick` → Find top opportunities
2. **Deep Dive:** `python evaluate_candidate.py SYMBOL` → Analyze specific stock
3. **Execute Trade:** Based on recommendation
4. **Monitor:** Weekly checks with candidate screening

**Use Cases:**
- Evaluating stocks from news/research
- Comparing multiple candidates side-by-side
- Determining if overweight/underweight position
- Deciding between ADD vs. REPLACE strategy
- Setting appropriate stop-losses

**Saved Reports:**
- Each evaluation saved as JSON
- Review history of evaluated candidates
- Track hit rate of recommendations

---

## Advanced Features

### Custom Analysis Periods

```bash
# Short-term momentum
python evaluate_candidate.py NVDA 14

# Medium-term trend
python evaluate_candidate.py AAPL 60

# Long-term quality
python evaluate_candidate.py BRK.B 90
```

### Batch Evaluation

```bash
# Evaluate watchlist
for symbol in TSLA NVDA AMD; do
    python evaluate_candidate.py $symbol
done
```

### Compare Multiple Candidates

```bash
# Run evaluations and compare fit scores
python evaluate_candidate.py TSLA > tsla_eval.txt
python evaluate_candidate.py NVDA > nvda_eval.txt
grep "Fit Score" *_eval.txt
```

---

## Tips for Best Results

1. **Use for New Positions:** Best for evaluating stocks you don't currently hold
2. **Check Weekly:** Re-evaluate candidates as market conditions change
3. **Consider Timing:** Higher fit scores = better timing for entry
4. **Respect Risk Warnings:** High correlation or volatility = extra caution
5. **Compare to Screening:** Cross-reference with weekly candidate screening results

---

## Coming Soon

- **Sector analysis** - Avoid over-concentration
- **Pair trade suggestions** - Replace X with Y
- **Seasonal adjustments** - Market regime detection
- **Earnings risk** - Flag upcoming earnings dates
- **Technical signals** - Support/resistance levels

