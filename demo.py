"""Run with python3 demo.py. Uses Python's standard-library Tkinter."""
import random
import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk
from dataclasses import replace
from battle import State, ROSTER, Search, Greedy, RandomBot, winner, step, replacements, waiting, OPPONENT_MODELS

class Demo:
    def __init__(self, root):
        self.root = root
        root.title('Pokemon Battle AI | Search Lab')
        root.geometry('1080x760')
        root.configure(bg='#101827')
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TFrame', background='#101827')
        style.configure('TLabel', background='#101827', foreground='#edf2f7', font=('Inter', 12))
        style.configure('Title.TLabel', font=('Inter', 25, 'bold'))
        main = ttk.Frame(root, padding=22)
        main.pack(fill='both', expand=True)
        ttk.Label(main, text='Pokemon Battle AI', style='Title.TLabel').pack(anchor='w')
        ttk.Label(main, text='Three teammates. Hidden move choices. Probability-weighted lookahead.').pack(anchor='w', pady=(4, 16))
        controls = ttk.Frame(main)
        controls.pack(fill='x')
        self.depth = tk.StringVar(value='3')
        ttk.Label(controls, text='Search depth').pack(side='left')
        ttk.Combobox(controls, textvariable=self.depth, values=('1','2','3','4'), state='readonly', width=4).pack(side='left', padx=8)
        ttk.Label(controls, text='AI assumes').pack(side='left')
        self.model = tk.StringVar(value='blend')
        ttk.Combobox(controls, textvariable=self.model, values=OPPONENT_MODELS, state='readonly', width=11).pack(side='left', padx=(8, 16))
        ttk.Label(controls, text='Opponent').pack(side='left')
        self.opponent = tk.StringVar(value='Greedy')
        ttk.Combobox(controls, textvariable=self.opponent, values=('Greedy','Random'), state='readonly', width=10).pack(side='left', padx=(8, 0))
        ttk.Button(controls, text='New battle', command=self.reset).pack(side='left', padx=8)
        self.next_button = ttk.Button(controls, text='Next round', command=self.advance)
        self.next_button.pack(side='left')
        ttk.Button(controls, text='Knockout example', command=self.scenario).pack(side='left', padx=8)
        examples = ttk.Frame(main)
        examples.pack(fill='x', pady=(8,0))
        for name in ('Switch', 'Focus', 'Model comparison'):
            ttk.Button(examples, text=name + ' example', command=lambda n=name: self.load_example(n)).pack(side='left', padx=(0,8))
        self.status = ttk.Label(main, text='')
        self.status.pack(anchor='w', pady=14)
        self.team = ttk.Frame(main)
        self.team.pack(fill='x')
        self.cards = []
        for side in (0,1):
            panel = ttk.Frame(self.team, padding=12)
            panel.pack(side='left', fill='both', expand=True)
            ttk.Label(panel, text='LOOKAHEAD AI' if side == 0 else 'BASELINE', font=('Inter',15,'bold')).pack(anchor='w')
            labels = []
            for _ in range(3):
                label = ttk.Label(panel, text='', justify='left')
                label.pack(anchor='w', pady=8)
                labels.append(label)
            self.cards.append(labels)
        ttk.Label(main, text='Last decision | Search scores and battle log', font=('Inter',14,'bold')).pack(anchor='w', pady=(14,6))
        self.log = tk.Text(main, bg='#1d293b', fg='#edf2f7', insertbackground='white', wrap='word', font=('Courier Prime',11), height=16, padx=12, pady=12)
        self.log.pack(fill='both', expand=True)
        self.reset()

    def reset(self):
        self.state = State()
        self.rng = random.Random(42)
        self.round = 0
        self.log.delete('1.0', 'end')
        self.log.insert('end', 'Rules: Strike = 18 damage / 100% hit. Surge = 34 / 70%.\nFocus doubles the next successful hit. Switches happen before attacks.\nCustom matchup cycle: electric > water > grass > electric.\nAdvantage x1.5, disadvantage x0.75. Fixed roster and known moves.\nA fainted Pokemon is replaced before the next battle round.\n\n')
        self.render()

    def scenario(self):
        self.reset()
        self.state = replace(State(), hp=(30,0,0,10,0,0), tie_side=0)
        self.log.insert('end', 'Preset: both active Pokemon are Pikachu. AI wins a Speed tie this round.\nStrike guarantees a knockout; Surge can miss.\n')
        self.render()

    def load_example(self, name):
        self.reset()
        data = json.loads((Path(__file__).parent / 'scenarios.json').read_text())[name]
        self.state = replace(State(), hp=tuple(data['hp']), active=tuple(data['active']),
                             boosted=tuple(data['boosted']), tie_side=data['tie_side'])
        # Computed live with the current settings, so the text always matches the search.
        action, details = Search(int(self.depth.get()), opponent=self.model.get()).choose(self.state, 0, None)
        self.log.insert('end', f"Preset ({name}): {data['description']}\n"
                               f"With depth {self.depth.get()} and '{self.model.get()}', the AI would pick: {action}\n"
                               f"Scores (larger is better): {details['scores']}\n"
                               'Scores are heuristic utilities, not probabilities of winning.\n')
        if name == 'Model comparison':
            depth = int(self.depth.get())
            for model in ('worst-case', 'blend'):
                choice = Search(depth, opponent=model).choose(self.state, 0, None)[0]
                self.log.insert('end', f'  depth {depth}, {model}: {choice}\n')
        self.render()

    def render(self):
        result = winner(self.state)
        text = f'Round {self.round} | Search depth {self.depth.get()} | AI assumes {self.model.get()} | Opponent {self.opponent.get()}'
        if result is not None:
            text += ' | ' + ('Lookahead AI wins' if result == 0 else 'Baseline wins')
        elif replacements(self.state):
            text += ' | Replacement decision next'
        self.status.configure(text=text)
        self.next_button.configure(state='disabled' if result is not None else 'normal')
        for side in (0,1):
            for i, pokemon in enumerate(ROSTER):
                index = side*3+i
                mark = 'ACTIVE' if self.state.active[side] == i else 'reserve'
                if self.state.hp[index] == 0:
                    mark = 'fainted'
                boost = ' | Focus ready' if self.state.boosted[index] and self.state.hp[index] > 0 else ''
                self.cards[side][i].configure(text=f'{pokemon.name}  [{mark}]\nHP {self.state.hp[index]}/90 | Speed {pokemon.speed} | {pokemon.element}{boost}')

    def advance(self):
        self.next_button.configure(state='disabled')
        self.status.configure(text='Evaluating choices...')
        self.root.update_idletasks()
        try:
            previous = self.state
            bot = Search(int(self.depth.get()), opponent=self.model.get())
            baseline = Greedy() if self.opponent.get() == 'Greedy' else RandomBot()
            self.state, choices = step(self.state, (bot, baseline), self.rng)
            forced = bool(replacements(previous))
            if not forced:
                self.round += 1
            self.log.insert('end', f'\n{"Replacement" if forced else "Round " + str(self.round)}\n')
            for side, (action, details) in enumerate(choices):
                label = 'AI' if side == 0 else 'Baseline'
                if waiting(previous, side):
                    # The engine ignores this side's action during the opponent's replacement.
                    self.log.insert('end', f'{label}: waiting (opponent is sending in a replacement)\n')
                    continue
                self.log.insert('end', f'{label}: {action}\n')
                if side == 0:
                    self.log.insert('end', f'Scores (larger is better): {details["scores"]}\n{details["nodes"]} states; {details["seconds"]:.3f} seconds\n')
            self.log.insert('end', f'HP before: {previous.hp}\nHP after:  {self.state.hp}\n')
            self.log.see('end')
        finally:
            self.render()

if __name__ == '__main__':
    root = tk.Tk()
    Demo(root)
    root.mainloop()
