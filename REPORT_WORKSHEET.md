# Write your own report

This is an outline for your analysis, not a completed submission. Use the actual CSV and summary, inspect decisions in the viewer, and explain your findings in your own words.

## Problem and rules

Explain the team battle to someone unfamiliar with Pokemon. Which choices are available? When can a player switch? What is hidden at decision time? Where does randomness enter? Why does the custom matchup cycle give switching value?

## Search and intelligence

Define state, state space, actions, transition model, terminal goal, and branching factor. Explain maximization, the conservative minimum over opponent responses, and probability-weighted chance nodes. Explain how the cutoff score is calculated and why it is an estimate. Explain how depth and caching affect cost.

## Evaluation

Describe the baseline policies, seeds, side swapping, game cap, starting teams, and measured quantities. Copy the measured table from results/summary.md. Include draw counts. Do deeper searches help against both opponents? Does the improvement justify the additional time? Is the difference large relative to the number of trials?

## Decision examples

Use the knockout, Switch, and Focus presets. Record the competing scores and the selected action. Explain what the bot expects could happen next. Does the actual sampled battle match its conservative assumption? How could you test whether the evaluation function favors setup too much or too little?

## Limits and future work

Discuss fixed teams, custom rules, the simple greedy baseline, the 100-decision cap, and replacement consuming a search-depth unit. Consider how worst-case planning differs from exploiting the known greedy policy. Discuss one concrete bandit rollout extension if you understand it. Distinguish completed work from possible future work.

## Your conclusion

Write what you learned from the measured comparisons. Avoid claiming deeper search always improves play. Include outside sources actually used and follow your instructor's submission instructions.
