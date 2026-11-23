# Pokemon Battle AI

A solo CSE 352 project comparing probability-weighted lookahead against immediate-damage and random policies in simplified three-on-three battles.

## Run

Use Python 3.10 or newer. The simulator and experiments use only the standard library.

```bash
cd pokemon_battle_ai
python3 demo.py
```

The desktop viewer requires Tkinter. If Python reports that tkinter is missing, install a Python distribution with Tk support, such as the macOS installer from python.org. The terminal demo works independently of Tkinter.

```bash
python3 cli.py
python3 cli.py --auto --seed 42
python3 -m unittest -v
python3 experiments.py --games 100
```

In the viewer, choose depth 1, 2, or 3, select the baseline, and click Next round. Presets show a safe knockout, switching, and using Focus. The Switch and Focus presets automatically select depth 2. A new battle resets the random seed to 42. Running the same settings reproduces the battle.

## Game rules

Each side has Pikachu (electric, Speed 90), Squirtle (water, Speed 43), and Bulbasaur (grass, Speed 45), each with 90 HP. Both sides begin with Pikachu active. All HP, move sets, and boosts are visible. Each round both sides commit an action without seeing the other side's choice.

- Strike deals 18 base damage and always hits.
- Surge deals 34 base damage and hits with probability 0.7. Each attempt is independently sampled.
- Focus spends the action to double the next successful damaging attack. A miss preserves it, a hit consumes it, and it cannot stack. It stays attached to that Pokemon when switching.
- Switch changes to a living reserve and consumes the action. Switches happen before attacks, so the incoming Pokemon receives the attack. Both sides can switch.
- Attacks and Focus resolve by Speed. Equal Speed priority alternates between sides each completed round, initially favoring side 0.
- A Pokemon knocked out before its action loses that action. A side with a fainted active Pokemon chooses a living replacement in a separate decision phase. The other side waits during this phase. If both need replacements, both select privately. Replacements take no battle round, but consume one search-depth unit.
- Defeating all three opposing Pokemon wins. Experiments cap each battle at 100 joint decisions and count capped games as draws.

The damage values and type cycle are custom project rules. Electric beats water, water beats grass, and grass beats electric. Favorable matchups multiply damage by 1.5, unfavorable matchups by 0.75, and identical types by 1. Damage is rounded down after multiplication. These simplified rules make switching strategically relevant and keep the model small enough to inspect.

## What makes the agent intelligent

The agent evaluates immediate attacks, setup, and team preservation through the same simulator used for play. For example, Focus gives up the current attack in exchange for a future benefit. Switching can change which teammate takes damage and improve a matchup. Their value depends on the future state and possible opponent responses.

For every own action, the solver enumerates legal opponent actions. For each pair it generates the exact distribution of next states and calculates a probability-weighted continuation value. It takes the lowest value across opponent actions and chooses the own action with the largest such value.

This is an expectiminimax-style **pure-action maximin search with chance nodes** for simultaneous commitments. The opponent does not observe the chosen move in the actual battle. Taking a minimum across replies is a conservative planning assumption. The solver does not compute a mixed-strategy equilibrium and does not model the greedy opponent's actual policy. This mismatch can hurt performance against random or predictable opponents.

At depth zero the evaluation is the difference between team scores. Each team receives its total HP, 45 points per living Pokemon, and 10 points per living boosted Pokemon. Terminal wins/losses score +10000/-10000. Scores shown in the viewer are heuristic utilities, not win probabilities. A per-decision cache avoids recomputing identical states at the same remaining depth. Search ties select the first legal action.

## Search formulation and cost

A dynamic state contains six HP values, six boost flags, two active indices, and the alternating tie-priority side. Species, Speed, and move definitions are fixed. The goal is an opposing team knockout. Legal actions are attacks, Focus when unboosted, and living reserve switches, or forced replacement choices when fainted.

There are at most five actions per side, giving at most 25 joint action pairs. Strike/Focus/switch are deterministic; Surge has hit and miss branches. Before merging duplicates or stopping early, the current five-action rules have at most 36 resulting branches across all pairs: each side contributes at most six action/outcome options. Thus a loose uncached expansion bound is O(36^d). Real branching shrinks as Pokemon faint. A general bound for A actions per side and up to C chance outcomes per pair is O((A^2 C)^d). Caching reduces repeated work but retains states in memory.

## Evaluation

`experiments.py` runs Search at depths 1 and 2 against Greedy and Random over 100 seeds, with Search on each side. This produces 800 battles. Both sides have identical teams and starting HP. Side swapping balances initial tie priority. Seeds reproduce runs but different policies can consume random draws differently; these are not perfectly paired outcome trajectories.

Greedy selects the attack maximizing raw expected damage, including boosts and matchup multipliers. It does not cap damage at the target's remaining HP, voluntarily switch, or use Focus. When replacement is required, it chooses the reserve with the most HP. Random samples uniformly from legal actions, including switches and Focus.

A separate exploratory depth-3 run uses five seeds per side and opponent (20 battles), saved under `results_depth3/`. Its sample is much smaller and supports only tentative comparisons. Reproduce it with `python3 experiments.py --games 5 --depths 3 --output-dir results_depth3`.

See `results/summary.md` for measured results and `results/battles.csv` for every trial. Win rate includes draws in its denominator. Timing is total search time divided by search decisions and depends on the machine. Small differences should not be treated as proof of superiority. Experiments cover one fixed roster and initial setup, plus the separate explanatory presets.

## Files

- `battle.py` contains the game model, transitions, agents, and sampling.
- `demo.py` provides the desktop viewer.
- `cli.py` provides the terminal viewer.
- `experiments.py` produces raw results and their summary.
- `test_battle.py` checks stochastic transitions and game rules.
- `scenarios.json` contains selected explanation presets with their actual search scores.
- `REPORT_WORKSHEET.md` provides questions for your own final report.

## Bandit connection

The current solver enumerates branches. A future bandit-based alternative could allocate rollout samples to promising moves while continuing to explore uncertain choices. This would require defining rewards and evaluation budgets. No bandit algorithm is implemented or claimed in these results.

## Attribution and scope

The project idea and expectiminimax requirement come from the student's proposal and CSE 352 project instructions. Pokemon names and themes belong to their respective owners. This educational simulator uses original simplified rules and contains no official sprites or copied battle-engine code. The code was created with AI assistance and should be reviewed and understood before submission. Follow the instructor's report rule: write your analysis yourself using the actual experiments; AI polishing is allowed.
