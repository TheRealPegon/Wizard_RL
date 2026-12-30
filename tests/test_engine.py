import random
import unittest

from wizard_extreme import Card, Color, Game, Phase, Round, make_deck
from wizard_extreme.engine import trick_winner

R, Y, G, B, V = Color


def cards(text):
    """'R15 V2' -> [Card(RED, 15), Card(VIOLET, 2)]"""
    return [Card(Color("RYGBV".index(t[0])), int(t[1:]))
            for t in text.split()]


def setup(*hands, **seals):
    """A round in the play phase; player 0 leads. Seals are set directly."""
    r = Round([cards(h) for h in hands], dealer=len(hands) - 1)
    for _ in hands:
        r.apply(("done",))
    for name, color, count in seals.get("give", []):
        r.seals[name][color] += count
        r.middle[color] -= count
    for name in seals.get("white", []):
        r.white[name] += 1
        r.middle_white -= 1
    return r


def play(r, text):
    for c in cards(text):
        r.apply(("play", c))


class Deck(unittest.TestCase):
    def test_house_rule_leaves_15_cards_out(self):
        r = Round.deal(4, rng=random.Random(1))
        dealt = [c for h in r.hands for c in h]
        self.assertEqual([len(h) for h in r.hands], [15] * 4)
        self.assertEqual(len(set(dealt)), 60)
        self.assertEqual(len(make_deck()), 75)
        self.assertGreater(max(c.value for c in dealt), 12)

    def test_official_decks_are_fully_dealt(self):
        for n, top in ((3, 9), (4, 12), (5, 15)):
            r = Round.deal(n, house_rule=False)
            self.assertEqual({c for h in r.hands for c in h}, set(make_deck(top)))

    def test_player_count(self):
        for n in (2, 6):
            with self.assertRaises(ValueError):
                Round.deal(n)


class Prediction(unittest.TestCase):
    def test_order_starts_left_of_dealer(self):
        r = Round.deal(4, dealer=2)
        order = []
        while r.phase is Phase.PREDICT:
            order.append(r.current)
            r.apply(("done",))
        self.assertEqual(order, [3, 0, 1, 2])
        self.assertEqual(r.current, 3)

    def test_only_one_magician_and_not_with_seals(self):
        r = Round.deal(4, dealer=3)
        r.apply(("take", R))
        self.assertNotIn(("magician",), r.legal_actions())
        r.apply(("done",))
        r.apply(("magician",))
        self.assertEqual(r.current, 2)
        self.assertNotIn(("magician",), r.legal_actions())

    def test_magician_can_be_turned_off(self):
        for seed in range(30):
            rng = random.Random(seed)
            g = Game(3 + seed % 3, seed=seed, use_magician=False)
            while not g.over:
                self.assertNotIn(("magician",), g.legal_actions())
                g.apply(rng.choice(g.legal_actions()))
                self.assertIsNone(g.round.magician)

    def predict(self, r, count):
        for _ in range(count):
            r.apply(next(a for a in r.legal_actions() if a[0] in ("take", "steal")))
        return ("done",) in r.legal_actions()

    def test_last_player_may_not_make_the_total_15(self):
        for house_rule, expected in ((True, False), (False, True)):
            for own in range(8):
                r = Round.deal(4, house_rule=house_rule, rng=random.Random(1))
                for count in (5, 4, 2):  # 11, including seals taken from others
                    self.assertTrue(self.predict(r, count))
                    r.apply(("done",))
                self.assertEqual(self.predict(r, own), expected if own == 4 else True)

    def test_total_of_15_is_fine_before_the_last_player(self):
        r = Round.deal(4)
        for count in (8, 7, 0):
            self.assertTrue(self.predict(r, count))
            r.apply(("done",))
        self.assertNotIn(("done",), r.legal_actions())  # so 0 is not allowed
        self.assertIn(("magician",), r.legal_actions())

    def test_last_player_never_gets_stuck(self):
        r = Round.deal(4)
        for _ in range(3):
            r.apply(("done",))
        self.assertTrue(self.predict(r, 14))
        self.assertEqual(r.legal_actions(), [("done",)])

    def test_magician_counts_as_zero(self):
        r = Round.deal(4)
        r.apply(("magician",))
        for count in (6, 5):
            self.predict(r, count)
            r.apply(("done",))
        self.assertFalse(self.predict(r, 4))

    def test_steal_only_when_middle_is_empty(self):
        r = Round.deal(4, dealer=3)
        for _ in range(3):
            r.apply(("take", B))
        r.apply(("done",))
        self.assertNotIn(("take", B), r.legal_actions())
        r.apply(("steal", B, 0))
        self.assertEqual((r.seals[0][B], r.seals[1][B], r.white[0]), (2, 1, 1))
        self.assertNotIn(("steal", G, 0), r.legal_actions())

    def test_no_steal_without_white_seals(self):
        r = Round.deal(4, dealer=3)
        for _ in range(3):
            r.apply(("take", B))
        r.apply(("done",))
        r.middle_white = 0
        self.assertFalse([a for a in r.legal_actions() if a[0] == "steal"])


class Tricks(unittest.TestCase):
    def test_must_follow_suit(self):
        r = setup("V2 R1", "V3 R2", "G4 R3")
        play(r, "V2")
        self.assertEqual(r.legal_actions(), [("play", Card(V, 3))])
        with self.assertRaises(ValueError):
            r.apply(("play", Card(R, 2)))
        play(r, "V3")
        self.assertEqual(len(r.legal_actions()), 2)

    def test_rulebook_example_tricks(self):
        # Players: 0 Frank, 1 Sabine, 2 Katrin, 3 Peter
        r = setup("V2 Y10 V8", "V11 Y4 R3", "V7 Y2 V1", "G12 Y9 G8",
                  give=[(1, V, 2), (1, R, 1)])
        play(r, "V2 V11 V7 G12")
        self.assertEqual((r.current, r.seals[1][V]), (1, 1))
        play(r, "Y4 Y2 Y9 Y10")
        self.assertEqual((r.current, r.black[0]), (0, 1))
        play(r, "V8 R3 V1 G8")
        self.assertEqual((r.current, r.phase), (1, Phase.RETURN))
        self.assertEqual(set(r.legal_actions()), {("return", R), ("return", V)})

    def test_highest_red_wins(self):
        trick = list(enumerate(cards("Y15 R1 R2 Y14")))
        self.assertEqual(trick_winner(trick), 2)

    def test_off_color_never_wins(self):
        self.assertEqual(trick_winner(list(enumerate(cards("Y1 G15 B15")))), 0)

    def test_red_led_needs_red_seal(self):
        r = setup("R5", "R4", "Y3", give=[(0, Y, 1)])
        play(r, "R5 R4 Y3")
        self.assertEqual((r.black[0], r.seals[0][Y]), (1, 1))

    def test_white_may_be_kept_for_a_black(self):
        for action, white, black in ((("return_white",), 0, 0), (("take_black",), 1, 1)):
            r = setup("Y5", "Y4", "Y3", white=[0])
            play(r, "Y5 Y4 Y3")
            self.assertEqual(set(r.legal_actions()), {("return_white",), ("take_black",)})
            r.apply(action)
            self.assertEqual((r.white[0], r.black[0]), (white, black))

    def test_no_voluntary_black_with_matching_seal(self):
        r = setup("Y5", "Y4", "Y3", give=[(0, Y, 1)], white=[0])
        play(r, "Y5 Y4 Y3")
        self.assertEqual(set(r.legal_actions()), {("return", Y), ("return_white",)})

    def test_seventh_black_is_free(self):
        r = setup("Y9 Y8 Y7 Y6 Y5 Y4 Y3", "B1 B2 B3 B4 B5 B6 B7", "G1 G2 G3 G4 G5 G6 G7")
        for i in range(7):
            play(r, f"Y{9 - i} B{i + 1} G{i + 1}")
        self.assertEqual((r.black[0], r.scores()), (6, [18, 0, 0]))

    def test_magician_takes_no_black(self):
        r = Round([cards("Y5"), cards("Y4"), cards("Y3")], dealer=2)
        for a in (("magician",), ("done",), ("done",)):
            r.apply(a)
        play(r, "Y5 Y4 Y3")
        self.assertEqual((r.black, r.scores()), ([0, 0, 0], [4, 0, 0]))


class Scoring(unittest.TestCase):
    def test_rulebook_example(self):
        r = Round.deal(4)
        r.phase = Phase.OVER
        r.black, r.white, r.magician = [1, 0, 0, 1], [0, 1, 0, 0], 2
        r.seals[3][Y] = 1
        self.assertEqual(r.scores(), [3, 4, 2, 5])

    def test_magician_never_below_zero(self):
        r = Round.deal(4)
        r.phase = Phase.OVER
        r.black, r.magician = [3, 2, 0, 0], 2
        self.assertEqual(r.scores()[2], 0)


class RandomGames(unittest.TestCase):
    def check(self, r, dealt):
        for c in Color:
            assert r.middle[c] + sum(s[c] for s in r.seals) == (5 if c == R else 3)
        assert r.middle_white + sum(r.white) == 4
        assert r.middle_black + sum(r.black) == 6
        assert min(r.middle + r.white + r.black + [r.middle_white, r.middle_black]) >= 0
        assert min(min(s) for s in r.seals) >= 0
        seen = [c for h in r.hands for c in h] + [c for _, c in r.trick]
        seen += [c for t, _ in r.history for _, c in t]
        assert len(seen) == len(dealt) and set(seen) == dealt
        if r.magician is not None:
            m = r.magician
            assert not (sum(r.seals[m]) or r.white[m] or r.black[m])

    def check_history(self, r, hands):
        """Re-check every finished trick with separately written rules."""
        leader = (r.dealer + 1) % r.n
        for trick, winner in r.history:
            assert [p for p, _ in trick] == [(leader + i) % r.n for i in range(r.n)]
            led = trick[0][1].color
            for p, c in trick:
                assert c.color == led or all(h.color != led for h in hands[p])
                hands[p].remove(c)
            strength = {p: c.value + (100 if c.color == R else 0)
                        if c.color in (R, led) else 0 for p, c in trick}
            assert all(strength[winner] > s for p, s in strength.items() if p != winner)
            leader = winner
        assert len(r.history) == 15 and not any(hands)

    def test_random_games(self):
        seen = set()
        for seed in range(400):
            rng = random.Random(seed)
            n = 3 + seed % 3
            g = Game(n, house_rule=seed % 2 == 0, seed=seed)
            rounds = 0
            while not g.over:
                r = g.round
                hands = [list(h) for h in r.hands]
                dealt = {c for h in hands for c in h}
                assert r.dealer == rounds % n
                before = list(g.totals)
                while r.phase is not Phase.OVER:
                    options = g.legal_actions()
                    assert options and len(options) == len(set(options))
                    action = rng.choice(options)
                    seen.add(action[0])
                    g.apply(action)
                    self.check(r, dealt)
                self.check_history(r, hands)
                assert g.totals == [a + b for a, b in zip(before, r.scores())]
                rounds += 1
            assert rounds == (6 if n == 3 else n)
            assert g.winners()
        self.assertEqual(seen, {"take", "steal", "magician", "done", "play",
                                "return", "return_white", "take_black"})

    def test_lowest_total_wins_and_ties_are_shared(self):
        g = Game(4)
        with self.assertRaises(ValueError):
            g.winners()
        g.rounds_played = 4
        g.totals = [9, 3, 12, 5]
        self.assertEqual(g.winners(), [1])
        g.totals = [9, 3, 12, 3]
        self.assertEqual(g.winners(), [1, 3])

    def test_game_view_has_standings(self):
        g = Game(4, seed=1)
        rng = random.Random(1)
        while g.rounds_played < 1:
            g.apply(rng.choice(g.legal_actions()))
        v = g.view(2)
        self.assertEqual((v["totals"], v["rounds_played"], v["total_rounds"]),
                         (g.totals, 1, 4))
        self.assertEqual(v["hand"], g.round.hands[2])

    def test_view_hides_other_hands(self):
        r = Round.deal(4)
        text = repr(r.view(0))
        for hand in r.hands[1:]:
            for c in hand:
                self.assertNotIn(repr(c), text)


if __name__ == "__main__":
    unittest.main()
