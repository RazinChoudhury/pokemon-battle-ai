"""Rule checks for the shared simulator/search transition model."""
import random
import unittest
from dataclasses import replace
from battle import State, Action, Search, Greedy, actions, outcomes, winner, damage, step, waiting

class Rules(unittest.TestCase):
    def test_probabilities(self):
        branches = outcomes(State(), (Action('Surge'), Action('Surge')))
        self.assertAlmostEqual(sum(p for p, _ in branches), 1)
        self.assertEqual(len(branches), 4)
        self.assertEqual(sorted(round(p, 2) for p, _ in branches), [.09,.21,.21,.49])

    def test_speed_knockout_prevents_response(self):
        state = replace(State(), hp=(10,0,0,10,0,0))
        branches = outcomes(state, (Action('Strike'), Action('Strike')))
        self.assertEqual(branches[0][1].hp[0], 10)
        self.assertEqual(winner(branches[0][1]), 0)
        state = replace(state, tie_side=1)
        self.assertEqual(winner(outcomes(state, (Action('Strike'),Action('Strike')))[0][1]), 1)

    def test_switch_receives_attack(self):
        branches = outcomes(State(), (Action('Switch',1),Action('Strike')))
        result = branches[0][1]
        self.assertEqual(result.hp[0],90)
        self.assertEqual(result.active[0],1)
        self.assertEqual(result.hp[1],63)

    def test_boost_consumed_only_on_hit(self):
        state = replace(State(), boosted=(True,False,False,False,False,False))
        branches = outcomes(state, (Action('Surge'),Action('Focus')))
        hit = next(s for _,s in branches if s.hp[3]<90)
        miss = next(s for _,s in branches if s.hp[3]==90)
        self.assertFalse(hit.boosted[0])
        self.assertTrue(miss.boosted[0])
        self.assertNotIn(Action('Focus'), actions(state,0))

    def test_replacement_costs_no_attack(self):
        state = replace(State(), hp=(0,90,90,90,90,90))
        result = outcomes(state,(Action('Switch',1),Action('Surge')))[0][1]
        self.assertEqual(result.hp,state.hp)
        self.assertEqual(result.active,(1,0))

    def test_waiting_side_during_replacement(self):
        state = replace(State(), hp=(0,90,90,90,90,90))
        self.assertFalse(waiting(state,0))   # side 0 must choose a replacement
        self.assertTrue(waiting(state,1))    # side 1's action is ignored
        self.assertFalse(waiting(State(),0)) # normal round: nobody waits
        # Whatever the waiting side picks, the result is identical.
        results = {outcomes(state,(Action('Switch',1),a)) for a in actions(state,1)}
        self.assertEqual(len(results),1)

    def test_search_finds_safe_knockout(self):
        state = replace(State(), hp=(30,0,0,10,0,0))
        selected,_ = Search(2).choose(state,0,random.Random(0))
        self.assertEqual(selected.kind,'Strike')
        self.assertEqual(Greedy().choose(state,0,random.Random(0))[0].kind,'Surge')

    def test_replacement_does_not_use_depth(self):
        # AI must replace. With depth 1, the search should still look one real round
        # past the replacement; the old accounting stopped right after it.
        state = replace(State(), hp=(0,90,90,0,90,90), active=(0,1))
        new, old = Search(1), Search(1, replacement_uses_depth=True)
        new_scores = dict(new.choose(state,0,None)[1]['scores'])
        old_scores = dict(old.choose(state,0,None)[1]['scores'])
        self.assertGreater(new.nodes, old.nodes)
        # Old accounting sees no attacks, so it cannot tell the two choices apart.
        self.assertEqual(old_scores['Switch to Squirtle'], old_scores['Switch to Bulbasaur'])
        # New accounting sees that grass Bulbasaur is weak to the opposing water Squirtle.
        self.assertGreater(new_scores['Switch to Squirtle'], new_scores['Switch to Bulbasaur'])

    def test_tie_break_prefers_better_chances(self):
        # Seed-42 final position: 6-HP Focused Squirtle vs faster 56-HP Bulbasaur.
        # Both attacks lose in the worst case; only Surge (102 dmg) can still win.
        state = replace(State(), hp=(0,6,0,0,0,56), active=(1,2),
                        boosted=(False,True,False,False,False,False))
        self.assertEqual(Search(2).choose(state,0,None)[0].kind,'Surge')

    def test_opponent_models(self):
        state = State()
        for model in ('worst-case', 'random', 'blend'):
            replies, weights = Search(2, opponent=model).reply_weights(state, 0)
            self.assertEqual(len(replies), 5)
            if weights is not None:
                self.assertAlmostEqual(sum(weights), 1)
        replies, weights = Search(2, opponent='blend', epsilon=0.2).reply_weights(state, 0)
        # Greedy's predicted reply (Surge) gets 0.8 + 0.2/5; the rest get 0.2/5 each.
        self.assertAlmostEqual(dict(zip(replies, weights))[Action('Surge')], 0.84)
        with self.assertRaises(ValueError):
            Search(2, opponent='nonsense')

    def test_blend_exploits_greedy_in_seed42_round10(self):
        # 6-HP Focused Squirtle vs faster 90-HP Bulbasaur. Worst-case assumes a sure
        # Strike KO and switches out; Greedy actually uses Surge (30% miss), and
        # the exact solver says staying in to attack is far better (0.76 vs 0.58).
        state = replace(State(), hp=(0,6,90,0,0,90), active=(1,2),
                        boosted=(False,True,False,False,False,False))
        self.assertEqual(Search(2).choose(state,0,None)[0].kind, 'Switch')
        self.assertIn(Search(2, opponent='blend').choose(state,0,None)[0].kind, ('Strike','Surge'))

    def test_win_value_beats_any_unfinished_position(self):
        from battle import heuristic, WIN_VALUE
        best = replace(State(), boosted=(True,)*3 + (False,)*3, hp=(90,90,90,1,0,0))
        self.assertLess(heuristic(best,0), WIN_VALUE)
        self.assertGreater(heuristic(best,0), 435 - 200)  # sanity: near the bound

    def test_first_version_reproduces_original_seed42_game(self):
        # Scores the original code printed for seed 42, depth 2 (see handoff screenshots).
        from battle import first_version_search
        # Keys are 1-based decision numbers (replacement phases count as decisions).
        expected = {11: [('Strike', 125.0), ('Surge', 4953.193), ('Focus', 7021.69), ('Switch to Bulbasaur', 74.2)],
                    17: [('Strike', -10000.0), ('Surge', -10000.0)]}
        state, rng, picks = State(), random.Random(42), []
        while winner(state) is None:
            state, choices = step(state, (first_version_search(2), Greedy()), rng)
            picks.append(choices[0])
        self.assertEqual(len(picks), 17)
        self.assertEqual(winner(state), 1)
        for index, scores in expected.items():
            self.assertEqual(picks[index-1][1]['scores'], scores)

    def test_viewer_presets_show_their_named_action(self):
        import json
        from pathlib import Path
        data = json.loads((Path(__file__).parent / 'scenarios.json').read_text())
        for name, d in data.items():
            if name == 'Model comparison':
                continue
            state = replace(State(), hp=tuple(d['hp']), active=tuple(d['active']),
                            boosted=tuple(d['boosted']), tie_side=d['tie_side'])
            for model in ('worst-case', 'blend'):
                for depth in (2, 3):
                    self.assertEqual(Search(depth, opponent=model).choose(state,0,None)[0].kind, name)

    def test_model_comparison_preset_disagrees_at_depth3(self):
        import json
        from pathlib import Path
        d = json.loads((Path(__file__).parent / 'scenarios.json').read_text())['Model comparison']
        state = replace(State(), hp=tuple(d['hp']), active=tuple(d['active']),
                        boosted=tuple(d['boosted']), tie_side=d['tie_side'])
        self.assertEqual(Search(3, opponent='worst-case').choose(state,0,None)[0].kind, 'Switch')
        self.assertEqual(Search(3, opponent='blend').choose(state,0,None)[0].kind, 'Surge')

    def test_sampled_outcomes_follow_distribution(self):
        # A fixed seed gives a reproducible frequency check, with generous tolerance.
        rng = random.Random(10)
        class Fixed:
            def choose(self,state,side,rng):
                return Action('Surge' if side==0 else 'Focus'), {}
        hits = sum(step(State(), (Fixed(),Fixed()),rng)[0].hp[3]<90 for _ in range(1000))
        self.assertTrue(650 < hits < 750)

    def test_reachable_invariants(self):
        from battle import RandomBot
        for seed in range(10):
            state,rng = State(),random.Random(seed)
            for _ in range(100):
                if winner(state) is not None:
                    break
                state,_ = step(state,(RandomBot(),RandomBot()),rng)
                self.assertTrue(all(0<=hp<=90 for hp in state.hp))
                self.assertTrue(all(0<=i<3 for i in state.active))

if __name__=='__main__':
    unittest.main()
