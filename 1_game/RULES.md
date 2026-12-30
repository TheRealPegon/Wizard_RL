# Wizard Extreme rules

The rules used in this project, including our house rules.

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
