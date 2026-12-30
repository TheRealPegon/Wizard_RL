"""Replay a saved game in the browser.

    python -m wizard_extreme.replay games/<name>.json
    python -m wizard_extreme.replay --new rule rule rule random
"""

import argparse
import json
import random
import time
import webbrowser
from pathlib import Path

from .arena import make_player, run_game
from .record import build_frames, load_game, save_game

TEMPLATE = Path(__file__).with_name("replay_template.html")


def write_replay(record, path):
    """Write a self-contained web page that replays the game."""
    data = {"players": record["players"], "house_rule": record["house_rule"],
            "use_magician": record.get("use_magician", True),
            "frames": build_frames(record), "deals": [r["hands"] for r in record["rounds"]]}
    # "<" is escaped so that a player name can never end the script block.
    text = json.dumps(data).replace("<", "\\u003c")
    page = TEMPLATE.read_text(encoding="utf-8").replace("__REPLAY_DATA__", text)
    path = Path(path)
    path.write_text(page, encoding="utf-8")
    return path


def main():
    parser = argparse.ArgumentParser(description="Replay a Wizard Extreme game.")
    parser.add_argument("game", nargs="?", help="a saved game (.json)")
    parser.add_argument("--new", nargs="+", choices=("rule", "random"), metavar="PLAYER",
                        help="play a new game between 3 to 5 players: rule or random")
    parser.add_argument("--seed", type=int, help="repeat the same deal")
    parser.add_argument("--official", action="store_true",
                        help="official rules instead of the house rules")
    parser.add_argument("--no-magician", action="store_true",
                        help="play without the Black Magician")
    parser.add_argument("--no-open", action="store_true", help="do not open the browser")
    args = parser.parse_args()
    if bool(args.game) == bool(args.new):
        parser.error("give either a saved game or --new")
    if args.new:
        if not 3 <= len(args.new) <= 5:
            parser.error("a game needs 3 to 5 players")
        seed = random.randrange(10**6) if args.seed is None else args.seed
        players = [make_player(s, seed * 10 + i) for i, s in enumerate(args.new)]
        game = run_game(players, seed, not args.official, record=True,
                        use_magician=not args.no_magician)
        names = [f"{'ABCDE'[i]} ({s})" for i, s in enumerate(args.new)]
        source = save_game(game, f"games/{time.strftime('%Y-%m-%d_%H%M%S')}_{seed}.json",
                           names)
        print("Saved game:", source)
    else:
        source = Path(args.game)
    try:
        page = write_replay(load_game(source), source.with_suffix(".html"))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Cannot replay {source}: {error}\n")
    print("Replay page:", page)
    if not args.no_open:
        webbrowser.open(page.resolve().as_uri())


if __name__ == "__main__":
    main()
