import unittest

from wizard_extreme import Card, Color, Game
from wizard_extreme.arena import evaluate, play_game
from wizard_extreme.players import RandomPlayer, RulePlayer

R, Y, G, B, V = Color


def view(trick, seals, magician=None, player=0):
    return {"player": player, "trick": trick, "seals": seals, "white": [0, 0, 0],
            "magician": magician, "hand": []}


NONE = [0] * 5
YELLOW = [0, 1, 0, 0, 0]


class Players(unittest.TestCase):
    def test_games_finish_legally(self):
        # Game.apply rejects illegal actions, so finishing means all were legal.
        for seed in range(60):
            n = 3 + seed % 3
            players = [RulePlayer() if i % 2 else RandomPlayer(seed) for i in range(n)]
            shares, totals = play_game(players, seed, house_rule=seed % 2 == 0)
            self.assertAlmostEqual(sum(shares), 1)
            self.assertEqual(len(totals), n)

    def test_same_seed_same_game(self):
        def run():
            return play_game([RulePlayer(), RandomPlayer(1), RulePlayer()], 5)
        self.assertEqual(run(), run())

    def follow(self, v, *cards):
        return RulePlayer().choose(v, [("play", c) for c in cards])[1]

    def test_wins_cheaply_when_last_and_wanted(self):
        v = view([(1, Card(Y, 5)), (2, Card(Y, 7))], [YELLOW, NONE, NONE])
        self.assertEqual(self.follow(v, Card(Y, 3), Card(Y, 9), Card(Y, 15)), Card(Y, 9))

    def test_ducks_with_highest_losing_card(self):
        v = view([(1, Card(Y, 5)), (2, Card(Y, 7))], [NONE, NONE, NONE])
        self.assertEqual(self.follow(v, Card(Y, 3), Card(Y, 6), Card(Y, 15)), Card(Y, 6))

    def test_magician_spoils_only_useful_tricks(self):
        trick = [(1, Card(Y, 5)), (2, Card(Y, 7))]
        cards = Card(Y, 3), Card(Y, 9)
        needs = view(trick, [NONE, NONE, YELLOW], magician=0)
        self.assertEqual(self.follow(needs, *cards), Card(Y, 9))
        does_not = view(trick, [NONE, YELLOW, NONE], magician=0)
        self.assertEqual(self.follow(does_not, *cards), Card(Y, 3))

    def test_rule_player_beats_random(self):
        win, margin, _ = evaluate("rule", ["random"] * 3, games=400, workers=2)
        self.assertGreater(win - margin, 0.7)


if __name__ == "__main__":
    unittest.main()
