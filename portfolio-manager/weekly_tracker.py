#!/usr/bin/env python3
"""
Weekly Performance Tracker

Tracks portfolio performance week-over-week with focus on:
- 1% weekly growth target
- 4-week rolling average
- Weekly momentum indicators
- Actionable insights when falling behind target
"""

import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import numpy as np

from portfolio import Portfolio


PERFORMANCE_FILE = os.path.join(os.path.dirname(__file__), "weekly_performance.json")


class WeeklyTracker:
    def __init__(self):
        self.portfolio = Portfolio()
        self.target_weekly_growth = 0.01  # 1%
        self.performance_data = self.load_performance_data()

    def load_performance_data(self) -> Dict:
        """Load historical weekly performance data"""
        if os.path.exists(PERFORMANCE_FILE):
            try:
                with open(PERFORMANCE_FILE, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, KeyError):
                return {'weekly_snapshots': []}
        return {'weekly_snapshots': []}

    def save_performance_data(self) -> None:
        """Save weekly performance data"""
        with open(PERFORMANCE_FILE, 'w') as f:
            json.dump(self.performance_data, f, indent=2)

    def record_weekly_snapshot(self) -> Dict:
        """
        Record current portfolio value as weekly snapshot

        Returns:
            Snapshot data with performance metrics
        """
        assets = self.portfolio.list_assets()
        total_value = sum(a['quantity'] * a['current_price'] for a in assets)

        # Get previous week's value
        snapshots = self.performance_data.get('weekly_snapshots', [])
        prev_value = snapshots[-1]['portfolio_value'] if snapshots else total_value

        # Calculate weekly growth
        weekly_growth = (total_value - prev_value) / prev_value if prev_value > 0 else 0
        weekly_growth_pct = weekly_growth * 100

        # Create snapshot
        snapshot = {
            'date': datetime.now().isoformat(),
            'week_number': len(snapshots) + 1,
            'portfolio_value': total_value,
            'weekly_growth': weekly_growth,
            'weekly_growth_pct': weekly_growth_pct,
            'positions_count': len(assets),
            'positions': {
                a['symbol']: {
                    'quantity': a['quantity'],
                    'price': a['current_price'],
                    'value': a['quantity'] * a['current_price']
                } for a in assets
            }
        }

        # Calculate 4-week rolling average
        recent_snapshots = snapshots[-3:] if len(snapshots) >= 3 else snapshots
        recent_growth = [s['weekly_growth'] for s in recent_snapshots] + [weekly_growth]
        four_week_avg = np.mean(recent_growth)
        four_week_avg_pct = four_week_avg * 100

        snapshot['four_week_avg_growth'] = four_week_avg
        snapshot['four_week_avg_growth_pct'] = four_week_avg_pct

        # Performance vs target
        vs_target_weekly = weekly_growth - self.target_weekly_growth
        vs_target_4week = four_week_avg - self.target_weekly_growth

        snapshot['vs_target_weekly'] = float(vs_target_weekly)
        snapshot['vs_target_4week'] = float(vs_target_4week)
        snapshot['hit_target_weekly'] = bool(weekly_growth >= self.target_weekly_growth)
        snapshot['hit_target_4week'] = bool(four_week_avg >= self.target_weekly_growth)

        # Add to history
        self.performance_data['weekly_snapshots'].append(snapshot)
        self.save_performance_data()

        return snapshot

    def get_weekly_report(self) -> str:
        """Generate comprehensive weekly performance report"""
        snapshots = self.performance_data.get('weekly_snapshots', [])

        if not snapshots:
            return "No performance data available. Run 'record_weekly_snapshot()' to start tracking."

        latest = snapshots[-1]

        lines = []
        lines.append("=" * 100)
        lines.append("WEEKLY PERFORMANCE REPORT")
        lines.append("=" * 100)
        lines.append("")

        # Current Status
        lines.append("CURRENT STATUS:")
        lines.append("-" * 100)
        lines.append(f"Week Number: {latest['week_number']}")
        lines.append(f"Date: {datetime.fromisoformat(latest['date']).strftime('%Y-%m-%d')}")
        lines.append(f"Portfolio Value: ${latest['portfolio_value']:,.2f}")
        lines.append(f"Positions: {latest['positions_count']}")
        lines.append("")

        # This Week's Performance
        lines.append("THIS WEEK'S PERFORMANCE:")
        lines.append("-" * 100)

        weekly_growth_pct = latest['weekly_growth_pct']
        status = "✅ HIT TARGET" if latest['hit_target_weekly'] else "❌ MISSED TARGET"

        lines.append(f"Weekly Growth: {weekly_growth_pct:+.2f}% {status}")
        lines.append(f"Target: {self.target_weekly_growth * 100:.2f}%")
        lines.append(f"Difference: {latest['vs_target_weekly'] * 100:+.2f}%")
        lines.append("")

        # 4-Week Rolling Average
        lines.append("4-WEEK ROLLING AVERAGE:")
        lines.append("-" * 100)

        four_week_avg_pct = latest['four_week_avg_growth_pct']
        avg_status = "✅ ABOVE TARGET" if latest['hit_target_4week'] else "⚠️  BELOW TARGET"

        lines.append(f"4-Week Avg Growth: {four_week_avg_pct:+.2f}% {avg_status}")
        lines.append(f"Target: {self.target_weekly_growth * 100:.2f}%")
        lines.append(f"Difference: {latest['vs_target_4week'] * 100:+.2f}%")
        lines.append("")

        # Performance History (last 4 weeks)
        lines.append("RECENT PERFORMANCE HISTORY:")
        lines.append("-" * 100)

        recent = snapshots[-4:] if len(snapshots) >= 4 else snapshots
        for s in recent:
            date_str = datetime.fromisoformat(s['date']).strftime('%Y-%m-%d')
            growth = s['weekly_growth_pct']
            hit = "✓" if s['hit_target_weekly'] else "✗"
            lines.append(f"Week {s['week_number']:>2} ({date_str}): {growth:>+6.2f}% {hit}")

        lines.append("")

        # Performance Metrics
        if len(snapshots) >= 2:
            lines.append("CUMULATIVE METRICS:")
            lines.append("-" * 100)

            first_value = snapshots[0]['portfolio_value']
            latest_value = latest['portfolio_value']
            total_return = (latest_value - first_value) / first_value
            total_return_pct = total_return * 100

            weeks_tracked = len(snapshots)
            avg_weekly = np.mean([s['weekly_growth'] for s in snapshots])
            avg_weekly_pct = avg_weekly * 100

            hit_count = sum(1 for s in snapshots if s['hit_target_weekly'])
            hit_rate = (hit_count / weeks_tracked) * 100

            lines.append(f"Weeks Tracked: {weeks_tracked}")
            lines.append(f"Total Return: {total_return_pct:+.2f}%")
            lines.append(f"Average Weekly Growth: {avg_weekly_pct:+.2f}%")
            lines.append(f"Target Hit Rate: {hit_rate:.1f}% ({hit_count}/{weeks_tracked})")
            lines.append("")

        # Actionable Insights
        lines.append("=" * 100)
        lines.append("ACTIONABLE INSIGHTS:")
        lines.append("=" * 100)
        lines.append("")

        insights = self._generate_insights(latest, snapshots)
        for insight in insights:
            lines.append(f"• {insight}")

        lines.append("")
        lines.append("=" * 100)

        return "\n".join(lines)

    def _generate_insights(self, latest: Dict, history: List[Dict]) -> List[str]:
        """Generate actionable insights based on performance"""
        insights = []

        # Check 4-week average
        if not latest['hit_target_4week']:
            shortfall = abs(latest['vs_target_4week'] * 100)
            insights.append(f"4-week average is {shortfall:.2f}% below target - consider running candidate screening for better opportunities")

        # Check recent trend
        if len(history) >= 3:
            recent_3 = history[-3:]
            recent_growth = [s['weekly_growth'] for s in recent_3]
            trend = np.polyfit(range(len(recent_growth)), recent_growth, 1)[0]

            if trend < 0:
                insights.append("Downward trend detected in recent weeks - review position performance and consider rebalancing")
            elif trend > 0 and latest['hit_target_4week']:
                insights.append("Upward momentum detected - maintain current strategy")

        # Check this week specifically
        if not latest['hit_target_weekly']:
            insights.append(f"This week missed target by {abs(latest['vs_target_weekly'] * 100):.2f}% - monitor closely next week")
        else:
            insights.append(f"Strong weekly performance (+{latest['weekly_growth_pct']:.2f}%) - on track!")

        # Check consistency
        if len(history) >= 4:
            recent_4 = history[-4:]
            hits = sum(1 for s in recent_4 if s['hit_target_weekly'])

            if hits <= 1:
                insights.append("Low consistency (1/4 weeks hit target) - consider reviewing portfolio strategy")
            elif hits >= 3:
                insights.append("High consistency (3/4 weeks hit target) - excellent execution")

        # Check if need aggressive action
        if latest['hit_target_4week']:
            insights.append("Maintaining 4-week target - continue current approach")
        else:
            deficit = abs(latest['vs_target_4week'])
            insights.append(f"Action needed: Next week requires {(self.target_weekly_growth + deficit) * 100:.2f}% growth to restore 4-week average")

        return insights

    def get_quick_status(self) -> str:
        """Quick one-line status"""
        snapshots = self.performance_data.get('weekly_snapshots', [])

        if not snapshots:
            return "No tracking data available"

        latest = snapshots[-1]
        weekly = latest['weekly_growth_pct']
        four_week = latest['four_week_avg_growth_pct']

        weekly_status = "✅" if latest['hit_target_weekly'] else "❌"
        avg_status = "✅" if latest['hit_target_4week'] else "⚠️"

        return f"Week {latest['week_number']}: {weekly:+.2f}% {weekly_status} | 4-Week Avg: {four_week:+.2f}% {avg_status}"

    def needs_attention(self) -> bool:
        """Check if portfolio needs attention (below target)"""
        snapshots = self.performance_data.get('weekly_snapshots', [])

        if not snapshots:
            return False

        latest = snapshots[-1]
        return not latest['hit_target_4week']

    def get_target_for_next_week(self) -> Dict:
        """Calculate what next week needs to achieve to maintain/restore target"""
        snapshots = self.performance_data.get('weekly_snapshots', [])

        if not snapshots:
            return {
                'target_growth_pct': self.target_weekly_growth * 100,
                'reasoning': 'Initial target'
            }

        latest = snapshots[-1]

        # Get last 3 weeks for rolling calculation
        recent_3 = snapshots[-3:] if len(snapshots) >= 3 else snapshots
        recent_growth = [s['weekly_growth'] for s in recent_3]

        # Calculate what next week needs to hit target average
        current_sum = sum(recent_growth)
        current_count = len(recent_growth)

        # If we have 3 weeks, we'll drop the oldest
        if current_count == 3:
            # Next 4-week avg will be: (recent_growth[1] + recent_growth[2] + new_week) / 3
            # We want this to equal target
            needed_next_week = (self.target_weekly_growth * 3) - recent_growth[1] - recent_growth[2]
        else:
            # Still building up to 4 weeks
            needed_next_week = self.target_weekly_growth

        needed_pct = needed_next_week * 100

        if needed_next_week > self.target_weekly_growth:
            reasoning = f"Need to recover from recent underperformance"
        elif needed_next_week < self.target_weekly_growth:
            reasoning = f"Can afford slight underperformance due to strong recent weeks"
        else:
            reasoning = "Maintain standard target"

        return {
            'target_growth': needed_next_week,
            'target_growth_pct': needed_pct,
            'standard_target_pct': self.target_weekly_growth * 100,
            'difference_pct': (needed_next_week - self.target_weekly_growth) * 100,
            'reasoning': reasoning
        }


def main():
    """Command line interface"""
    import sys

    tracker = WeeklyTracker()

    if len(sys.argv) < 2:
        print("Usage: python weekly_tracker.py [record|report|status|target]")
        print()
        print("Commands:")
        print("  record  - Record current portfolio value as weekly snapshot")
        print("  report  - Generate full weekly performance report")
        print("  status  - Quick one-line status")
        print("  target  - Show what next week needs to achieve")
        sys.exit(1)

    command = sys.argv[1].lower()

    if command == "record":
        print("Recording weekly snapshot...")
        snapshot = tracker.record_weekly_snapshot()
        print()
        print(f"✓ Week {snapshot['week_number']} recorded")
        print(f"  Portfolio Value: ${snapshot['portfolio_value']:,.2f}")
        print(f"  Weekly Growth: {snapshot['weekly_growth_pct']:+.2f}%")
        print(f"  4-Week Avg: {snapshot['four_week_avg_growth_pct']:+.2f}%")
        print()
        print("Run 'python weekly_tracker.py report' for full analysis")

    elif command == "report":
        print(tracker.get_weekly_report())

    elif command == "status":
        print(tracker.get_quick_status())

    elif command == "target":
        target = tracker.get_target_for_next_week()
        print("=" * 100)
        print("NEXT WEEK'S TARGET:")
        print("=" * 100)
        print()
        print(f"Standard Target: {target['standard_target_pct']:.2f}%")
        print(f"Adjusted Target: {target['target_growth_pct']:.2f}%")
        print(f"Difference: {target['difference_pct']:+.2f}%")
        print()
        print(f"Reasoning: {target['reasoning']}")
        print()
        print("=" * 100)

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
