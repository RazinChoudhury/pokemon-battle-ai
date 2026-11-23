"""Reproducible comparisons. python3 experiments.py --games 20"""
import argparse
import csv
from pathlib import Path
from battle import State, Search, Greedy, RandomBot, play

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--games', type=int, default=20, help='Seeds per side, opponent, and depth')
    parser.add_argument('--depths', type=int, nargs='+', default=[1,2])
    parser.add_argument('--output-dir', default='results')
    args = parser.parse_args()
    if args.games < 1 or any(d < 1 for d in args.depths):
        parser.error('games and depths must be positive')
    folder = Path(__file__).parent / args.output_dir
    folder.mkdir(exist_ok=True)
    rows = []
    for depth in args.depths:
        for name, opponent in [('greedy', Greedy), ('random', RandomBot)]:
            for side in (0,1):
                for seed in range(args.games):
                    bots = [opponent(), opponent()]
                    bots[side] = Search(depth)
                    result = play(tuple(bots), seed=seed, state=State())
                    rows.append({'depth':depth, 'opponent':name, 'search_side':side, 'seed':seed,
                                 'result':'draw' if result['winner'] is None else ('win' if result['winner']==side else 'loss'),
                                 'decisions':result['decisions'], 'search_seconds':result['seconds'][side],
                                 'search_nodes':result['nodes'][side]})
                print(f'Completed depth={depth}, opponent={name}, side={side}', flush=True)
    with (folder/'battles.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    lines = ['# Experiment results', '', 'Identical three-Pokemon teams, all starting at 90 HP. Both sides tested.',
             'Draw means the 100-decision cap was reached. Replacement phases count as decisions.', '',
             '| Depth | Opponent | Battles | Wins | Losses | Draws | Win rate | Mean search ms/decision |',
             '|---|---|---|---|---|---|---|---|']
    for depth in args.depths:
        for name in ('greedy','random'):
            group = [r for r in rows if r['depth']==depth and r['opponent']==name]
            wins = sum(r['result']=='win' for r in group)
            losses = sum(r['result']=='loss' for r in group)
            draws = len(group)-wins-losses
            ms = 1000*sum(r['search_seconds'] for r in group)/sum(r['decisions'] for r in group)
            lines.append(f'| {depth} | {name} | {len(group)} | {wins} | {losses} | {draws} | {wins/len(group):.1%} | {ms:.2f} |')
    (folder/'summary.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))
