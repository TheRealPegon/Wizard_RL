"""Save games to JSON files and turn them into frames for the replay viewer."""

import json
from pathlib import Path

from .engine import Card, Color, Phase, Round, trick_winner

LETTERS = "RYGBV"  # same order as Color


def card_code(card):
    return f"{LETTERS[card.color]}{card.value}"


def parse_card(text):
    return Card(Color(LETTERS.index(text[0])), int(text[1:]))


def encode_action(action):
    kind, *rest = action
    if kind == "play":
        return [kind, card_code(rest[0])]
    if rest:
        return [kind, LETTERS[rest[0]], *rest[1:]]
    return [kind]


def decode_action(data):
    kind, *rest = data
    if kind == "play":
        return (kind, parse_card(rest[0]))
    if rest:
        return (kind, Color(LETTERS.index(rest[0])), *rest[1:])
    return (kind,)


def game_to_dict(game, names=None):
    if game.log is None:
        raise ValueError("this game was not recorded: create it with record=True")
    names = list(names or (f"Player {i + 1}" for i in range(game.players)))
    if len(names) != game.players:
        raise ValueError("need one name per player")
    return {
        "format": "wizard-extreme-1",
        "players": names,
        "house_rule": game.house_rule,
        "use_magician": game.use_magician,
        "forbid_exact_total": game.round.forbid_exact_total,
        "finished": game.over,
        "totals": list(game.totals),
        "rounds": [{
            "dealer": r["dealer"],
            "hands": [[card_code(c) for c in h] for h in r["hands"]],
            "moves": [[p, *encode_action(a)] for p, a in r["moves"]],
        } for r in game.log],
    }


def save_game(game, path, names=None):
    """Save a finished or unfinished game."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(game_to_dict(game, names)), encoding="utf-8")
    return path


def load_game(path):
    record = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(record, dict) or record.get("format") != "wizard-extreme-1":
        raise ValueError(f"{path} is not a saved Wizard Extreme game")
    return record


def _words(action, names):
    kind, *rest = action
    if kind == "play":
        return f"{rest[0].color.name.lower()} {rest[0].value}"
    if kind == "return":
        return f"return {rest[0].name.lower()}"
    return {"return_white": "return white", "take_black": "take a black seal"}[kind]


def _snapshot(r, predicted):
    tricks = [0] * r.n
    for _, winner in r.history:
        tricks[winner] += 1
    return {
        "hands": [[card_code(c) for c in h] for h in r.hands],
        "seals": [list(s) for s in r.seals],
        "white": list(r.white),
        "black": list(r.black),
        "middle": [*r.middle, r.middle_white, r.middle_black],
        "magician": r.magician,
        "tricks": tricks,
        "predicted": list(predicted),
        "trick": [],
        "winner": None,
    }


def _settlement(before, after, winner):
    """What happened to the winner's seals, read from the two positions."""
    if winner == after["magician"]:
        return "has the Black Magician, so no seal changes hands"
    for color in Color:
        if after["seals"][winner][color] < before["seals"][winner][color]:
            return f"returns a {color.name.lower()} seal"
    if after["white"][winner] < before["white"][winner]:
        return "returns a white seal"
    if after["black"][winner] > before["black"][winner]:
        return "takes a black seal"
    return "should take a black seal, but none are left"


def build_frames(record):
    """Replay a record through the engine, one frame per step.

    Raises ValueError if the record breaks the rules or its totals are wrong.
    """
    names = record["players"]
    totals = [0] * len(names)
    frames = []
    for number, data in enumerate(record["rounds"], 1):
        r = Round([[parse_card(c) for c in h] for h in data["hands"]], data["dealer"],
                  use_magician=record.get("use_magician", True),
                  forbid_exact_total=record.get("forbid_exact_total", False))
        if r.n != len(names):
            raise ValueError(f"round {number}: wrong number of hands")
        predicted = [None] * r.n
        taken = []

        def add(kind, player, text, state, others=(), other_cards=()):
            frames.append({**state, "round": number, "dealer": r.dealer, "kind": kind,
                           "player": player, "text": text, "others": list(others), "other_cards": list(other_cards),
                           "totals": list(totals), "scores": None})

        add("deal", None, f"{names[r.dealer]} deals. {names[r.current]} predicts first.",
            _snapshot(r, predicted))
        for step, (p, *encoded) in enumerate(data["moves"], 1):
            action = decode_action(encoded)
            options = r.legal_actions()
            if p != r.current or action not in options:
                raise ValueError(f"round {number}, move {step}: {names[p]} "
                                 f"cannot do {encoded}")
            kind = action[0]
            before = _snapshot(r, predicted)
            trick, finished = list(r.trick), len(r.history)
            r.apply(action)
            others = [_words(a, names) for a in options if a != action] \
                if r.predicted == r.n and kind not in ("done", "magician") else []
            if kind in ("take", "steal"):
                word = action[1].name.lower()
                taken.append(word if kind == "take" else
                             f"{word} (from {names[action[2]]}, who gets a white seal)")
            elif kind == "magician":
                add("predict", p, f"{names[p]} takes the Black Magician.",
                    _snapshot(r, predicted))
            elif kind == "done":
                count = len(taken)
                predicted[p] = count
                text = f"{names[p]} predicts {count} trick{'' if count == 1 else 's'}"
                text += f": {', '.join(taken)}." if taken else "."
                if r.forbid_exact_total and r.predicted == r.n:
                    banned = r.hand_size - sum(x or 0 for x in predicted[:p] + predicted[p + 1:])
                    if banned >= 0:
                        text += f" ({banned} was not allowed.)"
                taken = []
                add("predict", p, text, _snapshot(r, predicted))
            elif kind == "play":
                trick.append((p, action[1]))
                full = len(trick) == r.n
                shown = {"trick": [[q, card_code(c)] for q, c in trick],
                         "winner": trick_winner(trick) if full else None}
                verb = "leads" if len(trick) == 1 else "plays"
                hands = [[card_code(c) for c in h] for h in r.hands]
                add("play", p, f"{names[p]} {verb} {_words(action, names)}.",
                    {**before, **shown, "hands": hands},
                    other_cards=[card_code(a[1]) for a in options if a != action])
                if len(r.history) > finished:
                    after = _snapshot(r, predicted)
                    w = shown["winner"]
                    add("settle", w, f"{names[w]} wins the trick and "
                        f"{_settlement(before, after, w)}.", {**after, **shown})
            else:
                after = _snapshot(r, predicted)
                add("settle", p, f"{names[p]} wins the trick and chooses: "
                    f"{_settlement(before, after, p)}.",
                    {**after, "trick": [[q, card_code(c)] for q, c in trick],
                     "winner": p}, others)
        if taken:
            add("predict", r.current, f"{names[r.current]} has taken: "
                f"{', '.join(taken)} (still predicting).", _snapshot(r, predicted))
        if r.phase is Phase.OVER:
            scores = r.scores()
            totals = [t + s for t, s in zip(totals, scores)]
            add("score", None, f"End of round {number}.", _snapshot(r, predicted))
            frames[-1]["scores"] = scores
    if totals != record["totals"]:
        raise ValueError(f"saved totals {record['totals']} do not match {totals}")
    if record["finished"]:
        best = [n for n, t in zip(names, totals) if t == min(totals)]
        verb = "wins" if len(best) == 1 else "share the win"
        frames[-1]["text"] += f" {' and '.join(best)} {verb} the game!"
    return frames
