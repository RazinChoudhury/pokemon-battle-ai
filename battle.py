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

# Largest possible non-terminal score gap: 3 * (90 HP + 45 alive + 10 boosted) = 435.
# WIN_VALUE only needs to exceed it so a win always beats any unfinished position.
WIN_VALUE = 500

def heuristic(state, side, win_value=WIN_VALUE):
    result = winner(state)
    if result is not None:
        return win_value if result == side else -win_value
    def team_score(team):
        indices = range(team*3, team*3+3)
        return sum(state.hp[i] + 45*(state.hp[i] > 0) + 10*(state.boosted[i] and state.hp[i] > 0) for i in indices)
    return team_score(side) - team_score(1-side)

OPPONENT_MODELS = ('worst-case', 'random', 'blend')

def greedy_action(state, side):
    """The Greedy baseline's rule: highest expected immediate damage; at a forced
    replacement, the living reserve with the most HP (ties by roster order)."""
    legal = actions(state, side)
    attacks = [a for a in legal if a.kind in ('Strike', 'Surge')]
    if attacks:
        return max(attacks, key=lambda a: damage(state, side, a.kind)*(0.7 if a.kind == 'Surge' else 1))
    return max(legal, key=lambda a: state.hp[side*3+a.target])

class Search:
    """Depth-limited expectiminimax for simultaneous hidden choices.

    Tree layers: MAX (our action) -> OPPONENT (their action) -> CHANCE (hit/miss).
    The opponent layer depends on the chosen opponent model:
      worst-case : MIN node. Assume the reply that is worst for us (maximin).
      random     : chance node. Every legal reply equally likely.
      blend      : chance node. Predict the Greedy-style reply with probability
                   1 - epsilon; spread epsilon evenly over all legal replies.
                   epsilon = 0 trusts the prediction completely.
    The search never sees the opponent's actual choice; it only uses the model.
    """
    def __init__(self, depth=2, opponent='worst-case', epsilon=0.2, win_value=WIN_VALUE,
                 replacement_uses_depth=False, tie_break=True):
        if opponent not in OPPONENT_MODELS:
            raise ValueError(f'opponent must be one of {OPPONENT_MODELS}')
        # depth = number of real battle rounds to look ahead. A forced replacement
        # is a free extra decision and does not use up depth (unless the original
        # first-version accounting is requested for comparison).
        self.depth = depth
        self.opponent = opponent
        self.epsilon = epsilon
        self.win_value = win_value  # score of a won (+) or lost (-) battle
        self.replacement_uses_depth = replacement_uses_depth
        self.tie_break = tie_break
        self.nodes = 0

    def reply_weights(self, state, side):
        """Probabilities the model assigns to each opposing action (None = worst case)."""
        replies = actions(state, 1-side)
        if self.opponent == 'worst-case':
            return replies, None
        if self.opponent == 'random':
            return replies, [1/len(replies)] * len(replies)
        predicted = greedy_action(state, 1-side)
        return replies, [self.epsilon/len(replies) + (1-self.epsilon)*(r == predicted) for r in replies]

    def combine(self, values, weights):
        return min(values) if weights is None else sum(w*v for w, v in zip(weights, values))

    def choose(self, state, side, rng):
        start = time.perf_counter()
        self.nodes = 0
        @lru_cache(maxsize=None)
        def value(current, depth):
            self.nodes += 1
            if winner(current) is not None or depth == 0:
                return heuristic(current, side, self.win_value)
            replies, weights = self.reply_weights(current, side)
            return max(self.combine(reply_values(current, own, replies, depth), weights)
                       for own in actions(current, side))

        def reply_values(current, own, replies, depth):
            """Expected value of `own` against each opposing action in `replies`."""
            remaining = depth if replacements(current) and not self.replacement_uses_depth else depth - 1
            def joint(other):
                return (own, other) if side == 0 else (other, own)
            return [sum(p * value(nxt, remaining) for p, nxt in outcomes(current, joint(other)))
                    for other in replies]

        replies, weights = self.reply_weights(state, side)
        scores = []
        for own in actions(state, side):
            values = reply_values(state, own, replies, self.depth)
            # Tie-break = plain average over replies, so that when two actions have the
            # same score, the one with better chances against other replies wins.
            scores.append((own, self.combine(values, weights), sum(values) / len(values)))
        tie = (lambda item: item[2]) if self.tie_break else (lambda item: 0)
        selected = max(scores, key=lambda item: (round(item[1], 9), tie(item)))[0]
        return selected, {'scores': [(str(a), round(v, 3)) for a, v, _ in scores],
                          'nodes': self.nodes, 'seconds': time.perf_counter()-start}

def first_version_search(depth=2):
    """The original first version, kept for before/after comparisons."""
    return Search(depth, opponent='worst-case', win_value=10000,
                  replacement_uses_depth=True, tie_break=False)

class Greedy:
    def choose(self, state, side, rng):
        return greedy_action(state, side), {'scores': [], 'nodes': 0, 'seconds': 0}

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
