"""Rules engine for Wizard Extreme. See README.md for the rules.

A Round is driven by `legal_actions()` and `apply(action)`. Actions are tuples:

  Prediction (one seal at a time, then finish):
    ("take", color)           take a seal from the middle
    ("steal", color, player)  middle is empty: take it from a player,
                              who gets a white seal
    ("magician",)             take the Black Magician
    ("done",)                 finish predicting
  Play:
    ("play", card)
  Returning a seal after winning a trick (forced choices are automatic):
    ("return", color)
    ("return_white",)
    ("take_black",)           nothing happens if no black seals are left
"""

import random
from enum import Enum, IntEnum
from typing import NamedTuple


class Color(IntEnum):
    RED = 0  # always trump
    YELLOW = 1
    GREEN = 2
    BLUE = 3
    VIOLET = 4


class Card(NamedTuple):
    color: Color
    value: int


class Phase(Enum):
    PREDICT = "predict"
    PLAY = "play"
    RETURN = "return"
    OVER = "over"


HAND_SIZE = 15
SEALS = (5, 3, 3, 3, 3)
WHITE_SEALS = 4
BLACK_SEALS = 6
OFFICIAL_MAX_VALUE = {3: 9, 4: 12, 5: 15}


def make_deck(max_value=15):
    return [Card(c, v) for c in Color for v in range(1, max_value + 1)]


def trick_winner(trick):
    """`trick` is a list of (player, card) in the order played."""
    led = trick[0][1].color
    reds = [pc for pc in trick if pc[1].color == Color.RED]
    candidates = reds or [pc for pc in trick if pc[1].color == led]
    return max(candidates, key=lambda pc: pc[1].value)[0]


class Round:
    def __init__(self, hands, dealer=0, magician_base=4, use_magician=True,
                 forbid_exact_total=True):
        self.n = len(hands)
        if self.n not in OFFICIAL_MAX_VALUE:
            raise ValueError("Wizard Extreme needs 3 to 5 players")
        cards = [c for hand in hands for c in hand]
        if len(set(cards)) != len(cards) or len({len(h) for h in hands}) != 1:
            raise ValueError("hands must be equal in size with no duplicate cards")
        self.hands = [sorted(h) for h in hands]
        self.hand_size = len(hands[0])
        self.dealer = dealer
        self.magician_base = magician_base
        self.use_magician = use_magician
        self.forbid_exact_total = forbid_exact_total
        self.magician = None
        self.middle = list(SEALS)
        self.middle_white = WHITE_SEALS
        self.middle_black = BLACK_SEALS
        self.seals = [[0] * len(Color) for _ in range(self.n)]
        self.white = [0] * self.n
        self.black = [0] * self.n
        self.phase = Phase.PREDICT
        self.current = (dealer + 1) % self.n
        self.predicted = 0  # players who have finished predicting
        self.trick = []
        self.history = []  # finished tricks: (list of (player, card), winner)

    @classmethod
    def deal(cls, players=4, dealer=0, house_rule=True, rng=None, **kwargs):
        """House rules: play with all 75 cards at every player count, and predictions
        may not add up to the number of tricks (unless set separately)."""
        kwargs.setdefault("forbid_exact_total", house_rule)
        if players not in OFFICIAL_MAX_VALUE:
            raise ValueError("Wizard Extreme needs 3 to 5 players")
        deck = make_deck(15 if house_rule else OFFICIAL_MAX_VALUE[players])
        (rng or random).shuffle(deck)
        hands = [deck[i * HAND_SIZE:(i + 1) * HAND_SIZE] for i in range(players)]
        return cls(hands, dealer, **kwargs)

    def legal_actions(self):
        p = self.current
        if self.phase is Phase.PREDICT:
            return self._prediction_actions(p)
        if self.phase is Phase.PLAY:
            hand = self.hands[p]
            if self.trick:
                led = self.trick[0][1].color
                hand = [c for c in hand if c.color == led] or hand
            return [("play", c) for c in hand]
        if self.phase is Phase.RETURN:
            return self._return_actions(p)
        return []

    def _prediction_actions(self, p):
        held = sum(self.seals[p])
        limit = self.hand_size
        actions = [("done",)]
        if self.forbid_exact_total and self.predicted == self.n - 1:
            # Everyone's predictions; a stolen seal still counts as its white one.
            total = sum(map(sum, self.seals)) + sum(self.white)
            if total == self.hand_size:
                actions = []
            if total == held:  # all others predicted 0: never get stuck at the limit
                limit -= 1
        if self.use_magician and self.magician is None and held == 0:
            actions.append(("magician",))
        if held < limit:
            for c in Color:
                if self.middle[c]:
                    actions.append(("take", c))
                elif self.middle_white:
                    actions += [("steal", c, q) for q in range(self.n)
                                if q != p and self.seals[q][c]]
        return actions

    def _return_actions(self, p):
        led = self.trick[0][1].color
        winning_card = next(c for q, c in self.trick if q == p)
        actions = [("return", c) for c in sorted({led, winning_card.color})
                   if self.seals[p][c]]
        if not actions:
            actions.append(("take_black",))
        if self.white[p]:
            actions.append(("return_white",))
        return actions

    def apply(self, action):
        if action not in self.legal_actions():
            raise ValueError(f"illegal action {action} in phase {self.phase.value}")
        kind, p = action[0], self.current
        if kind == "take":
            self.middle[action[1]] -= 1
            self.seals[p][action[1]] += 1
        elif kind == "steal":
            _, color, victim = action
            self.seals[victim][color] -= 1
            self.seals[p][color] += 1
            self.middle_white -= 1
            self.white[victim] += 1
        elif kind in ("magician", "done"):
            if kind == "magician":
                self.magician = p
            self.predicted += 1
            self.current = (p + 1) % self.n
            if self.predicted == self.n:
                self.phase = Phase.PLAY
        elif kind == "play":
            self._play(p, action[1])
        else:
            self._settle(p, action)

    def _play(self, p, card):
        self.hands[p].remove(card)
        self.trick.append((p, card))
        if len(self.trick) < self.n:
            self.current = (p + 1) % self.n
            return
        self.current = winner = trick_winner(self.trick)
        if winner == self.magician:
            self._end_trick()
            return
        self.phase = Phase.RETURN
        options = self._return_actions(winner)
        if len(options) == 1:
            self._settle(winner, options[0])

    def _settle(self, p, action):
        if action[0] == "return":
            self.seals[p][action[1]] -= 1
            self.middle[action[1]] += 1
        elif action[0] == "return_white":
            self.white[p] -= 1
            self.middle_white += 1
        elif self.middle_black:
            self.black[p] += 1
            self.middle_black -= 1
        self._end_trick()

    def _end_trick(self):
        self.history.append((self.trick, self.current))
        self.trick = []
        self.phase = Phase.PLAY if self.hands[self.current] else Phase.OVER

    def scores(self):
        """Penalty points per player. Lower is better."""
        if self.phase is not Phase.OVER:
            raise ValueError("the round is not over")
        points = [2 * sum(self.seals[p]) + 3 * self.black[p] + 4 * self.white[p]
                  for p in range(self.n)]
        if self.magician is not None:
            points[self.magician] = max(0, self.magician_base - sum(self.black))
        return points

    def view(self, player):
        """Everything `player` is allowed to know; other hands are not included."""
        return {
            "player": player,
            "hand": list(self.hands[player]),
            "phase": self.phase,
            "current": self.current,
            "dealer": self.dealer,
            "use_magician": self.use_magician,
            "forbid_exact_total": self.forbid_exact_total,
            "magician": self.magician,
            "seals": [list(s) for s in self.seals],
            "white": list(self.white),
            "black": list(self.black),
            "middle": list(self.middle),
            "middle_white": self.middle_white,
            "middle_black": self.middle_black,
            "trick": list(self.trick),
            "history": [(list(t), w) for t, w in self.history],
        }


class Game:
    """A full game: one round per player, or six rounds with 3 players.

    Use `record=True` to be able to save the game. It is off by default because
    training does not need it. `use_magician=False` plays without the Black Magician.
    """

    def __init__(self, players=4, house_rule=True, seed=None, record=False,
                 use_magician=True):
        self.players = players
        self.house_rule = house_rule
        self.use_magician = use_magician
        self.rng = random.Random(seed)
        self.total_rounds = 6 if players == 3 else players
        self.totals = [0] * players
        self.rounds_played = 0
        # If recording, per round: dealer, dealt hands, every (player, action).
        self.log = [] if record else None
        self.round = self._deal()

    def _deal(self):
        r = Round.deal(self.players, self.rounds_played % self.players,
                       self.house_rule, self.rng, use_magician=self.use_magician)
        if self.log is not None:
            self.log.append({"dealer": r.dealer, "hands": [list(h) for h in r.hands],
                             "moves": []})
        return r

    @property
    def over(self):
        return self.rounds_played == self.total_rounds

    def legal_actions(self):
        return [] if self.over else self.round.legal_actions()

    def apply(self, action):
        if self.over:
            raise ValueError("the game is over")
        player = self.round.current
        self.round.apply(action)
        if self.log is not None:
            self.log[-1]["moves"].append((player, action))
        if self.round.phase is Phase.OVER:
            self.totals = [t + s for t, s in zip(self.totals, self.round.scores())]
            self.rounds_played += 1
            if not self.over:
                self.round = self._deal()

    def view(self, player):
        """The round as `player` sees it, plus the standing of the whole game."""
        return {
            **self.round.view(player),
            "totals": list(self.totals),
            "rounds_played": self.rounds_played,
            "total_rounds": self.total_rounds,
        }

    def winners(self):
        """Players tied for the lowest total."""
        if not self.over:
            raise ValueError("the game is not over")
        best = min(self.totals)
        return [p for p, t in enumerate(self.totals) if t == best]
