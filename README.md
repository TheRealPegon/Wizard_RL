# Wizard RL

Finding the best play in any situation in the card game **Wizard Extreme** (Amigo, designed by Stefan Dorra). This is a different game from the original *Wizard*.

The project has three parts: a full implementation of the game in Python, agents that learn strong strategy by playing against each other, and a website where you can enter a game situation and see what the computer recommends.

**Status:** the game engine, its tests and two simple computer players (random and rule-based) are written. Training has not started.

Run the tests with `python -m unittest` (Python 3.12, no other packages needed). Compare the computer players with `python -m wizard_extreme.arena`.

## Saving and replaying games

Play a new game between computer players, save it, and open the replay in your browser:

    python -m wizard_extreme.replay --new rule rule rule random

Open a saved game again:

    python -m wizard_extreme.replay games/<name>.json

Games are saved in the `games` folder, which is not uploaded to GitHub. A saved game holds every dealt hand and every choice, and it is checked against the rules when opened.

Add `--no-magician` to this command or to `wizard_extreme.arena` to play without the Black Magician. This is meant for early training: while the players still predict badly, he is worth far too much.

Recording is **off by default**, so training and large matches do not spend time or memory on it. To save a few sample games from a match, run `python -m wizard_extreme.arena --save 2`. From Python, create the game with `Game(record=True)` and call `save_game(game, path, names)` from `wizard_extreme/record.py`.

## Roadmap

### 1. Game engine
Code the entire game in Python: dealing, predictions, seals, the Black Magician, trick play and scoring. The main target is the 4-player game with the house rules below. The official rules can be played too, as a setting.

### 2. Testing
Check the engine for bugs before training anything on it, since agents would learn from any rule mistake. This includes unit tests for the rules and edge cases, plus large numbers of random games to confirm the rules always hold.

### 3. Training
Let agents play against each other and improve, most likely with some form of reinforcement learning. The exact method is still open. Agents need to learn connected skills: **predicting tricks** (or taking the Black Magician), **card play**, and **choosing which seal to return**. Progress will be measured against simple baselines, such as random and rule-based players.

### 4. Website
Build a site where you set up your situation (your hand, everyone's seals, cards played and scores) and get the recommended prediction or card.

## Rules summary

Based on the official German rulebook (Amigo, 2010), except where marked as a house rule.

**Cards:** 75 cards, numbered 1 to 15 in five colors: red, yellow, green, blue and violet (magenta). Red is always trump.

**Seals:** 5 red, 3 each of yellow, green, blue and violet, 4 white (jokers) and 6 black (penalties).

**Deal:** Every player gets 15 cards.

| Players | Official deck                     | Cards left out |
|---------|-----------------------------------|----------------|
| 3       | 1 to 9 in each color (45 cards)   | None in play   |
| 4       | 1 to 12 in each color (60 cards)  | None in play   |
| 5       | All 75 cards                      | None           |

**House rule used in this project (4 players):** play with all 75 cards instead of the official 60. Each player still gets 15, and the remaining 15 are out of the game, unseen by anyone. Agents are trained on this version, and the website's advice will be based on it.

**Prediction:** Starting to the dealer's left and going clockwise, each player does one of the following:

- Predicts how many tricks they will win and in which colors, taking one matching seal per trick. Predicting zero is allowed.
- Takes the Black Magician instead of predicting, if nobody has him yet (see below).

**House rule used in this project:** the predictions may not add up to 15, the number of tricks. So the last player to predict may not choose the number that would make the total exactly 15.

- A seal that was swapped for a white one still counts as one of that player's predicted tricks.
- The Black Magician counts as 0. The last player may always take him if he is still available.

If a color has run out in the middle, the player takes a seal of that color from any other player, who gets a white seal in exchange. Once all 4 white seals are gone, this is no longer possible (project rule, since the rulebook does not cover it).

**Play:** The player to the dealer's left leads the first trick with any card, and the winner of each trick leads the next. Players must follow the led color if they can. Otherwise they may play anything, including red. The highest red card wins the trick. If there is no red, the highest card of the led color wins.

**Returning seals:** The winner of a trick must immediately return a seal:

- The seal must match the led color. If red won a trick led in another color, the winner may return either red or the led color.
- A white seal can be returned for any trick.
- A winner with no matching seal but with a white one may choose: return the white seal, or keep it and take a black seal.
- A winner with neither a matching nor a white seal takes a black seal. If all 6 black seals are taken, nothing happens.

**The Black Magician:** His owner tries to spoil the other players' predictions, so that they have to take black seals.

- Only one player per round can have him, and nobody has to take him.
- His owner makes no prediction and has no seals for the whole round.
- His owner plays cards under the normal rules and can win tricks. Winning one has no effect on seals: they return nothing and take no black seal. They still lead the next trick.
- At the end of the round, his owner gets 4 penalty points, minus 1 for each black seal the other players took, but never below 0:

| Black seals taken by the others | Owner's penalty points |
|---------------------------------|------------------------|
| 0                               | 4                      |
| 1                               | 3                      |
| 2                               | 2                      |
| 3                               | 1                      |
| 4 or more                       | 0                      |

**Scoring:** At the end of the round, players get penalty points:

| Item                      | Penalty points                                             |
|---------------------------|------------------------------------------------------------|
| Each colored seal left    | 2                                                          |
| Each black seal           | 3                                                          |
| Each white seal left      | 4                                                          |
| Having the Black Magician | 4, minus 1 per black seal taken by others (never below 0)  |

**Game length:** One round per player, or six rounds with 3 players. The lowest total wins.

## What "optimal" means here

Wizard Extreme has hidden cards and more than two players, so the best move depends partly on how the opponents play. There is not always a single provably perfect move. In practice, the goal is the move that gives the best chance of **winning the whole game** against strong opponents.

This is not the same as taking the fewest penalty points in each round. The best move can depend on the total scores and the number of rounds left: a player who is far behind in the last round may need to take risks that a leader should avoid.
