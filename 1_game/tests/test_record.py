import json
import random
import tempfile
import unittest
from pathlib import Path

from wizard_extreme import Game
from wizard_extreme.arena import run_game
from wizard_extreme.players import RandomPlayer, RulePlayer
from wizard_extreme.record import build_frames, game_to_dict, load_game, save_game
from wizard_extreme.replay import write_replay


def random_game(seed):
    n = 3 + seed % 3
    return run_game([RandomPlayer(seed * 10 + i) for i in range(n)], seed, seed % 2 == 0,
                    record=True)


class Records(unittest.TestCase):
    def test_saved_games_replay_to_the_same_result(self):
        texts = ""
        with tempfile.TemporaryDirectory() as folder:
            for seed in range(60):
                game = random_game(seed)
                record = load_game(save_game(game, Path(folder) / "g.json"))
                self.assertEqual(record, game_to_dict(game))
                frames = build_frames(record)
                self.assertEqual(frames[-1]["totals"], game.totals)
                plays = sum(f["kind"] == "play" for f in frames)
                tricks = sum(f["kind"] == "settle" for f in frames)
                self.assertEqual((plays, tricks), (15 * game.players * game.total_rounds,
                                                   15 * game.total_rounds))
                texts += " ".join(f["text"] for f in frames)
        for phrase in ("takes the Black Magician", "who gets a white seal",
                       "returns a white seal", "takes a black seal", "none are left",
                       "no seal changes hands", "chooses: returns a red seal"):
            self.assertIn(phrase, texts)

    def test_unfinished_games_can_be_replayed(self):
        for steps in (0, 1, 5, 40, 90):
            game, rng = Game(4, seed=3, record=True), random.Random(3)
            for _ in range(steps):
                game.apply(rng.choice(game.legal_actions()))
            self.assertTrue(build_frames(game_to_dict(game)))

    def test_recording_is_off_by_default_and_changes_nothing(self):
        for seed in range(5):
            plain = run_game([RulePlayer() for _ in range(4)], seed)
            recorded = run_game([RulePlayer() for _ in range(4)], seed, record=True)
            self.assertIsNone(plain.log)
            self.assertEqual(plain.totals, recorded.totals)
            with self.assertRaises(ValueError):
                game_to_dict(plain)

    def test_magician_setting_is_saved(self):
        game = run_game([RulePlayer() for _ in range(4)], 2, record=True,
                        use_magician=False)
        record = game_to_dict(game)
        self.assertFalse(record["use_magician"])
        self.assertTrue(all(f["magician"] is None for f in build_frames(record)))
        del record["use_magician"]  # games saved before the setting existed
        self.assertTrue(build_frames(record))

    def test_viewer_names_the_forbidden_prediction(self):
        game, rng = Game(4, seed=4, record=True, use_magician=False), random.Random(4)
        while game.round.phase.value == "predict":
            game.apply(rng.choice(game.legal_actions()))
        last = build_frames(game_to_dict(game))[-1]
        others = sum(last["predicted"]) - last["predicted"][last["player"]]
        self.assertIn(f"({15 - others} was not allowed.)", last["text"])

    def test_changed_records_are_rejected(self):
        record = game_to_dict(random_game(1))
        wrong_total = json.loads(json.dumps(record))
        wrong_total["totals"][0] += 1
        missing_move = json.loads(json.dumps(record))
        del missing_move["rounds"][0]["moves"][-20]
        for bad in (wrong_total, missing_move):
            with self.assertRaises(ValueError):
                build_frames(bad)

    def test_page_is_safe_with_odd_names(self):
        game = run_game([RulePlayer() for _ in range(4)], 1, record=True)
        record = game_to_dict(game, ["</script><b>", "Zoë", '"', "D"])
        with tempfile.TemporaryDirectory() as folder:
            page = write_replay(record, Path(folder) / "p.html").read_text(encoding="utf-8")
        self.assertEqual(page.count("</script>"), 1)
        self.assertNotIn("__REPLAY_DATA__", page)


if __name__ == "__main__":
    unittest.main()
