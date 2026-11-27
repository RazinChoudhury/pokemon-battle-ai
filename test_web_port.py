"""Checks that the browser port (docs/battle.js) matches battle.py exactly.

Run with: python3 -m unittest test_web_port -v   (needs Node.js; skipped otherwise)
"""
import json
import random
import shutil
import subprocess
import unittest
from pathlib import Path

from battle import (State, Search, RandomBot, Greedy, actions, outcomes, greedy_action,
                    heuristic, step, winner, OPPONENT_MODELS)

ROOT = Path(__file__).parent
NODE = shutil.which('node')

NODE_SCRIPT = r"""
const B = require(process.argv[1]);
const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const out = cases.map(c => {
  const s = B.makeState(c.state);
  const result = {
    actions: B.actions(s, c.side).map(B.actionName),
    greedy: B.actionName(B.greedyAction(s, c.side)),
    heuristic: B.heuristic(s, c.side),
    outcomes: c.pair ? B.outcomes(s, c.pair.map(a => B.action(a.kind, a.target)))
                         .map(([p, n]) => [p, n.hp, n.boosted, n.active, n.tie_side]) : null,
  };
  if (c.depth) {
    const r = new B.Search(c.depth, c.model).choose(s, c.side);
    result.choice = B.actionName(r.action);
    result.scores = r.scores.map(x => [x.name, x.score]);
    result.nodes = r.nodes;
  }
  return result;
});
process.stdout.write(JSON.stringify(out));
"""


def collect_states(count, seed):
    """Positions reached in random and greedy games, so replacements, boosts and
    late-game states are all covered."""
    rng = random.Random(seed)
    seen, states = set(), []
    for game in range(200):
        state = State()
        bots = (RandomBot(), Greedy() if game % 2 else RandomBot())
        game_rng = random.Random(seed * 1000 + game)
        while winner(state) is None and len(states) < count:
            if state not in seen and rng.random() < 0.5:
                seen.add(state)
                states.append(state)
            state, _ = step(state, bots, game_rng)
        if len(states) >= count:
            break
    return states


def as_dict(state):
    return {'hp': list(state.hp), 'boosted': list(state.boosted),
            'active': list(state.active), 'tie_side': state.tie_side}


@unittest.skipIf(NODE is None, 'Node.js is not installed')
class WebPortMatchesPython(unittest.TestCase):
    def run_node(self, cases):
        output = subprocess.run([NODE, '-e', NODE_SCRIPT, str(ROOT / 'docs' / 'battle.js')],
                                input=json.dumps(cases), capture_output=True, text=True, check=True)
        return json.loads(output.stdout)

    def test_rules_match(self):
        cases, expected = [], []
        for state in collect_states(150, seed=1):
            for side in (0, 1):
                mine, theirs = actions(state, side), actions(state, 1 - side)
                pair = (mine[0], theirs[-1]) if side == 0 else (theirs[-1], mine[0])
                cases.append({'state': as_dict(state), 'side': side,
                              'pair': [{'kind': a.kind, 'target': a.target} for a in pair]})
                expected.append((state, side, pair))
        for (state, side, pair), got in zip(expected, self.run_node(cases)):
            self.assertEqual(got['actions'], [str(a) for a in actions(state, side)])
            self.assertEqual(got['greedy'], str(greedy_action(state, side)))
            self.assertEqual(got['heuristic'], heuristic(state, side))
            want = [[p, list(n.hp), list(n.boosted), list(n.active), n.tie_side]
                    for p, n in outcomes(state, pair)]
            self.assertEqual(len(got['outcomes']), len(want))
            for g, w in zip(got['outcomes'], want):
                self.assertAlmostEqual(g[0], w[0], places=12)
                self.assertEqual(g[1:], w[1:])

    def test_search_matches(self):
        cases, expected = [], []
        states = collect_states(24, seed=2)
        for i, state in enumerate(states):
            for model in OPPONENT_MODELS:
                for depth in ((1, 2, 3) if i < 8 else (1, 2)):
                    side = i % 2
                    cases.append({'state': as_dict(state), 'side': side, 'depth': depth, 'model': model})
                    expected.append((state, side, depth, model))
        for (state, side, depth, model), got in zip(expected, self.run_node(cases)):
            search = Search(depth, opponent=model)
            choice, details = search.choose(state, side, None)
            label = f'{model} depth {depth} side {side} {state}'
            self.assertEqual(got['choice'], str(choice), label)
            self.assertEqual(got['nodes'], details['nodes'], label)
            for (gn, gv), (wn, wv) in zip(got['scores'], details['scores']):
                self.assertEqual(gn, wn, label)
                self.assertAlmostEqual(gv, wv, delta=0.0006, msg=label)  # Python rounds to 3 places


if __name__ == '__main__':
    unittest.main()
