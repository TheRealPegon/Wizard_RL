"""Play many games between computer players and report the results.

    python -m wizard_extreme.arena --games 4000
"""

import argparse
import math
import os
from concurrent.futures import ProcessPoolExecutor

from .engine import Game
from .players import RandomPlayer, RulePlayer
from .record import save_game


def run_game(players, seed, house_rule=True, record=False, use_magician=True):
    """Plays a full game and returns it."""
    game = Game(len(players), house_rule, seed, record, use_magician)
    while not game.over:
        p = game.round.current
        game.apply(players[p].choose(game.view(p), game.legal_actions()))
    return game


def play_game(players, seed, house_rule=True, use_magician=True):
    """Returns (share of the win, total penalty points) for each seat."""
    game = run_game(players, seed, house_rule, use_magician=use_magician)
    winners = game.winners()
    shares = [1 / len(winners) if p in winners else 0 for p in range(len(players))]
    return shares, game.totals


def make_player(spec, seed):
    """`spec` is "random", "rule", or a dict of RulePlayer settings."""
    if spec == "random":
        return RandomPlayer(seed)
    return RulePlayer(**(spec if isinstance(spec, dict) else {}))


def _batch(job):
    hero, others, seeds, house_rule, use_magician = job
    out = []
    for seed in seeds:
        n = len(others) + 1
        # Each deal is played once per seat, so seats and cards even out.
        shares = points = 0
        for seat in range(n):
            specs = others[:seat] + [hero] + others[seat:]
            players = [make_player(s, seed * 10 + i) for i, s in enumerate(specs)]
            share, total = play_game(players, seed, house_rule, use_magician)
            shares += share[seat] / n
            points += total[seat] / n
        out.append((shares, points))
    return out


def evaluate(hero, others, games=4000, house_rule=True, first_seed=0, workers=None,
             use_magician=True):
    """One `hero` against `others`: win rate, its 95% margin, average points."""
    n = len(others) + 1
    deals = max(2, games // n)
    workers = workers or max(1, min(8, (os.cpu_count() or 2) - 1))
    seeds = range(first_seed, first_seed + deals)
    jobs = [(hero, others, seeds[i::workers], house_rule, use_magician) for i in range(workers)]
    with ProcessPoolExecutor(workers) as pool:
        results = [r for batch in pool.map(_batch, jobs) for r in batch]
    wins = [w for w, _ in results]
    mean = sum(wins) / deals
    var = sum((w - mean) ** 2 for w in wins) / (deals - 1)
    return mean, 1.96 * math.sqrt(var / deals), sum(p for _, p in results) / deals


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--games", type=int, default=4000)
    parser.add_argument("--official", action="store_true",
                        help="official rules instead of the house rules")
    parser.add_argument("--no-magician", action="store_true",
                        help="play without the Black Magician")
    parser.add_argument("--save", type=int, default=0, metavar="N",
                        help="also save N sample games per matchup for the replay viewer")
    args = parser.parse_args()
    print(f"{'Player':8} {'Opponents':10} {'Win rate':>17} {'Points per game':>16}")
    for hero, other in (("rule", "random"), ("random", "rule")):
        win, margin, points = evaluate(hero, [other] * 3, args.games, not args.official,
                                       use_magician=not args.no_magician)
        print(f"{hero:8} 3x {other:7} {win:9.1%} +/-{margin:4.1%} {points:16.1f}")
        for seed in range(args.save):
            specs = [hero] + [other] * 3
            players = [make_player(s, seed * 10 + i) for i, s in enumerate(specs)]
            game = run_game(players, seed, not args.official, record=True,
                            use_magician=not args.no_magician)
            names = [f"{'ABCD'[i]} ({s})" for i, s in enumerate(specs)]
            print("  saved", save_game(game, f"games/{hero}_vs_{other}_{seed}.json", names))


if __name__ == "__main__":
    main()
