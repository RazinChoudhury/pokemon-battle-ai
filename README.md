# Pokemon Battle AI

A solo CSE 352 project comparing probability-weighted lookahead against immediate-damage and random policies in simplified three-on-three battles.

**Play it in the browser:** https://razinchoudhury.github.io/pokemon-battle-ai/ (battle viewer, plus an [About page](https://razinchoudhury.github.io/pokemon-battle-ai/about.html) with the project write-up). The site lives in `docs/`. The browser version is a JavaScript port of `battle.py`; `test_web_port.py` checks that both make identical decisions.

## Run

Use Python 3.10 or newer. The simulator and experiments use only the standard library.

```bash
cd pokemon_battle_ai
python3.14 demo.py
```

The desktop viewer requires Tkinter. If Python reports that tkinter is missing, install a Python distribution with Tk support, such as the macOS installer from python.org. The terminal demo works independently of Tkinter.

```bash
python3.14 cli.py
python3.14 cli.py --auto --seed 42 --depth 3 --model blend
python3.14 -m unittest -v
python3.14 experiments.py --seed-start 100 --games 200 --depths 2 3 --models v1-original worst-case random blend --output-dir results_v2_heldout
```

In the viewer, choose depth 1-4 (default 3), what the AI assumes about its opponent (worst-case, random, or blend; default blend), the actual baseline, and click Next round. The CLI uses the same defaults (`--depth`, `--model`). The Model comparison preset is Round 10 of the seed-42 game, where worst-case and blend pick different moves at depth 3. During a forced replacement the side that is not replacing is shown as waiting. Presets show a safe knockout, switching, and using Focus. The presets compute the AI's choice live with the current settings. A new battle resets the random seed to 42. Running the same settings reproduces the battle.

## Game rules

Each side has Pikachu (electric, Speed 90), Squirtle (water, Speed 43), and Bulbasaur (grass, Speed 45), each with 90 HP. Both sides begin with Pikachu active. All HP, move sets, and boosts are visible. Each round both sides commit an action without seeing the other side's choice.

- Strike deals 18 base damage and always hits.
- Surge deals 34 base damage and hits with probability 0.7. Each attempt is independently sampled.
- Focus spends the action to double the next successful damaging attack. A miss preserves it, a hit consumes it, and it cannot stack. It stays attached to that Pokemon when switching.
- Switch changes to a living reserve and consumes the action. Switches happen before attacks, so the incoming Pokemon receives the attack. Both sides can switch.
- Attacks and Focus resolve by Speed. Equal Speed priority alternates between sides each completed round, initially favoring side 0.
- A Pokemon knocked out before its action loses that action. A side with a fainted active Pokemon chooses a living replacement in a separate decision phase. The other side waits during this phase. If both need replacements, both select privately. Replacements take no battle round and, in the current search, do not use up search depth (the first version counted them as a depth level).
- Defeating all three opposing Pokemon wins. Experiments cap each battle at 100 joint decisions and count capped games as draws.

The damage values and type cycle are custom project rules. Electric beats water, water beats grass, and grass beats electric. Favorable matchups multiply damage by 1.5, unfavorable matchups by 0.75, and identical types by 1. Damage is rounded down after multiplication. These simplified rules make switching strategically relevant and keep the model small enough to inspect.

## What makes the agent intelligent

The agent evaluates immediate attacks, setup, and team preservation through the same simulator used for play. For example, Focus gives up the current attack in exchange for a future benefit. Switching can change which teammate takes damage and improve a matchup. Their value depends on the future state and possible opponent responses.

The search tree has three kinds of layers per battle round:

1. **MAX**: the AI's own action (it picks the best).
2. **Opponent**: the opponent's action. How this layer is scored is the *opponent model*:
   - `worst-case`: a MIN node. Assume the reply that is worst for the AI (pure-action maximin, the first version's only option).
   - `random`: a chance node. Every legal reply is equally likely.
   - `blend`: a chance node. Predict the Greedy-style reply (highest expected immediate damage) with probability 1 - epsilon, and spread epsilon (default 0.2) evenly over all legal replies, so unexpected moves are never treated as impossible.
3. **Chance**: Surge hits with probability 0.7, misses with 0.3. Results are averaged with these probabilities.

The search never sees the opponent's real choice; it only uses the model. Simultaneous moves are handled by evaluating each own action against every opposing reply. The solver does not compute a mixed-strategy equilibrium.

`depth` counts real battle rounds. A forced replacement is an extra decision that does not use up depth. When two actions get the same score, the one with the higher plain average over all opposing replies is chosen (the first version picked whichever was listed first).

At the depth limit the evaluation is the difference between team scores. Each team receives its total HP, 45 points per living Pokemon, and 10 points per living boosted Pokemon. A won battle scores +500 and a lost one -500: the largest possible gap between unfinished positions is 3 x (90 + 45 + 10) = 435, so 500 is just enough for a win to beat any unfinished position (the first version used 10000; this made no measurable difference to results but made scores hard to read). Scores shown in the viewer are heuristic utilities, not win probabilities. A per-decision cache avoids recomputing identical states at the same remaining depth.

### Connection to bandits (epsilon-greedy)

The blend model uses the same idea as epsilon-greedy from the multi-armed bandit material, but for *predicting* the opponent instead of *choosing* our own move. In epsilon-greedy, an agent takes the arm that currently looks best with probability 1 - epsilon and explores a uniformly random arm with probability epsilon. The blend model assumes the opponent behaves like that: with probability 1 - epsilon it plays its "best-looking" (Greedy) reply, and with probability epsilon it plays any legal reply uniformly. So epsilon measures how much the AI distrusts its own prediction. With epsilon = 0 it fully trusts the prediction; with epsilon = 1 it becomes the `random` model. The bandit trade-off appears as a modeling trade-off: trusting the prediction exploits Greedy's habits, while keeping some probability on other replies hedges against an opponent who does not behave as predicted. Unlike a bandit agent, the search does not learn epsilon from rewards during play; epsilon = 0.2 was chosen once on practice seeds. Learning it online (for example, updating the prediction from the opponent's observed moves) would be a natural bandit-style extension and is not implemented.

## Search formulation and cost

A dynamic state contains six HP values, six boost flags, two active indices, and the alternating tie-priority side. Species, Speed, and move definitions are fixed. The goal is an opposing team knockout. Legal actions are attacks, Focus when unboosted, and living reserve switches, or forced replacement choices when fainted.

There are at most five actions per side, giving at most 25 joint action pairs. Strike/Focus/switch are deterministic; Surge has hit and miss branches. Before merging duplicates or stopping early, the current five-action rules have at most 36 resulting branches across all pairs: each side contributes at most six action/outcome options. Thus a loose uncached expansion bound is O(36^d). Real branching shrinks as Pokemon faint. A general bound for A actions per side and up to C chance outcomes per pair is O((A^2 C)^d). Caching reduces repeated work but retains states in memory.

## Evaluation

Seeds 0-99 are **practice seeds**: they were used for diagnosis and tuning (`results_dev_epsilon/` chose epsilon = 0.2 on seeds 0-49; `results_dev_winvalue/` tested the win value on seeds 50-99). Final numbers use **held-out seeds 100-299**, never used for tuning, with the search AI on each side (400 battles per row). 95% CI is the Wilson score interval. Full data: `results_v2_heldout/`.

`v1-original` is the unmodified first version (worst-case, replacement uses depth, win 10000, first-listed tie-break), rerun on the same held-out seeds for a fair before/after comparison.

| Depth | AI assumes | vs Greedy | 95% CI | vs Random | ms/decision (vs Greedy) |
|---|---|---|---|---|---|
| 2 | v1-original | 54.5% | 49.6-59.3% | 96.0% | 3.9 |
| 2 | worst-case | 57.8% | 52.9-62.5% | 97.2% | 5.7 |
| 2 | random | 65.2% | 60.5-69.8% | 95.8% | 5.7 |
| 2 | blend (eps 0.2) | 67.2% | 62.5-71.7% | 96.8% | 6.4 |
| 3 | v1-original | 59.2% | 54.4-64.0% | 95.8% | 86 |
| 3 | worst-case | 66.8% | 62.0-71.2% | 97.5% | 133 |
| 3 | random | 65.2% | 60.5-69.8% | 96.0% | 121 |
| 3 | **blend (eps 0.2)** | **88.0%** | **84.4-90.8%** | 96.2% | 144 |

Main findings:
- Depth 3 with the blend model is the only clearly large gain against Greedy (88% vs 54.5% for the first version on the same seeds). On the practice seeds, depth alone (worst-case or random at depth 3) and the blend model alone at depth 2 gave much smaller gains. Beating Greedy needs a plan of about three rounds that relies on Greedy's habits (it always attacks and never checks the target's remaining HP).
- Against Random, every version wins about 96-97%; differences there are within noise. The blend model did not become fragile when its Greedy prediction was wrong.
- The win/loss value (10000 vs 500) had no measurable effect.
- The blend model uses knowledge of how the baseline behaves. Its advantage is therefore partly opponent modeling, not general Pokemon skill.

Caveats: the held-out seeds happened to be easier for the first version than the original seeds 0-99 (54.5% vs the 47.5% in `results/`), so only compare rows run on the same seeds. Seeds reproduce runs, but different policies consume random draws differently, so trajectories are not perfectly paired. All battles use one fixed roster and starting position. Timing depends on the machine.

### Depth 2 vs 3 vs 4 (new seeds 300-499, vs Greedy)

A separate run on fresh seeds 300-499 (400 battles per row; not used for any tuning) compares search depth. Full data: `results_v3_depth4/`.

| Depth | AI assumes | Win rate vs Greedy | 95% CI | Avg decision time |
|---|---|---|---|---|
| 2 | worst-case | 54.5% | 49.6-59.3% | 6 ms |
| 2 | blend (eps 0.2) | 66.5% | 61.7-70.9% | 6 ms |
| 3 | worst-case | 59.5% | 54.6-64.2% | 120 ms |
| 3 | blend (eps 0.2) | **91.0%** | 87.8-93.4% | 136 ms |
| 4 | worst-case | 71.8% | 67.1-75.9% | 1.80 s |
| 4 | blend (eps 0.2) | 87.2% | 83.6-90.2% | 2.09 s |

- Blend: depth 3 to depth 4 brings no gain (91.0% vs 87.2%; the intervals overlap) at about 15x the time per decision. Depth 3 is the best accuracy/cost trade-off, which is why it is the default.
- Worst-case keeps improving with depth (54.5% -> 59.5% -> 71.8%) but stays well below blend: deeper search partly makes up for a pessimistic opponent model, but not fully.
- Decision times were measured with 18 games running in parallel on one machine, so they are higher than for a single game; compare them with each other, not as absolute numbers.

The original first-version results are preserved unchanged in `results/` (depths 1-2, seeds 0-99) and `results_depth3/` (depth 3, seeds 0-4).

Greedy selects the attack maximizing raw expected damage, including boosts and matchup multipliers. It does not cap damage at the target's remaining HP, voluntarily switch, or use Focus. When replacement is required, it chooses the reserve with the most HP. Random samples uniformly from legal actions, including switches and Focus.

## Files

- `battle.py` contains the game model, transitions, agents, and sampling.
- `demo.py` provides the desktop viewer.
- `cli.py` provides the terminal viewer.
- `experiments.py` produces raw results and their summary, in parallel, with 95% confidence intervals. It refuses to overwrite the original `results/` folders.
- `test_battle.py` checks stochastic transitions and game rules.
- `docs/` is the browser version: `index.html` (battle viewer), `about.html` (project write-up), `battle.js` (rules and search, ported from `battle.py`), `app.js` (viewer).
- `test_web_port.py` checks that `docs/battle.js` matches `battle.py` (needs Node.js; skipped otherwise).
- `scenarios.json` contains the Switch and Focus viewer presets (the viewer computes the AI's choice live with the current settings).
- `REPORT_WORKSHEET.md` is the outline used while planning the write-up.

## References

- S. Russell and P. Norvig, *Artificial Intelligence: A Modern Approach*, 4th ed., Chapter 5: minimax, expectiminimax, depth-limited search, evaluation functions, the horizon effect.
- R. Sutton and A. Barto, *Reinforcement Learning: An Introduction*, 2nd ed., Chapter 2: multi-armed bandits and epsilon-greedy.
- E. B. Wilson, "Probable inference, the law of succession, and statistical inference," *Journal of the American Statistical Association*, 1927: the confidence intervals in the results.
- CSE 352 lecture material on game trees, expectiminimax and bandits (Prof. Yifan Sun, Stony Brook University, Fall 2026).

## Attribution

Pokemon names belong to their respective owners. This is a non-commercial class project with original simplified rules and artwork; it contains no official sprites or copied battle-engine code. The code was written with help from AI coding tools.
