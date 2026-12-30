# Wizard RL

Finding the best play in any situation in the card game **Wizard**.

The project has three parts: a full implementation of the game in Python, agents that learn strong strategy by playing against each other, and a website where you can enter a game situation and see what the computer recommends.

**Status:** planning. No code has been written yet.

## Roadmap

### 1. Game engine
Code the entire game in Python: dealing, trump, bidding, trick play and scoring, for 3 to 6 players.

### 2. Testing
Check the engine for bugs before training anything on it, since agents would learn from any rule mistake. This includes unit tests for the rules and edge cases, plus large numbers of random games to confirm the rules always hold.

### 3. Training
Let agents play against each other and improve, most likely with some form of reinforcement learning. The exact method is still open. Agents need to learn two connected skills: **bidding** and **card play**. Progress will be measured against simple baselines, such as random and rule-based players.

### 4. Website
Build a site where you set up your situation (your hand, trump, bids, cards played and scores) and get the recommended bid or card.

## Rules summary

**Deck:** 60 cards: a standard 52-card deck, plus 4 Wizards and 4 Jesters.

**Rounds:** Each player gets 1 card in round 1, 2 cards in round 2, and so on until the whole deck is dealt.

| Players | Rounds |
|---------|--------|
| 3       | 20     |
| 4       | 15     |
| 5       | 12     |
| 6       | 10     |

**Trump:** After the deal, the next card is turned up and its suit is trump. If it is a Jester, there is no trump. If it is a Wizard, the dealer picks the trump suit. In the final round there is no card left to turn up, so there is no trump.

**Bidding:** Starting to the dealer's left, each player says how many tricks they expect to win.

**Play:** The player to the dealer's left leads the first trick, and the winner of each trick leads the next. Players must follow the led suit if they can, but a Wizard or Jester may be played at any time.

- If a Wizard is led, the other players may play anything.
- If a Jester is led, the first card that is not a Jester sets the suit to follow. If that card is a Wizard, there is no suit to follow.

**Winning a trick:** In order of priority:

1. The first Wizard played
2. The highest trump
3. The highest card of the led suit
4. If only Jesters were played, the first Jester

**Scoring:**

- Exact bid: 20 points, plus 10 per trick won
- Missed bid: minus 10 points per trick over or under

The highest total score after the last round wins.

## What "optimal" means here

Wizard has hidden cards and more than two players, so the best move depends partly on how the opponents play. There is not always a single provably perfect move. In practice, the goal is the move with the best expected result against strong opponents.

## Open questions

- **House rules:** Should the engine support variants, such as forbidding total bids from equaling the number of tricks?
- **Objective:** Should agents maximize their average score, or their chance of winning the whole game? These can lead to different plays, especially in late rounds.
- **Player count:** Start with one player count, or train for 3 to 6 from the beginning?
