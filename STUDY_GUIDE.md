# Study guide: the code in presentation order

Read this next to the code. Line numbers refer to `battle.py` unless another file is named. If the code changes, the line numbers may shift; search for the function name instead.

## 1. Game rules: `damage` (line 51), `apply_action` (line 58), `outcomes` (line 82)

- Each side has **Pikachu, Squirtle and Bulbasaur**, all with 90 HP. Only one is active at a time.
- Each round, both players **pick a move secretly at the same time**:
  - **Strike:** 18 damage, always hits.
  - **Surge:** 34 damage, hits 70% of the time.
  - **Focus:** your next attack that hits does double damage.
  - **Switch:** bring in a teammate. It happens before attacks, so the newcomer takes the hit.
- **Types** go in a circle: electric beats water, water beats grass, grass beats electric (`ADVANTAGE`, line 16). A favorable matchup does x1.5 damage, an unfavorable one x0.75.
- **Speed** decides who attacks first. A Pokemon knocked out before its turn loses its move.
- When a Pokemon faints, its side picks a replacement while the other side waits (`replacements`, line 73; `waiting`, line 76).
- **`outcomes()` is the heart of the rules.** Give it the current position and both players' moves, and it returns *every possible result with its exact probability*. For example, both using Surge gives four results: both hit (49%), only one side hits (21% each way), both miss (9%).
- The real game and the AI's imagination use this **same function**. The only difference: the real game *rolls the dice once* (`step`, line 221), while the search *averages over all the outcomes*.

## 2. The state: `State` (line 20)

A position is just four things:

- six HP numbers (three per side),
- six Focus flags,
- which Pokemon is active on each side,
- who wins a Speed tie this round.

Names, Speed and moves never change, so they aren't stored (`ROSTER`, line 13). The goal state is "all three opposing HP values are 0" (`winner`, line 34). `actions()` (line 38) lists the legal moves: up to 5 per side.

## 3. The search tree: `Search.choose` (line 176)

Each battle round of lookahead has three layers:

1. **MAX node (AI):** try each of my moves and keep the best. That's the `max(...)` in `value()` (line 180).
2. **Opponent node:** for each of my moves, consider each opponent reply (`reply_values`, line 188). How these replies are combined depends on the opponent model (section 5).
3. **Chance node:** `outcomes()` gives the hit/miss results, and each one is weighted by its probability. That's the `sum(p * value(...))`.

Then it repeats one round deeper until it reaches the depth limit or the battle ends.

- **Depth = real battle rounds.** A forced replacement doesn't use up depth (the `remaining = ...` line inside `reply_values`).
- **Size of the tree:** at most 5 x 5 move pairs x hit/miss results per round, so roughly 36^depth branches. That's why depth 4 is about 16x slower than depth 3.
- **`lru_cache`:** the search remembers positions it has already scored, so it doesn't redo work.
- **Ties:** if two moves get the same score, the one with the higher plain average over all opponent replies wins (the `tie` line near the end of `choose`).

## 4. Evaluation at the cutoff: `heuristic` (line 116)

When the search stops looking ahead, it scores the position as **my team's score minus the opponent's**. A team's score is:

- total HP,
- plus 45 for each living Pokemon (a Pokemon still alive matters, not just HP),
- plus 10 for each living Pokemon with Focus ready.

A finished battle scores **+/-500** (`WIN_VALUE`, line 114), which is just above 435, the biggest gap possible between unfinished positions (3 x (90 + 45 + 10)). So a win always beats any unfinished position. The first version used 10000; that made no measurable difference to results but made scores hard to read.

These scores are *heuristic guesses*, not win probabilities.

## 5. Opponent models: `reply_weights` (line 163) and `combine` (line 173)

The only question here is: **how do we score the opponent layer?**

- **worst-case:** take the minimum over replies. This is classic minimax; it assumes the opponent is perfect.
- **random:** take a plain average over replies.
- **blend:** a weighted average. The Greedy-style reply (`greedy_action`, line 127) gets 80% plus its share of the remaining 20%; the other replies split the rest. With 5 legal replies: 0.8 + 0.2/5 = 84% for the predicted reply, 4% for each of the others.

The AI *never sees* the opponent's real choice; it only uses this guess.

**Bandit connection:** this is epsilon-greedy turned around. Instead of "I exploit my best arm 80% of the time and explore 20%", it's "I assume the opponent exploits its best-looking move most of the time, but keep 20% probability on anything else, so surprises aren't impossible." Epsilon was chosen once on practice seeds; it is not learned during play.

The **Model comparison** preset in the viewer (`scenarios.json`) is Round 10 of the seed-42 game: at depth 3, worst-case switches out because it expects a sure-hit Strike KO, while blend attacks because Greedy actually uses Surge, which misses 30% of the time.

`first_version_search` (line 208) keeps the original first version runnable so it can be compared fairly on the same seeds.

## 6. Results: `results_v2_heldout/summary.md`

- Tuned on practice seeds 0-99, tested on seeds 100-299, with 400 battles per setting.
- Against Greedy: **original 54.5% -> depth 3 with blend 88%** (95% range 84-91%).
- Neither change alone did much on the practice seeds. Together they work, because beating Greedy needs a three-round plan *and* trust that Greedy behaves predictably.
- Against Random, every version wins about 96%.
- **Main caveat:** blend wins partly because it *knows how the baseline behaves*. That's opponent modeling, not general Pokemon skill.

### Depth 2 vs 3 vs 4: `results_v3_depth4/summary.md` (new seeds 300-499, vs Greedy)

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

## Other files

- `demo.py`: the Tkinter viewer. `advance()` plays one decision with `step()` and prints the log; `load_example()` loads a preset and computes the AI's choice live.
- `cli.py`: the same battle in the terminal (`--depth`, `--model`, `--seed`, `--auto`).
- `experiments.py`: runs many battles in parallel and writes `battles.csv` and `summary.md` with 95% confidence intervals (`wilson()`).
- `test_battle.py`: checks the rules, the depth accounting, the opponent models, the presets, and that the first version still reproduces the seed-42 game.
