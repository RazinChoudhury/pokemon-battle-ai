# Experiment results

Seeds 50-99, search AI tested on both sides. Identical three-Pokemon teams, all starting at 90 HP.
Depth counts real battle rounds (forced replacements are free). Draw = 100-decision cap reached. 95% CI = Wilson score interval.

| Depth | Model | Epsilon | Win value | Opponent | Battles | Wins | Losses | Draws | Win rate | 95% CI | ms/decision |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | worst-case |  | 10000.0 | greedy | 100 | 49 | 51 | 0 | 49.0% | 39.4%-58.7% | 5.65 |
| 2 | worst-case |  | 10000.0 | random | 100 | 96 | 4 | 0 | 96.0% | 90.2%-98.4% | 6.00 |
| 2 | worst-case |  | 1000.0 | greedy | 100 | 49 | 51 | 0 | 49.0% | 39.4%-58.7% | 5.61 |
| 2 | worst-case |  | 1000.0 | random | 100 | 96 | 4 | 0 | 96.0% | 90.2%-98.4% | 6.02 |
| 2 | worst-case |  | 500.0 | greedy | 100 | 49 | 51 | 0 | 49.0% | 39.4%-58.7% | 5.65 |
| 2 | worst-case |  | 500.0 | random | 100 | 97 | 3 | 0 | 97.0% | 91.5%-99.0% | 6.14 |
| 2 | blend | 0.2 | 10000.0 | greedy | 100 | 63 | 37 | 0 | 63.0% | 53.2%-71.8% | 5.80 |
| 2 | blend | 0.2 | 10000.0 | random | 100 | 97 | 3 | 0 | 97.0% | 91.5%-99.0% | 6.80 |
| 2 | blend | 0.2 | 1000.0 | greedy | 100 | 62 | 38 | 0 | 62.0% | 52.2%-70.9% | 5.89 |
| 2 | blend | 0.2 | 1000.0 | random | 100 | 97 | 3 | 0 | 97.0% | 91.5%-99.0% | 6.49 |
| 2 | blend | 0.2 | 500.0 | greedy | 100 | 66 | 34 | 0 | 66.0% | 56.3%-74.5% | 6.14 |
| 2 | blend | 0.2 | 500.0 | random | 100 | 97 | 3 | 0 | 97.0% | 91.5%-99.0% | 6.64 |
| 3 | worst-case |  | 10000.0 | greedy | 100 | 66 | 34 | 0 | 66.0% | 56.3%-74.5% | 110.45 |
| 3 | worst-case |  | 10000.0 | random | 100 | 95 | 5 | 0 | 95.0% | 88.8%-97.8% | 137.93 |
| 3 | worst-case |  | 1000.0 | greedy | 100 | 66 | 34 | 0 | 66.0% | 56.3%-74.5% | 122.69 |
| 3 | worst-case |  | 1000.0 | random | 100 | 96 | 4 | 0 | 96.0% | 90.2%-98.4% | 147.46 |
| 3 | worst-case |  | 500.0 | greedy | 100 | 66 | 34 | 0 | 66.0% | 56.3%-74.5% | 126.70 |
| 3 | worst-case |  | 500.0 | random | 100 | 97 | 3 | 0 | 97.0% | 91.5%-99.0% | 156.71 |
| 3 | blend | 0.2 | 10000.0 | greedy | 100 | 82 | 18 | 0 | 82.0% | 73.3%-88.3% | 136.12 |
| 3 | blend | 0.2 | 10000.0 | random | 100 | 96 | 4 | 0 | 96.0% | 90.2%-98.4% | 151.06 |
| 3 | blend | 0.2 | 1000.0 | greedy | 100 | 82 | 18 | 0 | 82.0% | 73.3%-88.3% | 134.95 |
| 3 | blend | 0.2 | 1000.0 | random | 100 | 97 | 3 | 0 | 97.0% | 91.5%-99.0% | 151.64 |
| 3 | blend | 0.2 | 500.0 | greedy | 100 | 83 | 17 | 0 | 83.0% | 74.5%-89.1% | 135.50 |
| 3 | blend | 0.2 | 500.0 | random | 100 | 98 | 2 | 0 | 98.0% | 93.0%-99.4% | 142.52 |
