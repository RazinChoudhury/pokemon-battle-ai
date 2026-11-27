// Battle viewer. All game rules and the search live in battle.js.
(function () {
  'use strict';
  const B = window.PokeBattle;
  const $ = id => document.getElementById(id);

  const PRESETS = {
    Knockout: {
      state: { hp: [30, 0, 0, 10, 0, 0], active: [0, 0], boosted: [false, false, false, false, false, false], tie_side: 0 },
      description: 'Both sides are down to Pikachu. The AI wins the Speed tie this round, so a sure-hit Strike wins the battle; Surge could miss.',
    },
    Switch: {
      state: { hp: [90, 90, 90, 90, 90, 90], active: [0, 2], boosted: [false, false, false, false, false, false], tie_side: 1 },
      description: 'AI Pikachu (electric) faces Bulbasaur (grass), which resists it and hits it hard. Squirtle (water) beats grass and takes reduced damage from it.',
    },
    Focus: {
      state: { hp: [90, 90, 39, 36, 90, 0], active: [0, 1], boosted: [false, false, false, false, false, false], tie_side: 1 },
      description: 'AI Pikachu (electric) faces a full-HP Squirtle (water). A Focused Surge deals 34 × 1.5 × 2 = 102, a one-hit KO, while Squirtle\'s Surge only deals 25 to Pikachu.',
    },
    'Model comparison': {
      state: { hp: [0, 6, 90, 0, 0, 90], active: [1, 2], boosted: [false, true, false, false, false, false], tie_side: 1 },
      description: 'AI Squirtle has 6 HP and Focus ready against a faster, full-HP Bulbasaur. Worst-case expects a sure-hit Strike KO and switches out. Greedy actually uses Surge (30% miss), so blend stays in to attack. Press "Compare models here" to see both choices.',
    },
  };

  const TYPE_COLORS = { electric: ['#ffe680', '#e6a800'], water: ['#9fd0ff', '#2a74d0'], grass: ['#a6e8a8', '#2b9447'] };
  const EMBLEMS = {
    electric: '<path d="M56 18 L36 54 H50 L44 82 L66 44 H52 Z" fill="#fff" stroke="rgba(0,0,0,0.18)" stroke-width="2" stroke-linejoin="round"/>',
    water: '<path d="M50 18 C50 18 30 44 30 58 A20 20 0 0 0 70 58 C70 44 50 18 50 18 Z" fill="#fff" stroke="rgba(0,0,0,0.18)" stroke-width="2"/><path d="M41 60 A9 9 0 0 0 50 69" fill="none" stroke="#2a74d0" stroke-width="3" stroke-linecap="round" opacity="0.5"/>',
    grass: '<path d="M30 70 C30 40 50 24 72 24 C72 52 56 72 30 70 Z" fill="#fff" stroke="rgba(0,0,0,0.18)" stroke-width="2" stroke-linejoin="round"/><path d="M33 67 L62 34" stroke="#2b9447" stroke-width="3" stroke-linecap="round" opacity="0.55"/>',
  };

  let state, rng, round, busy = false, autoplay = false, battleId = 0, lastAI = null;

  const settings = () => ({
    depth: Number($('depth').value),
    model: $('model').value,
    opponent: $('opponent').value,
    speed: Number($('speed').value),
  });
  const owner = side => side === 0 ? 'Lookahead AI' : { greedy: 'Greedy bot', random: 'Random bot', human: 'You' }[settings().opponent];
  const short = side => side === 0 ? 'AI' : { greedy: 'Greedy', random: 'Random', human: 'Your' }[settings().opponent];
  const monName = (side, s = state) => B.ROSTER[s.active[side]].name;
  const label = (side, name) => `<span class="${side === 0 ? 'ai' : 'foe'}">${short(side)}</span> ${name}`;

  function wait(ms) { return new Promise(r => setTimeout(r, ms * settings().speed)); }
  function animate(el, frames, ms) {
    if (!el.animate || matchMedia('(prefers-reduced-motion: reduce)').matches) return Promise.resolve();
    return el.animate(frames, { duration: ms * settings().speed, easing: 'ease-in-out' }).finished.catch(() => {});
  }

  /* Rendering */

  function monSVG(element) {
    const [light, dark] = TYPE_COLORS[element];
    const id = 'g' + element;
    return `<svg viewBox="0 0 100 100" aria-hidden="true">
      <defs><radialGradient id="${id}" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="${light}"/><stop offset="1" stop-color="${dark}"/></radialGradient></defs>
      <circle class="ring" cx="50" cy="50" r="49" fill="none" stroke="#8a5cf6" stroke-width="4" stroke-dasharray="6 5"/>
      <circle cx="50" cy="50" r="42" fill="url(#${id})"/>
      <ellipse cx="38" cy="32" rx="13" ry="8" fill="#fff" opacity="0.35"/>
      ${EMBLEMS[element]}
    </svg>`;
  }

  function renderSide(side, s) {
    const idx = side * 3 + s.active[side];
    const mon = B.ROSTER[s.active[side]];
    const hp = s.hp[idx];
    const pct = Math.max(0, Math.round(hp / 90 * 100));
    const plate = $('plate' + side);
    const dots = B.ROSTER.map((m, i) => {
      const cls = s.hp[side * 3 + i] === 0 ? 'fainted' : m.element;
      return `<span class="dot ${cls}${i === s.active[side] ? ' active' : ''}" title="${m.name}: ${s.hp[side * 3 + i]}/90 HP"></span>`;
    }).join('');
    const focus = s.boosted[idx] && hp > 0 ? '<span class="focus-chip">Focus ready</span>' : '';
    plate.innerHTML = `
      <div class="plate-top"><span class="plate-owner">${owner(side)}</span><span class="muted" style="font-size:11px">Speed ${mon.speed}</span></div>
      <div class="plate-name">${mon.name} <span class="type-chip type-${mon.element}">${mon.element}</span> ${focus}</div>
      <div class="hp-row"><span class="hp-label">HP</span>
        <div class="hp-bar"><div class="hp-fill ${pct <= 25 ? 'low' : pct <= 50 ? 'mid' : ''}" style="width:${pct}%"></div></div>
        <span class="hp-num">${hp}/90</span></div>
      <div class="team-dots" aria-label="Team">${dots}</div>`;
    const el = $('mon' + side);
    if (el.dataset.element !== mon.element) {
      el.innerHTML = monSVG(mon.element);
      el.dataset.element = mon.element;
    }
    el.classList.toggle('focused', s.boosted[idx] && hp > 0);
    el.classList.toggle('hidden', hp === 0);
  }

  function render(s = state) {
    renderSide(0, s);
    renderSide(1, s);
    const { depth, model } = settings();
    $('roundChip').textContent = `Round ${round} · depth ${depth} · ${model}`;
  }

  function say(html) { $('message').innerHTML = html; }

  function log(html, cls) {
    const li = document.createElement('li');
    if (cls) li.className = cls;
    li.innerHTML = html;
    const list = $('log');
    list.appendChild(li);
    list.scrollTop = list.scrollHeight;
  }

  async function floatText(side, text, cls) {
    const host = $('mon' + side).parentElement;
    const el = document.createElement('div');
    el.className = 'float ' + cls;
    el.textContent = text;
    host.appendChild(el);
    await animate(el, [{ opacity: 0, transform: 'translate(-50%, 10px)' }, { opacity: 1, transform: 'translate(-50%, -6px)', offset: 0.25 },
      { opacity: 1, transform: 'translate(-50%, -14px)', offset: 0.75 }, { opacity: 0, transform: 'translate(-50%, -24px)' }], 1100);
    el.remove();
  }

  /* Playing out one decision */

  async function showEvents(events) {
    for (const ev of events) {
      const side = ev.side, other = 1 - side;
      if (ev.type === 'replace') {
        const name = B.ROSTER[ev.target].name;
        say(`${owner(side)} sent out <b>${name}</b>!`);
        log(`${label(side, name)} was sent out.`);
        render(ev.state);
        await animate($('mon' + side), [{ opacity: 0, transform: 'scale(0.4)' }, { opacity: 1, transform: 'scale(1)' }], 450);
        await wait(500);
      } else if (ev.type === 'switch') {
        const from = B.ROSTER[ev.from].name, to = B.ROSTER[ev.target].name;
        say(`${owner(side)} switched <b>${from}</b> out for <b>${to}</b>!`);
        log(`${label(side, from)} switched out for ${to}.`);
        await animate($('mon' + side), [{ opacity: 1, transform: 'scale(1)' }, { opacity: 0, transform: 'scale(0.4)' }], 350);
        render(ev.state);
        await animate($('mon' + side), [{ opacity: 0, transform: 'scale(0.4)' }, { opacity: 1, transform: 'scale(1)' }], 400);
        await wait(450);
      } else if (ev.type === 'focus') {
        const name = monName(side, ev.state);
        say(`${label(side, name)} is focusing! Its next hit will do double damage.`);
        log(`${label(side, name)} used Focus.`);
        render(ev.state);
        await floatText(side, 'Focus!', 'boost');
        await wait(250);
      } else if (ev.type === 'attack') {
        const name = monName(side, ev.state), target = monName(other, ev.state);
        say(`${label(side, name)} used <b>${ev.move}</b>!`);
        const dx = side === 0 ? 36 : -36, dy = side === 0 ? -22 : 22;
        await animate($('mon' + side), [{ transform: 'translate(0,0)' }, { transform: `translate(${dx}px,${dy}px)`, offset: 0.4 }, { transform: 'translate(0,0)' }], 420);
        if (ev.hit) {
          const notes = [];
          if (ev.boosted) notes.push('Focused hit: double damage!');
          if (ev.effect > 1) notes.push("It's super effective!");
          if (ev.effect < 1) notes.push("It's not very effective…");
          animate($('mon' + other), [{ transform: 'translateX(0)', filter: 'brightness(1)' }, { transform: 'translateX(-8px)', filter: 'brightness(2)' },
            { transform: 'translateX(8px)' }, { transform: 'translateX(-5px)' }, { transform: 'translateX(0)', filter: 'brightness(1)' }], 420);
          render(ev.state);
          floatText(other, `−${ev.damage}`, 'dmg');
          if (notes.length) say(`${label(side, name)} used <b>${ev.move}</b>! ${notes.join(' ')}`);
          log(`${label(side, name)} used ${ev.move}: hit ${target} for ${ev.damage}.${ev.boosted ? ' (Focused)' : ''}`);
          await wait(950);
          if (ev.fainted) {
            say(`${label(other, target)} fainted!`);
            log(`${label(other, target)} fainted.`);
            await animate($('mon' + other), [{ opacity: 1, transform: 'translateY(0)' }, { opacity: 0, transform: 'translateY(30px)' }], 600);
            render(ev.state);
            await wait(500);
          }
        } else {
          animate($('mon' + other), [{ transform: 'translateX(0)' }, { transform: 'translateX(14px)' }, { transform: 'translateX(0)' }], 380);
          floatText(other, 'Miss', 'miss');
          say(`${label(side, name)} used <b>${ev.move}</b>… but it missed!`);
          log(`${label(side, name)} used ${ev.move}: missed.`);
          await wait(900);
        }
      }
    }
  }

  function opponentAction(prev, human) {
    if (B.waiting(prev, 1)) return B.actions(prev, 1)[0];
    const kind = settings().opponent;
    if (kind === 'human') return human;
    if (kind === 'greedy') return B.greedyAction(prev, 1);
    const options = B.actions(prev, 1);
    return options[Math.floor(rng() * options.length)];
  }

  async function playTurn(humanAction) {
    if (busy || B.winner(state) !== null) return;
    busy = true;
    const id = battleId;
    updateControls();
    try {
      const prev = state;
      const forced = B.replacements(prev).length > 0;
      const { depth, model } = settings();
      let aiAction;
      if (B.waiting(prev, 0)) {
        aiAction = B.actions(prev, 0)[0];
        lastAI = null;
      } else {
        say('The AI is thinking…');
        await new Promise(r => setTimeout(r, 30));
        const result = new B.Search(depth, model).choose(prev, 0);
        aiAction = result.action;
        lastAI = { result, state: prev, depth, model };
      }
      const foeAction = opponentAction(prev, humanAction);
      if (id !== battleId) return;
      if (!forced) round += 1;
      log(forced ? 'Replacement' : `Round ${round}`, 'turn');
      renderReasoning(lastAI, B.waiting(prev, 1) ? null : foeAction);
      render(prev);
      const { state: next, events } = B.resolve(prev, [aiAction, foeAction], rng);
      await showEvents(events);
      if (id !== battleId) return;
      state = next;
      render();
      afterTurn();
    } finally {
      if (id === battleId) busy = false;
      updateControls();
    }
  }

  function afterTurn() {
    const result = B.winner(state);
    if (result !== null) {
      const text = result === 0 ? 'Lookahead AI wins!' : (settings().opponent === 'human' ? 'You win!' : `${owner(1)} wins!`);
      $('banner').innerHTML = `${text}<small>Battle over after ${round} rounds. Press New battle to play again.</small>`;
      $('banner').hidden = false;
      say(text);
      log(`<b>${text}</b>`);
      autoplay = false;
      return;
    }
    const forced = B.replacements(state);
    if (forced.length) {
      const who = forced.map(s => owner(s)).join(' and ');
      say(`${who} must send in a replacement. ${settings().opponent === 'human' && forced.includes(1) ? 'Choose your next Pokémon below.' : 'Press Next turn.'}`);
    } else {
      say(settings().opponent === 'human' ? 'Choose your move below.' : 'Press <b>Next turn</b> for the next round.');
    }
  }

  /* AI reasoning panel */

  function fmt(v) { return (Math.round(v * 10) / 10).toFixed(1); }

  function renderReasoning(info, foeAction) {
    const box = $('reasoning');
    if (!info) {
      $('reasonTitle').textContent = "The AI's reasoning";
      box.innerHTML = '<p class="muted">The AI has no real choice this turn: it waits while the opponent sends in a replacement.</p>';
      return;
    }
    const { result, state: s, depth, model } = info;
    const chosen = B.actionName(result.action);
    $('reasonTitle').innerHTML = `Why the AI chose <span style="color:var(--ai)">${chosen}</span>`;
    const values = result.scores.map(x => x.score);
    const lo = Math.min(...values), hi = Math.max(...values);
    const rows = result.scores.map(x => {
      const w = hi === lo ? 100 : 8 + 92 * (x.score - lo) / (hi - lo);
      const isChosen = x.name === chosen;
      return `<li class="score-row${isChosen ? ' chosen' : ''}"><span class="score-name">${x.name}${isChosen ? '<span class="chosen-tag">picked</span>' : ''}</span>
        <span class="score-track"><span class="score-bar" style="display:block;width:${w}%"></span></span><span class="score-val">${fmt(x.score)}</span></li>`;
    }).join('');
    let model_note;
    const n = result.replies.length;
    if (model === 'blend') {
      const predicted = B.actionName(B.greedyAction(s, 1));
      const share = 20 / n;
      model_note = `Predicts the opponent will play <b>${predicted}</b> (the Greedy rule) with ${Math.round(80 + share)}% probability, and each of its other ${n - 1} options with ${Math.round(share)}%.`;
    } else if (model === 'worst-case') {
      const pick = result.scores.find(x => x.name === chosen);
      const worst = pick.replies.indexOf(Math.min(...pick.replies));
      model_note = `Assumes the opponent always picks the reply that is worst for the AI. Against ${chosen}, that reply is <b>${result.replies[worst]}</b>.`;
    } else {
      model_note = `Assumes each of the opponent's ${n} options is equally likely (${Math.round(100 / n)}% each).`;
    }
    box.innerHTML = `
      <p>Score for each move after looking <b>${depth}</b> round${depth > 1 ? 's' : ''} ahead, averaged over hit/miss chances. Higher is better.</p>
      <ul class="scores">${rows}</ul>
      <p>${model_note}</p>
      ${foeAction ? `<p>The opponent actually played <b>${B.actionName(foeAction)}</b>.</p>` : ''}
      <div class="stats"><span>${result.nodes.toLocaleString()} positions examined</span><span>${Math.max(1, Math.round(result.ms))} ms</span></div>
      <p class="muted">Score = (AI team score − opponent team score), where a team scores its total HP, +45 per Pokémon still standing and +10 per Focus. A win counts +500, a loss −500.</p>`;
  }

  async function compareModels() {
    if (busy || B.winner(state) !== null || B.waiting(state, 0)) return;
    const depth = settings().depth;
    const current = settings().model;
    $('reasonTitle').textContent = `Model comparison at depth ${depth}`;
    $('reasoning').innerHTML = '<p class="muted">Running all three searches…</p>';
    await new Promise(r => setTimeout(r, 30));
    const rows = B.OPPONENT_MODELS.map(model => {
      const r = new B.Search(depth, model).choose(state, 0);
      const top = r.scores.find(x => B.sameAction(x.action, r.action));
      return `<tr class="${model === current ? 'current' : ''}"><td>${model}</td><td>${B.actionName(r.action)}</td><td>${fmt(top.score)}</td></tr>`;
    }).join('');
    $('reasoning').innerHTML = `
      <p>What the AI would do in the current position under each assumption about its opponent:</p>
      <table class="compare"><thead><tr><th>Assumes opponent is</th><th>AI picks</th><th>Score</th></tr></thead><tbody>${rows}</tbody></table>
      <p class="muted">Scores from different models aren't directly comparable: each one averages over a different guess about the opponent.</p>`;
  }

  /* Controls */

  function hint(s, a) {
    if (a.kind === 'Strike') return `${B.damage(s, 1, 'Strike')} dmg · always hits`;
    if (a.kind === 'Surge') return `${B.damage(s, 1, 'Surge')} dmg · 70% hit`;
    if (a.kind === 'Focus') return 'next hit ×2';
    return `${s.hp[3 + a.target]}/90 HP`;
  }

  function updateControls() {
    const over = B.winner(state) !== null;
    const human = settings().opponent === 'human';
    $('botControls').hidden = human;
    $('humanControls').hidden = !human || over;
    $('next').disabled = busy || over;
    $('auto').disabled = over;
    $('auto').setAttribute('aria-pressed', String(autoplay));
    $('auto').textContent = autoplay ? 'Pause' : 'Auto-play';
    $('compare').disabled = busy || over || B.waiting(state, 0);
    const moves = $('humanMoves');
    moves.innerHTML = '';
    if (human && !over) {
      const options = B.waiting(state, 1) ? [null] : B.actions(state, 1);
      for (const a of options) {
        const btn = document.createElement('button');
        btn.disabled = busy;
        btn.innerHTML = a ? `${B.actionName(a)}<small>${hint(state, a)}</small>` : 'Continue<small>AI is replacing</small>';
        btn.addEventListener('click', () => playTurn(a || undefined));
        moves.appendChild(btn);
      }
    }
  }

  async function runAuto() {
    while (autoplay && B.winner(state) === null) {
      await playTurn();
      if (!autoplay) break;
      await wait(500);
    }
    autoplay = false;
    updateControls();
  }

  function newBattle() {
    battleId += 1;
    busy = false;
    autoplay = false;
    const preset = PRESETS[$('preset').value];
    state = preset ? B.makeState(preset.state) : B.makeState();
    rng = B.seededRandom(Number($('seed').value) || 0);
    round = 0;
    lastAI = null;
    $('banner').hidden = true;
    $('log').innerHTML = '';
    $('reasonTitle').textContent = "The AI's reasoning";
    $('reasoning').innerHTML = '<p class="muted">After each turn, this panel shows how the search scored every move it could make, and which one it picked.</p>';
    for (const side of [0, 1]) $('mon' + side).dataset.element = '';
    render();
    if (preset) {
      say(preset.description);
      log(`Preset: ${$('preset').value} example.`, 'turn');
    } else {
      say(settings().opponent === 'human'
        ? 'You control the orange team. Choose a move below; the AI chooses at the same time without seeing yours.'
        : 'Press <b>Next turn</b> to start the battle, or <b>Auto-play</b> to watch it all.');
    }
    updateControls();
  }

  $('newBattle').addEventListener('click', newBattle);
  $('preset').addEventListener('change', newBattle);
  $('opponent').addEventListener('change', newBattle);
  $('depth').addEventListener('change', () => render());
  $('model').addEventListener('change', () => render());
  $('next').addEventListener('click', () => playTurn());
  $('compare').addEventListener('click', compareModels);
  $('auto').addEventListener('click', () => {
    autoplay = !autoplay;
    updateControls();
    if (autoplay) runAuto();
  });

  newBattle();
})();
