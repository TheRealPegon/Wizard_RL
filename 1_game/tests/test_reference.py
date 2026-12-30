"""Compare the engine with a second, separately written version of the rules.

The reference shares no code with the engine. At every move it works out the
full set of legal actions, and at the end of each round the scores.
"""
import random
import unittest
from collections import Counter

from wizard_extreme import Phase, Round

RED = 0


class Reference:
    def __init__(self, hands, dealer, banned_sum=False):
        self.n = len(hands)
        self.banned_sum = banned_sum
        self.guess = [0] * self.n
        self.hands = [{(int(c), v) for c, v in h} for h in hands]
        self.own = [Counter() for _ in hands]  # keys: 0-4, "white", "black"
        self.turn = (dealer + 1) % self.n
        self.waiting = self.n  # players still to predict
        self.boss = None
        self.table = []
        self.must_return = False

    def used(self, seal):
        return sum(o[seal] for o in self.own)

    def colored(self, p):
        return sum(self.own[p][c] for c in range(5))

    def legal(self):
        me = self.own[self.turn]
        if self.waiting:
            out = {("done",)}
            last = self.banned_sum and self.waiting == 1
            if last and sum(self.guess) == 15:
                out = set()
            if self.boss is None and not self.colored(self.turn):
                out.add(("magician",))
            alone = last and sum(self.guess) == self.guess[self.turn]
            if self.colored(self.turn) < (14 if alone else 15):
                for c in range(5):
                    if self.used(c) < (5 if c == RED else 3):
                        out.add(("take", c))
                    elif self.used("white") < 4:
                        out |= {("steal", c, q) for q in range(self.n)
                                if q != self.turn and self.own[q][c] > 0}
            return out
        if self.must_return:
            led = self.table[0][1][0]
            colors = {led}
            if any(c == RED for _, (c, _) in self.table):
                colors.add(RED)
            out = {("return", c) for c in colors if me[c]}
            if not out:
                out = {("take_black",)}
            if me["white"]:
                out.add(("return_white",))
            return out
        hand = self.hands[self.turn]
        if self.table:
            led = self.table[0][1][0]
            if any(c == led for c, _ in hand):
                hand = {x for x in hand if x[0] == led}
        return {("play", x) for x in hand}

    def do(self, a):
        me = self.own[self.turn]
        if a[0] in ("take", "steal"):
            self.guess[self.turn] += 1
        if a[0] == "take":
            me[a[1]] += 1
        elif a[0] == "steal":
            me[a[1]] += 1
            self.own[a[2]][a[1]] -= 1
            self.own[a[2]]["white"] += 1
        elif a[0] in ("done", "magician"):
            if a[0] == "magician":
                self.boss = self.turn
            self.waiting -= 1
            self.turn = (self.turn + 1) % self.n
        elif a[0] == "play":
            self.hands[self.turn].remove(a[1])
            self.table.append((self.turn, a[1]))
            self.turn = (self.turn + 1) % self.n
            if len(self.table) == self.n:
                best_p, best = self.table[0]
                for p, (c, v) in self.table[1:]:
                    if (c == best[0] and v > best[1]) or (c == RED != best[0]):
                        best_p, best = p, (c, v)
                self.turn = best_p
                self.must_return = best_p != self.boss
                if not self.must_return:
                    self.table = []
                elif len(self.legal()) == 1:
                    self.do(next(iter(self.legal())))
        else:
            if a[0] == "return":
                me[a[1]] -= 1
            elif a[0] == "return_white":
                me["white"] -= 1
            elif self.used("black") < 6:
                me["black"] += 1
            self.table = []
            self.must_return = False

    def scores(self):
        out = [2 * self.colored(p) + 3 * o["black"] + 4 * o["white"]
               for p, o in enumerate(self.own)]
        if self.boss is not None:
            out[self.boss] = max(4 - self.used("black"), 0)
        return out


def plain(action):
    if action[0] == "play":
        return ("play", (int(action[1].color), action[1].value))
    return tuple(x if isinstance(x, str) else int(x) for x in action)


def pick(rng, options, greed):
    """Random play that sometimes keeps bidding, to reach rare situations."""
    grabs = [a for a in options if a[0] in ("take", "steal")]
    return rng.choice(grabs if grabs and rng.random() < greed else options)


class AgainstReference(unittest.TestCase):
    def test_engine_matches_reference(self):
        rare = Counter()
        for seed in range(1500):
            rng = random.Random(seed)
            n = 3 + seed % 3
            banned_sum = seed % 5 != 0
            r = Round.deal(n, rng.randrange(n), seed % 4 != 0, rng,
                           forbid_exact_total=banned_sum)
            ref = Reference(r.hands, r.dealer, banned_sum)
            greed = rng.choice([0, 0.5, 0.9])
            while r.phase is not Phase.OVER:
                options = r.legal_actions()
                assert options, seed
                rare["15 blocked"] += r.phase is Phase.PREDICT and ("done",) not in options
                assert r.current == ref.turn, seed
                assert {plain(a) for a in options} == ref.legal(), seed
                rare["whites gone"] += r.phase is Phase.PREDICT and r.middle_white == 0
                rare["blacks gone"] += r.middle_black == 0
                a = pick(rng, options, greed)
                rare[a[0]] += 1
                r.apply(a)
                ref.do(plain(a))
            assert r.scores() == ref.scores(), seed
        for event in ("15 blocked", "whites gone", "blacks gone", "steal", "magician",
                      "return_white", "take_black"):
            self.assertGreater(rare[event], 50, event)


if __name__ == "__main__":
    unittest.main()
