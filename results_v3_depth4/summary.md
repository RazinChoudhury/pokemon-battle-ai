# Experiment results

Seeds 300-499, search AI tested on both sides. Identical three-Pokemon teams, all starting at 90 HP.
Depth counts real battle rounds (forced replacements are free). Draw = 100-decision cap reached. 95% CI = Wilson score interval.

| Depth | Model | Epsilon | Win value | Opponent | Battles | Wins | Losses | Draws | Win rate | 95% CI | ms/decision |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | worst-case |  | 500 | greedy | 400 | 218 | 182 | 0 | 54.5% | 49.6%-59.3% | 6.02 |
| 2 | blend | 0.2 | 500 | greedy | 400 | 266 | 134 | 0 | 66.5% | 61.7%-70.9% | 5.97 |
| 3 | worst-case |  | 500 | greedy | 400 | 238 | 162 | 0 | 59.5% | 54.6%-64.2% | 119.67 |
| 3 | blend | 0.2 | 500 | greedy | 400 | 364 | 36 | 0 | 91.0% | 87.8%-93.4% | 135.90 |
| 4 | worst-case |  | 500 | greedy | 400 | 287 | 113 | 0 | 71.8% | 67.1%-75.9% | 1799.67 |
| 4 | blend | 0.2 | 500 | greedy | 400 | 349 | 51 | 0 | 87.2% | 83.6%-90.2% | 2090.19 |
