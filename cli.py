"""A terminal demo that works without a desktop display."""
import argparse
import random
from battle import State, Search, Greedy, step, winner

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--depth', type=int, default=2)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--auto', action='store_true')
    args=parser.parse_args()
    if args.depth<1:
        parser.error('depth must be positive')
    state,rng=State(),random.Random(args.seed)
    for decision in range(100):
        if winner(state) is not None:
            break
        if not args.auto:
            input('Press Enter for next decision...')
        state,choices=step(state,(Search(args.depth),Greedy()),rng)
        print(f'Decision {decision+1}: AI {choices[0][0]} | Greedy {choices[1][0]}')
        print(f'HP {state.hp} | active indices {state.active} | boosts {state.boosted}')
        print('AI scores', choices[0][1]['scores'])
    print('Result:', 'draw at cap' if winner(state) is None else ('AI wins' if winner(state)==0 else 'Greedy wins'))
