# Training plan

How we teach agents to play Wizard Extreme well. See also the [rules](../1_game/RULES.md) and the [project overview](../README.md).

**Status:** planning. No training code has been written yet.

## Goal

An agent that gives itself the best chance of **winning the whole game** with 4 players and the house rules (75 cards, predictions may not add up to 15).

The first milestone is to clearly beat three rule-based players. An even match would be a 25% win rate.

## Method

**Reinforcement learning through self-play:** agents play many games against copies of themselves and learn from the results.

The specific method to try first is **Deep Monte Carlo**. After each game, a neural network learns to answer: "If I make this move in this situation, how does it usually turn out?" It gives a value to every legal move, so the website could later show how good each option is, not just the best one.

## Two networks

Predicting and playing cards are different skills, so each gets its own network.

| Network        | What it sees                                                                                                       | What it decides                             |
|----------------|--------------------------------------------------------------------------------------------------------------------|---------------------------------------------|
| **Prediction** | Own hand, position, each earlier player's choice in order                                                          | Which seals to take                         |
| **Card play**  | Own hand, everyone's original predictions and remaining seals, all cards played so far, place in the current trick | Which card to play and which seal to return |

Both also see the total scores and the rounds left, which matter once the goal is to win the whole game. Neither ever sees hidden cards.

They are trained together, because a good prediction depends on how well the cards are played afterwards.

### Position

Position matters most when predicting: later players know what the earlier ones chose, and the last player is restricted by the rule of 15. All positions share one prediction network, which is told the position and the earlier choices, so it can learn to play each position differently.

**Experiment for later:** train a separate prediction network for each position with the same number of games, let the two versions play each other, and keep the winner.

## Steps

1. **Prepare the engine:** let players see everyone's original predictions during card play. At the moment they only see the seals that are left.
2. **Set up PyTorch** in a separate environment inside the project folder.
3. **Trial run:** train briefly on single rounds without the Black Magician, aiming for few penalty points. This is to find problems and measure the speed, so that we can estimate how long a full run takes.
4. **Full training** on single rounds without the Black Magician, until play is good enough (see below).
5. **Add the Black Magician** and keep training, so the agents learn when to take him, how to play him and how to play against him.
6. **Switch the goal** from few penalty points per round to winning the whole game.
7. **Run the position experiment** described above.

## When to add the Black Magician

He is left out at first because he is worth far too much while the players predict badly. He comes in once play is good enough:

> When four trained agents play each other, the total number of seals chosen in a round is **typically between 13 and 17**.

There are 15 tricks in a round, so a total close to 15 means the agents, taken together, can roughly foresee how the round will go. (Exactly 15 is not allowed by the house rule.)

Proposed details, to adjust after the trial run:

- **"Typically"** means in at least 80% of rounds, measured on deals that were not used for training.
- **The predictions must also be accurate for each player.** The total alone can be right by accident: random players average 15.6 seals per round, yet each misses their own prediction by 3.3 tricks. So the average miss per player should also be clearly below the rule-based player's 1.35 tricks.

Starting point, over 4,000 rounds without the Black Magician, with four players of the same kind:

| Players    | Average total | Rounds with 13 to 17 | Exact predictions | Average miss per player |
|------------|---------------|----------------------|-------------------|-------------------------|
| Random     | 15.6          | 23.5%                | 9.4%              | 3.33 tricks             |
| Rule-based | 11.2          | 17.6%                | 28.9%             | 1.35 tricks             |

## Measuring progress

- **Win rate** against three rule-based players, on deals that were not used for training.
- **Win rate against older versions** of the agent, to check that it is still improving.
- **Average penalty points** per round.
- **Predictions:** the total number of seals chosen per round, and how far each player's prediction is from the tricks they won.
- **Sample games** saved now and then, to watch in the replay viewer. Other training games are not saved.

Current baseline, over 4,000 games per line with the house rules:

| Player     | Opponents | Black Magician | Win rate | Penalty points per game |
|------------|-----------|----------------|----------|-------------------------|
| Rule-based | 3 random  | No             | 98.4%    | 10.5                    |
| Rule-based | 3 random  | Yes            | 99.4%    | 3.5                     |

## Possible future work

**Search on top of the trained networks:** for one situation, simulate many possible deals of the hidden cards and pick the move that does best on average. This could make the website's advice stronger, but it is not part of the current plan.
