# Wizard RL

Finding the best play in any situation in the card game **Wizard Extreme** (Amigo, designed by Stefan Dorra). This is a different game from the original *Wizard*.

The project has three parts: a full implementation of the game in Python, agents that learn strong strategy by playing against each other, and a website where you can enter a game situation and see what the computer recommends.

**Status:** the game engine, its tests and two simple computer players (random and rule-based) are written. Training has not started.

Run all commands in this file from the `1_game` folder. Run the tests with `python -m unittest` (Python 3.12, no other packages needed). Compare the computer players with `python -m wizard_extreme.arena`.

## Saving and replaying games

Play a new game between computer players, save it, and open the replay in your browser:

    python -m wizard_extreme.replay --new rule rule rule random

Open a saved game again:

    python -m wizard_extreme.replay games/<name>.json

Games are saved in the `1_game/games` folder, which is not uploaded to GitHub. A saved game holds every dealt hand and every choice, and it is checked against the rules when opened.

Add `--no-magician` to this command or to `wizard_extreme.arena` to play without the Black Magician. This is meant for early training: while the players still predict badly, he is worth far too much.

Recording is **off by default**, so training and large matches do not spend time or memory on it. To save a few sample games from a match, run `python -m wizard_extreme.arena --save 2`. From Python, create the game with `Game(record=True)` and call `save_game(game, path, names)` from `1_game/wizard_extreme/record.py`.

## Folders

| Folder | Contents |
|--------|----------|
| [`1_game`](1_game) | The [rules](1_game/RULES.md), the game engine, simple computer players, the replay viewer and the tests |
| [`2_training`](2_training) | The [training plan](2_training/TRAINING.md), and later the training code |

## Roadmap

### 1. Game engine
Code the entire game in Python: dealing, predictions, seals, the Black Magician, trick play and scoring. The main target is the 4-player game with our [house rules](1_game/RULES.md). The official rules can be played too, as a setting.

### 2. Testing
Check the engine for bugs before training anything on it, since agents would learn from any rule mistake. This includes unit tests for the rules and edge cases, plus large numbers of random games to confirm the rules always hold.

### 3. Training
Let agents play against each other and improve, using reinforcement learning. The full plan is in [TRAINING.md](2_training/TRAINING.md). Agents need to learn connected skills: **predicting tricks** (or taking the Black Magician), **card play**, and **choosing which seal to return**. Progress will be measured against simple baselines, such as random and rule-based players.

### 4. Website
Build a site where you set up your situation (your hand, everyone's seals, cards played and scores) and get the recommended prediction or card.

## What "optimal" means here

Wizard Extreme has hidden cards and more than two players, so the best move depends partly on how the opponents play. There is not always a single provably perfect move. In practice, the goal is the move that gives the best chance of **winning the whole game** against strong opponents.

This is not the same as taking the fewest penalty points in each round. The best move can depend on the total scores and the number of rounds left: a player who is far behind in the last round may need to take risks that a leader should avoid.
