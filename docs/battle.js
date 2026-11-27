// Browser port of battle.py. Same rules, same search, same scores.
// test_web_port.py checks that this file and battle.py agree move for move.
(function (root) {
  'use strict';

  const ROSTER = [
    { name: 'Pikachu', element: 'electric', speed: 90 },
    { name: 'Squirtle', element: 'water', speed: 43 },
    { name: 'Bulbasaur', element: 'grass', speed: 45 },
  ];
  // Custom project balance, not the official Pokemon type chart.
  const ADVANTAGE = new Set(['electric>water', 'water>grass', 'grass>electric']);
  const WIN_VALUE = 500;
  const OPPONENT_MODELS = ['worst-case', 'random', 'blend'];

  function makeState(fields = {}) {
    return {
      hp: fields.hp ? fields.hp.slice() : [90, 90, 90, 90, 90, 90],
      boosted: fields.boosted ? fields.boosted.slice() : [false, false, false, false, false, false],
      active: fields.active ? fields.active.slice() : [0, 0],
      tie_side: fields.tie_side === undefined ? 0 : fields.tie_side,
    };
  }

  function key(state) {
    return state.hp.join(',') + '|' + state.boosted.map(Number).join('') + '|' +
      state.active.join(',') + '|' + state.tie_side;
  }

  function action(kind, target = -1) { return { kind, target }; }
  function sameAction(a, b) { return a.kind === b.kind && a.target === b.target; }
  function actionName(a) { return a.kind === 'Switch' ? 'Switch to ' + ROSTER[a.target].name : a.kind; }

  function winner(state) {
    const alive = [0, 1].map(s => state.hp.slice(s * 3, s * 3 + 3).some(h => h > 0));
    if (alive[0] && alive[1]) return null;
    return alive[0] ? 0 : 1;
  }

  function actions(state, side) {
    if (winner(state) !== null) return [];
    const current = side * 3 + state.active[side];
    const switches = [];
    for (let i = 0; i < 3; i++) {
      if (i !== state.active[side] && state.hp[side * 3 + i] > 0) switches.push(action('Switch', i));
    }
    if (state.hp[current] === 0) return switches;
    const moves = [action('Strike'), action('Surge')];
    if (!state.boosted[current]) moves.push(action('Focus'));
    return moves.concat(switches);
  }

  function multiplier(state, side) {
    const mine = ROSTER[state.active[side]].element;
    const theirs = ROSTER[state.active[1 - side]].element;
    if (ADVANTAGE.has(mine + '>' + theirs)) return 1.5;
    if (ADVANTAGE.has(theirs + '>' + mine)) return 0.75;
    return 1;
  }

  function damage(state, side, move) {
    const own = side * 3 + state.active[side];
    return Math.trunc((move === 'Strike' ? 18 : 34) * multiplier(state, side) * (state.boosted[own] ? 2 : 1));
  }

  function applyAction(state, side, act, hit) {
    const hp = state.hp.slice(), boosts = state.boosted.slice(), active = state.active.slice();
    const own = side * 3 + active[side];
    const other = (1 - side) * 3 + active[1 - side];
    if (hp[own] === 0) return state;
    if (act.kind === 'Switch') active[side] = act.target;
    else if (act.kind === 'Focus') boosts[own] = true;
    else if (hit) {
      hp[other] = Math.max(0, hp[other] - damage(state, side, act.kind));
      boosts[own] = false;
    }
    return { hp, boosted: boosts, active, tie_side: state.tie_side };
  }

  function replacements(state) {
    return [0, 1].filter(s => state.hp[s * 3 + state.active[s]] === 0);
  }

  function waiting(state, side) {
    const forced = replacements(state);
    return forced.length > 0 && !forced.includes(side);
  }

  function resolveOrder(state, pair) {
    // Switches resolve before attacks. Equal Speed alternates priority each round.
    const sortKey = s => [pair[s].kind !== 'Switch' ? 1 : 0, -ROSTER[state.active[s]].speed, s !== state.tie_side ? 1 : 0];
    return [0, 1].sort((a, b) => {
      const ka = sortKey(a), kb = sortKey(b);
      for (let i = 0; i < 3; i++) if (ka[i] !== kb[i]) return ka[i] - kb[i];
      return 0;
    });
  }

  function legal(state, pair) {
    for (const s of [0, 1]) {
      if (!actions(state, s).some(a => sameAction(a, pair[s]))) throw new Error('Illegal action');
    }
  }

  // Exact distribution for one joint decision, including forced replacements.
  function outcomes(state, pair) {
    legal(state, pair);
    const forced = replacements(state);
    if (forced.length) {
      const active = state.active.slice();
      for (const s of forced) active[s] = pair[s].target;
      return [[1.0, { hp: state.hp.slice(), boosted: state.boosted.slice(), active, tie_side: state.tie_side }]];
    }
    let branches = [[1.0, state]];
    for (const side of resolveOrder(state, pair)) {
      const expanded = [];
      for (const [probability, current] of branches) {
        if (winner(current) !== null || current.hp[side * 3 + current.active[side]] === 0) {
          expanded.push([probability, current]);
          continue;
        }
        const possibilities = pair[side].kind === 'Surge' ? [[0.7, true], [0.3, false]] : [[1.0, true]];
        for (const [chance, hit] of possibilities) {
          expanded.push([probability * chance, applyAction(current, side, pair[side], hit)]);
        }
      }
      branches = expanded;
    }
    const merged = new Map();
    for (const [probability, current] of branches) {
      const next = { hp: current.hp, boosted: current.boosted, active: current.active, tie_side: 1 - state.tie_side };
      const k = key(next);
      if (merged.has(k)) merged.get(k)[0] += probability;
      else merged.set(k, [probability, next]);
    }
    return Array.from(merged.values());
  }

  // Same rules as outcomes(), but rolls the dice once and records what happened,
  // so the viewer can animate each attack. Probabilities match outcomes() exactly.
  function resolve(state, pair, rng) {
    legal(state, pair);
    const events = [];
    const forced = replacements(state);
    if (forced.length) {
      const active = state.active.slice();
      for (const s of forced) {
        active[s] = pair[s].target;
      }
      const next = { hp: state.hp.slice(), boosted: state.boosted.slice(), active, tie_side: state.tie_side };
      for (const s of forced) events.push({ type: 'replace', side: s, target: pair[s].target, state: next });
      return { state: next, events };
    }
    let current = state;
    for (const side of resolveOrder(state, pair)) {
      const act = pair[side];
      const own = side * 3 + current.active[side];
      if (winner(current) !== null) break;
      if (current.hp[own] === 0) {
        events.push({ type: 'skipped', side, state: current });
        continue;
      }
      if (act.kind === 'Switch') {
        const from = current.active[side];
        current = applyAction(current, side, act, true);
        events.push({ type: 'switch', side, from, target: act.target, state: current });
      } else if (act.kind === 'Focus') {
        current = applyAction(current, side, act, true);
        events.push({ type: 'focus', side, state: current });
      } else {
        const hit = act.kind === 'Surge' ? rng() < 0.7 : true;
        const amount = hit ? damage(current, side, act.kind) : 0;
        const boosted = current.boosted[own];
        const target = (1 - side) * 3 + current.active[1 - side];
        const after = applyAction(current, side, act, hit);
        events.push({
          type: 'attack', side, move: act.kind, hit, boosted,
          damage: Math.min(amount, current.hp[target]), effect: multiplier(current, side),
          fainted: hit && after.hp[target] === 0 && current.hp[target] > 0, state: after,
        });
        current = after;
      }
    }
    return { state: { hp: current.hp, boosted: current.boosted, active: current.active, tie_side: 1 - state.tie_side }, events };
  }

  function heuristic(state, side, winValue = WIN_VALUE) {
    const result = winner(state);
    if (result !== null) return result === side ? winValue : -winValue;
    const teamScore = team => {
      let total = 0;
      for (let i = team * 3; i < team * 3 + 3; i++) {
        total += state.hp[i] + 45 * (state.hp[i] > 0) + 10 * (state.boosted[i] && state.hp[i] > 0);
      }
      return total;
    };
    return teamScore(side) - teamScore(1 - side);
  }

  // The Greedy baseline's rule: highest expected immediate damage; at a forced
  // replacement, the living reserve with the most HP (ties by roster order).
  function greedyAction(state, side) {
    const options = actions(state, side);
    const attacks = options.filter(a => a.kind === 'Strike' || a.kind === 'Surge');
    let best = null, bestScore = -Infinity;
    if (attacks.length) {
      for (const a of attacks) {
        const score = damage(state, side, a.kind) * (a.kind === 'Surge' ? 0.7 : 1);
        if (score > bestScore) { best = a; bestScore = score; }
      }
      return best;
    }
    for (const a of options) {
      const score = state.hp[side * 3 + a.target];
      if (score > bestScore) { best = a; bestScore = score; }
    }
    return best;
  }

  // Depth-limited expectiminimax: MAX (our move) -> OPPONENT (their move) -> CHANCE (hit/miss).
  class Search {
    constructor(depth = 3, opponent = 'blend', epsilon = 0.2, winValue = WIN_VALUE) {
      if (!OPPONENT_MODELS.includes(opponent)) throw new Error('Unknown opponent model');
      this.depth = depth;
      this.opponent = opponent;
      this.epsilon = epsilon;
      this.winValue = winValue;
      this.nodes = 0;
    }

    replyWeights(state, side) {
      const replies = actions(state, 1 - side);
      if (this.opponent === 'worst-case') return [replies, null];
      if (this.opponent === 'random') return [replies, replies.map(() => 1 / replies.length)];
      const predicted = greedyAction(state, 1 - side);
      return [replies, replies.map(r => this.epsilon / replies.length + (1 - this.epsilon) * (sameAction(r, predicted) ? 1 : 0))];
    }

    combine(values, weights) {
      if (weights === null) return Math.min(...values);
      let total = 0;
      for (let i = 0; i < values.length; i++) total += weights[i] * values[i];
      return total;
    }

    choose(state, side) {
      const start = (typeof performance !== 'undefined' ? performance : Date).now();
      this.nodes = 0;
      const cache = new Map();
      const value = (current, depth) => {
        const k = key(current) + '#' + depth;
        if (cache.has(k)) return cache.get(k);
        this.nodes++;
        let result;
        if (winner(current) !== null || depth === 0) {
          result = heuristic(current, side, this.winValue);
        } else {
          const [replies, weights] = this.replyWeights(current, side);
          result = -Infinity;
          for (const own of actions(current, side)) {
            const v = this.combine(replyValues(current, own, replies, depth), weights);
            if (v > result) result = v;
          }
        }
        cache.set(k, result);
        return result;
      };
      const replyValues = (current, own, replies, depth) => {
        const remaining = replacements(current).length ? depth : depth - 1;
        return replies.map(other => {
          const pair = side === 0 ? [own, other] : [other, own];
          let total = 0;
          for (const [p, next] of outcomes(current, pair)) total += p * value(next, remaining);
          return total;
        });
      };
      const [replies, weights] = this.replyWeights(state, side);
      const scores = [];
      for (const own of actions(state, side)) {
        const values = replyValues(state, own, replies, this.depth);
        const average = values.reduce((a, b) => a + b, 0) / values.length;
        scores.push({ action: own, name: actionName(own), score: this.combine(values, weights), average, replies: values });
      }
      // Ties on score are broken by the plain average over all replies.
      let selected = scores[0];
      const rounded = v => Math.round(v * 1e9) / 1e9;
      for (const item of scores.slice(1)) {
        const a = rounded(item.score), b = rounded(selected.score);
        if (a > b || (a === b && item.average > selected.average)) selected = item;
      }
      return {
        action: selected.action,
        scores,
        replies: replies.map(actionName),
        weights,
        nodes: this.nodes,
        ms: (typeof performance !== 'undefined' ? performance : Date).now() - start,
      };
    }
  }

  // Small seeded random generator so a battle can be replayed from its seed.
  function seededRandom(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  const api = {
    ROSTER, WIN_VALUE, OPPONENT_MODELS, makeState, key, action, sameAction, actionName,
    winner, actions, damage, multiplier, replacements, waiting, outcomes, resolve,
    heuristic, greedyAction, Search, seededRandom,
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.PokeBattle = api;
})(typeof self !== 'undefined' ? self : this);
