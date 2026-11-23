"""Simplified team battles. All rules are defined here and shared by search and play."""
from dataclasses import dataclass, replace
from functools import lru_cache
import random
import time

@dataclass(frozen=True)
class Pokemon:
    name: str
    element: str
    speed: int

ROSTER = (Pokemon('Pikachu', 'electric', 90), Pokemon('Squirtle', 'water', 43),
          Pokemon('Bulbasaur', 'grass', 45))
# Custom project balance, not the official Pokemon type chart.
ADVANTAGE = {('electric', 'water'), ('water', 'grass'), ('grass', 'electric')}
MOVES = ('Strike', 'Surge', 'Focus')

@dataclass(frozen=True)
class State:
    hp: tuple = (90, 90, 90, 90, 90, 90)
    boosted: tuple = (False,) * 6
    active: tuple = (0, 0)
    tie_side: int = 0

@dataclass(frozen=True)
class Action:
    kind: str
    target: int = -1

    def __str__(self):
        return f'Switch to {ROSTER[self.target].name}' if self.kind == 'Switch' else self.kind

def winner(state):
    alive = [any(state.hp[side * 3:side * 3 + 3]) for side in (0, 1)]
    return None if all(alive) else (0 if alive[0] else 1)

def actions(state, side):
    if winner(state) is not None:
        return ()
    current = side * 3 + state.active[side]
    switches = tuple(Action('Switch', i) for i in range(3)
                     if i != state.active[side] and state.hp[side * 3 + i] > 0)
    if state.hp[current] == 0:
        return switches
    moves = (Action('Strike'), Action('Surge'))
    if not state.boosted[current]:
        moves += (Action('Focus'),)
    return moves + switches

def damage(state, side, move):
    own = side * 3 + state.active[side]
    other = (1 - side) * 3 + state.active[1 - side]
    pair = (ROSTER[state.active[side]].element, ROSTER[state.active[1-side]].element)
    multiplier = 1.5 if pair in ADVANTAGE else (0.75 if pair[::-1] in ADVANTAGE else 1)
    return int((18 if move == 'Strike' else 34) * multiplier * (2 if state.boosted[own] else 1))

def apply_action(state, side, action, hit):
    hp, boosts, active = list(state.hp), list(state.boosted), list(state.active)
    own = side * 3 + active[side]
    other = (1-side) * 3 + active[1-side]
    if hp[own] == 0:
        return state
    if action.kind == 'Switch':
        active[side] = action.target
    elif action.kind == 'Focus':
        boosts[own] = True
    elif hit:
        hp[other] = max(0, hp[other] - damage(state, side, action.kind))
        boosts[own] = False
    return replace(state, hp=tuple(hp), boosted=tuple(boosts), active=tuple(active))

def replacements(state):
    return tuple(side for side in (0, 1) if state.hp[side*3 + state.active[side]] == 0)

def waiting(state, side):
    """True when this side has no real decision: the other side is replacing a
    fainted Pokemon. Its chosen action is ignored by outcomes()."""
    forced = replacements(state)
    return bool(forced) and side not in forced

def outcomes(state, pair):
    """Exact distribution for one joint decision, including forced replacements."""
    if any(pair[s] not in actions(state, s) for s in (0, 1)):
        raise ValueError('Illegal action')
    forced = replacements(state)
    if forced:
        active = list(state.active)
        for side in forced:
            active[side] = pair[side].target
        return ((1.0, replace(state, active=tuple(active))),)
    # Switches resolve before attacks. Equal Speed alternates priority each round.
    order = sorted((0, 1), key=lambda s: (pair[s].kind != 'Switch',
                   -ROSTER[state.active[s]].speed, s != state.tie_side))
    branches = [(1.0, state)]
    for side in order:
        expanded = []
        for probability, current in branches:
            if winner(current) is not None or current.hp[side*3 + current.active[side]] == 0:
                expanded.append((probability, current))
                continue
            possibilities = ((0.7, True), (0.3, False)) if pair[side].kind == 'Surge' else ((1.0, True),)
            for chance, hit in possibilities:
                expanded.append((probability * chance, apply_action(current, side, pair[side], hit)))
        branches = expanded
    merged = {}
    for probability, current in branches:
        current = replace(current, tie_side=1-state.tie_side)
        merged[current] = merged.get(current, 0) + probability
    return tuple((p, s) for s, p in merged.items())

def heuristic(state, side):
    result = winner(state)
    if result is not None:
        return 10000 if result == side else -10000
    def team_score(team):
        indices = range(team*3, team*3+3)
        return sum(state.hp[i] + 45*(state.hp[i] > 0) + 10*(state.boosted[i] and state.hp[i] > 0) for i in indices)
    return team_score(side) - team_score(1-side)

class Search:
    """Pure-action maximin with chance nodes for simultaneous hidden choices.

    This expectiminimax variant evaluates the worst opposing action for each
    candidate. It does not reveal the actual opponent choice or solve mixed strategies.
    """
    def __init__(self, depth=2, replacement_uses_depth=False):
        # depth = number of real battle rounds to look ahead. A forced replacement
        # is a free extra decision and does not use up depth (unless the original
        # first-version accounting is requested for comparison).
        self.depth = depth
        self.replacement_uses_depth = replacement_uses_depth
        self.nodes = 0

    def choose(self, state, side, rng):
        start = time.perf_counter()
        self.nodes = 0
        @lru_cache(maxsize=None)
        def value(current, depth):
            self.nodes += 1
            if winner(current) is not None or depth == 0:
                return heuristic(current, side)
            return max(min(reply_values(current, own, depth)) for own in actions(current, side))

        def reply_values(current, own, depth):
            """Expected value of `own` against each possible opposing action."""
            remaining = depth if replacements(current) and not self.replacement_uses_depth else depth - 1
            def joint(other):
                return (own, other) if side == 0 else (other, own)
            return [sum(p * value(nxt, remaining) for p, nxt in outcomes(current, joint(other)))
                    for other in actions(current, 1-side)]

        scores = []
        for own in actions(state, side):
            replies = reply_values(state, own, self.depth)
            # Main score = worst case. Tie-break = average over replies, so that when
            # two actions share the same worst case, the one with better chances wins.
            scores.append((own, min(replies), sum(replies) / len(replies)))
        selected = max(scores, key=lambda item: (round(item[1], 9), item[2]))[0]
        return selected, {'scores': [(str(a), round(v, 3)) for a, v, _ in scores],
                          'nodes': self.nodes, 'seconds': time.perf_counter()-start}

class Greedy:
    def choose(self, state, side, rng):
        legal = actions(state, side)
        attacks = [a for a in legal if a.kind in ('Strike', 'Surge')]
        if attacks:
            choice = max(attacks, key=lambda a: damage(state, side, a.kind)*(0.7 if a.kind == 'Surge' else 1))
        else:
            choice = max(legal, key=lambda a: state.hp[side*3+a.target])
        return choice, {'scores': [], 'nodes': 0, 'seconds': 0}

class RandomBot:
    def choose(self, state, side, rng):
        return rng.choice(actions(state, side)), {'scores': [], 'nodes': 0, 'seconds': 0}

def step(state, bots, rng):
    choices = [bot.choose(state, side, rng) for side, bot in enumerate(bots)]
    distribution = outcomes(state, tuple(item[0] for item in choices))
    draw, cumulative = rng.random(), 0
    selected = distribution[-1][1]
    for probability, candidate in distribution:
        cumulative += probability
        if draw < cumulative:
            selected = candidate
            break
    return selected, choices

def play(bots, seed=0, state=None, limit=100):
    rng = random.Random(seed)
    state = state or State()
    times, nodes = [[], []], [[], []]
    for turn in range(limit):
        if winner(state) is not None:
            break
        state, choices = step(state, bots, rng)
        for side in (0, 1):
            times[side].append(choices[side][1]['seconds'])
            nodes[side].append(choices[side][1]['nodes'])
    return {'winner': winner(state), 'decisions': sum(map(len, times))//2,
            'seconds': [sum(t) for t in times], 'nodes': [sum(n) for n in nodes]}
