"""Simple computer players, used as baselines for trained agents.

A player has one method, `choose(view, actions)`. It only gets what that player
may know (see `Game.view`), so it cannot cheat by looking at hidden cards.
"""

import random

from .engine import Color, trick_winner

RED = Color.RED


class RandomPlayer:
    """Picks any legal action with equal chance."""

    def __init__(self, seed=None):
        self.rng = random.Random(seed)

    def choose(self, view, actions):
        return self.rng.choice(actions)


class RulePlayer:
    """Follows a few fixed rules of thumb.

    Predicts one trick per strong card, tries to win tricks it has a seal for,
    and tries to lose the rest. With the Black Magician it tries to win tricks
    that the current winner has a seal for.

    The default settings were tuned by playing versions of it against each other
    (4 players, house rule).
    """

    def __init__(self, red_from=10, color_from=14, magician_at=6):
        self.red_from = red_from  # lowest red card counted as a trick
        self.color_from = color_from  # same for the other colors
        self.magician_at = magician_at  # take him if predicting fewer tricks

    def choose(self, view, actions):
        kind = actions[0][0]
        if len(actions) == 1:
            return actions[0]
        if kind in ("done", "magician", "take", "steal"):
            return self._predict(view, actions)
        if kind == "play":
            cards = [a[1] for a in actions]
            return ("play", self._lead(view, cards) if not view["trick"]
                    else self._follow(view, cards))
        return self._return(view, actions)

    def _strong(self, card):
        return card.value >= (self.red_from if card.color == RED else self.color_from)

    def _predict(self, view, actions):
        strong = [c for c in view["hand"] if self._strong(c)]
        if (self.magician_at is not None and ("magician",) in actions
                and len(strong) < self.magician_at):
            return ("magician",)
        mine = view["seals"][view["player"]]
        for color in Color:
            if mine[color] < sum(c.color == color for c in strong):
                options = [a for a in actions if a[0] in ("take", "steal")
                           and a[1] == color]
                if options:
                    # When stealing, hurt the player with the best total.
                    return min(options, key=lambda a: view["totals"][a[2]]
                               if a[0] == "steal" else 0)
        if ("done",) in actions:
            return ("done",)
        # The total may not equal the number of tricks: predict one more, in the
        # color of the best card not counted yet.
        def best_card(action):
            return max((c.value + (5 if c.color == RED else 0) for c in view["hand"]
                        if c.color == action[1] and not self._strong(c)), default=0)
        return max((a for a in actions if a[0] in ("take", "steal")), key=best_card)

    def _lead(self, view, cards):
        me = view["player"]
        if me != view["magician"]:
            mine = view["seals"][me]
            wanted = [c for c in cards if mine[c.color] and self._strong(c)]
            if wanted:
                return max(wanted, key=lambda c: (c.value, c.color == RED))
        return min(cards, key=lambda c: (c.color == RED, c.value))

    def _follow(self, view, cards):
        me, trick = view["player"], view["trick"]
        led = trick[0][1].color
        winning = [c for c in cards if trick_winner(trick + [(me, c)]) == me]
        losing = [c for c in cards if c not in winning]
        last = len(trick) == len(view["seals"]) - 1
        if me == view["magician"]:
            leader = trick_winner(trick)
            top = next(c for p, c in trick if p == leader)
            seals = view["seals"][leader]
            helps = seals[led] or seals[top.color] or view["white"][leader]
            winning = winning if helps else []
        else:
            mine = view["seals"][me]
            white = view["white"][me]
            winning = [c for c in winning if mine[led] or mine[c.color] or white]
        if winning:
            key = lambda c: (c.color == RED, c.value)
            return min(winning, key=key) if last else max(winning, key=key)
        if losing:
            return max(losing, key=lambda c: self._danger(view, c))
        # Forced to win an unwanted trick: spend the best card if it is certain,
        # otherwise play low and hope that someone goes higher.
        pick = max if last else min
        return pick(cards, key=lambda c: (c.color == RED, c.value))

    def _danger(self, view, card):
        """How much we want to get rid of a card."""
        useful = view["seals"][view["player"]][card.color] and self._strong(card)
        return (not useful, card.value + (15 if card.color == RED else 0))

    def _return(self, view, actions):
        colors = [a for a in actions if a[0] == "return"]
        if colors:
            # Keep the seal that the remaining hand is more likely to use.
            return min(colors, key=lambda a: sum(
                c.color == a[1] and self._strong(c) for c in view["hand"]))
        return ("return_white",)
