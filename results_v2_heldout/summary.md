# Experiment results

Seeds 100-299, search AI tested on both sides. Identical three-Pokemon teams, all starting at 90 HP.
Depth counts real battle rounds (forced replacements are free). Draw = 100-decision cap reached. 95% CI = Wilson score interval.

| Depth | Model | Epsilon | Win value | Opponent | Battles | Wins | Losses | Draws | Win rate | 95% CI | ms/decision |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | v1-original |  | 10000 | greedy | 400 | 218 | 182 | 0 | 54.5% | 49.6%-59.3% | 3.88 |
| 2 | v1-original |  | 10000 | random | 400 | 384 | 16 | 0 | 96.0% | 93.6%-97.5% | 4.47 |
| 2 | worst-case |  | 500 | greedy | 400 | 231 | 169 | 0 | 57.8% | 52.9%-62.5% | 5.72 |
| 2 | worst-case |  | 500 | random | 400 | 389 | 11 | 0 | 97.2% | 95.1%-98.5% | 6.09 |
| 2 | random |  | 500 | greedy | 400 | 261 | 139 | 0 | 65.2% | 60.5%-69.8% | 5.72 |
| 2 | random |  | 500 | random | 400 | 383 | 17 | 0 | 95.8% | 93.3%-97.3% | 6.26 |
| 2 | blend | 0.2 | 500 | greedy | 400 | 269 | 131 | 0 | 67.2% | 62.5%-71.7% | 6.38 |
| 2 | blend | 0.2 | 500 | random | 400 | 387 | 13 | 0 | 96.8% | 94.5%-98.1% | 6.93 |
| 3 | v1-original |  | 10000 | greedy | 400 | 237 | 163 | 0 | 59.2% | 54.4%-64.0% | 86.04 |
| 3 | v1-original |  | 10000 | random | 400 | 383 | 17 | 0 | 95.8% | 93.3%-97.3% | 114.48 |
| 3 | worst-case |  | 500 | greedy | 400 | 267 | 133 | 0 | 66.8% | 62.0%-71.2% | 132.88 |
| 3 | worst-case |  | 500 | random | 400 | 390 | 10 | 0 | 97.5% | 95.5%-98.6% | 150.04 |
| 3 | random |  | 500 | greedy | 400 | 261 | 139 | 0 | 65.2% | 60.5%-69.8% | 121.27 |
| 3 | random |  | 500 | random | 400 | 384 | 16 | 0 | 96.0% | 93.6%-97.5% | 132.47 |
| 3 | blend | 0.2 | 500 | greedy | 400 | 352 | 48 | 0 | 88.0% | 84.4%-90.8% | 144.09 |
| 3 | blend | 0.2 | 500 | random | 400 | 385 | 15 | 0 | 96.2% | 93.9%-97.7% | 152.75 |
