"""Reproducible comparisons with 95% confidence intervals.

Example (held-out evaluation):
    python3.14 experiments.py --seed-start 100 --games 200 --depths 2 3 \
        --models worst-case random blend --output-dir results_v2

Each configuration plays `games` seeds with the search AI on side 0 and again on
side 1 (so 2 * games battles). Games run in parallel; each game is seeded on its
own, so results do not depend on the number of worker processes.
"""
import argparse
import csv
import math
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from battle import State, Search, Greedy, RandomBot, play, OPPONENT_MODELS, WIN_VALUE, first_version_search

PROTECTED = {'results', 'results_depth3'}  # original first-version evidence
BASELINES = {'greedy': Greedy, 'random': RandomBot}

def wilson(wins, n, z=1.96):
    """95% Wilson score interval for a win rate (works well near 0% or 100%)."""
    if n == 0:
        return 0.0, 0.0
    p = wins / n
    centre = (p + z*z/(2*n)) / (1 + z*z/n)
    half = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
    return centre - half, centre + half

def run_game(job):
    depth, model, epsilon, win_value, baseline, side, seed = job
    bots = [BASELINES[baseline](), BASELINES[baseline]()]
    bots[side] = (first_version_search(depth) if model == 'v1-original'
                  else Search(depth, opponent=model, epsilon=epsilon, win_value=win_value))
    result = play(tuple(bots), seed=seed, state=State())
    outcome = 'draw' if result['winner'] is None else ('win' if result['winner'] == side else 'loss')
    return {'depth': depth, 'model': model, 'epsilon': epsilon if model == 'blend' else '',
            'win_value': win_value, 'opponent': baseline, 'search_side': side, 'seed': seed,
            'result': outcome, 'decisions': result['decisions'],
            'search_seconds': result['seconds'][side], 'search_nodes': result['nodes'][side]}

def summarize(rows, keys):
    lines = ['| Depth | Model | Epsilon | Win value | Opponent | Battles | Wins | Losses | Draws | Win rate | 95% CI | ms/decision |',
             '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for key in keys:
        group = [r for r in rows if (r['depth'], r['model'], r['epsilon'], r['win_value'], r['opponent']) == key]
        n = len(group)
        wins = sum(r['result'] == 'win' for r in group)
        losses = sum(r['result'] == 'loss' for r in group)
        low, high = wilson(wins, n)
        ms = 1000*sum(r['search_seconds'] for r in group)/max(1, sum(r['decisions'] for r in group))
        lines.append(f'| {key[0]} | {key[1]} | {key[2]} | {key[3]} | {key[4]} | {n} | {wins} | {losses} | '
                     f'{n-wins-losses} | {wins/n:.1%} | {low:.1%}-{high:.1%} | {ms:.2f} |')
    return lines

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--games', type=int, default=20, help='Seeds per side, per configuration')
    parser.add_argument('--seed-start', type=int, default=100,
                        help='First seed. Seeds 0-99 are practice/tuning seeds; use 100+ for final numbers.')
    parser.add_argument('--depths', type=int, nargs='+', default=[2, 3])
    parser.add_argument('--models', nargs='+', default=list(OPPONENT_MODELS),
                        choices=list(OPPONENT_MODELS) + ['v1-original'],
                        help="'v1-original' = the unmodified first version, for before/after comparison")
    parser.add_argument('--epsilons', type=float, nargs='+', default=[0.2], help='Blend model epsilon(s)')
    parser.add_argument('--win-values', type=float, nargs='+', default=[WIN_VALUE])
    parser.add_argument('--opponents', nargs='+', default=['greedy', 'random'], choices=list(BASELINES))
    parser.add_argument('--workers', type=int, default=os.cpu_count())
    parser.add_argument('--output-dir', required=True)
    args = parser.parse_args()
    if args.games < 1 or any(d < 1 for d in args.depths):
        parser.error('games and depths must be positive')
    if args.output_dir.strip('/') in PROTECTED:
        parser.error(f'{args.output_dir} holds the original baseline results; choose a new folder')
    folder = Path(__file__).parent / args.output_dir
    folder.mkdir(exist_ok=True)

    keys, jobs = [], []
    for depth in args.depths:
        for model in args.models:
            for epsilon in (args.epsilons if model == 'blend' else ['']):
                for win_value in ([10000] if model == 'v1-original' else args.win_values):
                    for baseline in args.opponents:
                        keys.append((depth, model, epsilon, win_value, baseline))
                        for side in (0, 1):
                            for seed in range(args.seed_start, args.seed_start + args.games):
                                jobs.append((depth, model, epsilon or 0.0, win_value, baseline, side, seed))
    print(f'{len(jobs)} battles, {args.workers} workers, seeds {args.seed_start}-{args.seed_start+args.games-1}', flush=True)
    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(run_game, jobs, chunksize=4))

    with (folder/'battles.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    lines = ['# Experiment results', '',
             f'Seeds {args.seed_start}-{args.seed_start+args.games-1}, search AI tested on both sides. '
             'Identical three-Pokemon teams, all starting at 90 HP.',
             'Depth counts real battle rounds (forced replacements are free). '
             'Draw = 100-decision cap reached. 95% CI = Wilson score interval.', ''] + summarize(rows, keys)
    (folder/'summary.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))
