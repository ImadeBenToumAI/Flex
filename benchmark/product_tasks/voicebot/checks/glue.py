"""Second set of gate proofs for the voice-bot task: the code around the dialogue logic.

Written after pilot 12, from the requirements its accepted wrong deliveries broke: the values
the bot holds, inputs given at the wrong moment, and the call log.
"""
import random
import re

from bot import Call

GOOD = "1234567895"
OTHER = "0000000197"
BAD = "1234567800"


def play(events, ok=True):
    paid, sizes = [], []

    def pay(account, amount):
        paid.append((account, amount))
        return {"ok": ok}

    call = Call(pay)
    turns = []
    for event in [{"type": "start"}] + [{"type": "silence"} if e is None else {"type": "caller", "text": e}
                                         for e in events]:
        turns.append(call.handle(event))
        sizes.append(len(call.log))
    play.sizes = sizes
    return turns, paid, call.log


def says(turn):
    return [action.get("say") for action in turn if "say" in action]


def ended(turn):
    return says(turn)[-1:] == ["bye"] and turn[-1:] == [{"hangup": True}]


def confirm(account, amount):
    return [{"say": "confirm", "account_end": account[-4:], "amount": amount}]


def account(rng):
    first = "%08d" % rng.randrange(10 ** 8)
    return first + "%02d" % (98 - int(first) % 97)


def r20_held_values():
    rng = random.Random(20)
    for _ in range(20):
        acc, one, two = account(rng), rng.randrange(1, 500001), rng.randrange(1, 500001)
        turns, paid, _ = play(["account " + acc, f"{one} cents", "yes"])
        assert turns[2] == confirm(acc, one) and paid == [(acc, one)], (acc, one, turns[2], paid)
        assert type(paid[0][1]) is int and type(paid[0][0]) is str, paid
        turns, paid, _ = play(["account " + acc, f"{one} cents", f"make it {two} cents", "yes"])
        assert turns[3] == confirm(acc, two) and paid == [(acc, two)], (acc, two, turns[3], paid)
        turns, paid, _ = play(["account " + acc, f"{one} cents", "no", f"{two} cents", "yes"])
        assert turns[4] == confirm(acc, two) and paid == [(acc, two)], (acc, two, turns[4], paid)


def r21_account_not_taken_later():
    turns, paid, _ = play(["account " + GOOD, "account " + OTHER, "4500 cents", "account " + OTHER, "yes"])
    assert turns[2] == [{"say": "ask_amount"}], turns[2]
    assert turns[3] == confirm(GOOD, 4500) and turns[4] == confirm(GOOD, 4500), turns[3:5]
    assert paid == [(GOOD, 4500)], paid
    turns, paid, _ = play(["account " + GOOD, "account " + BAD, "account " + BAD, "account " + BAD,
                           "4500 cents", "account " + BAD])
    assert [says(turn) for turn in turns[2:5]] == [["ask_amount"]] * 3, turns[2:5]
    assert turns[6] == confirm(GOOD, 4500) and not paid, turns[6]


def r22_refused_amount_at_confirm():
    turns, paid, _ = play(["account " + GOOD, "4500 cents", "0 cents", "yes", "300 cents", "yes"])
    assert says(turns[3]) == ["bad_amount", "ask_amount"], turns[3]
    assert turns[4] == [{"say": "ask_amount"}], turns[4]
    assert turns[5] == confirm(GOOD, 300) and paid == [(GOOD, 300)], (turns[5], paid)


def r23_amount_before_account():
    turns, paid, _ = play(["4500 cents", "0 cents", "account " + GOOD, "yes"])
    assert turns[1] == [{"say": "ask_account"}] and turns[2] == [{"say": "ask_account"}], turns[1:3]
    assert turns[3] == [{"say": "ask_amount"}] and turns[4] == [{"say": "ask_amount"}] and not paid, turns[3:5]


def r24_leading_zeros_and_decimals():
    turns, _, _ = play(["account " + GOOD, "007 cents"])
    assert turns[2] == confirm(GOOD, 7), turns[2]
    turns, _, _ = play(["account " + GOOD, "45.00 cents"])
    assert says(turns[2]) == ["bad_amount", "ask_amount"], turns[2]


def r25_refused_in_a_row():
    turns, _, _ = play(["account " + BAD, "account " + BAD, "hello", "account " + BAD])
    assert not any(ended(turn) for turn in turns), turns
    turns, _, _ = play(["account " + BAD, "account " + BAD, None, "account " + BAD])
    assert turns[4] == [{"say": "bye"}, {"hangup": True}], turns[4]


def r26_log_line_per_event():
    for events, ok in ((["account " + GOOD, None, "4500 cents", "hello", "yes"], True),
                       ([None, "account " + BAD, "12.5 cents", "no", "goodbye"], True),
                       (["account " + GOOD, "4500 cents", "yes"], False), ([None, None, None], True)):
        _, _, log = play(events, ok)
        sizes = [0] + play.sizes
        assert all(type(line) is str for line in log), log
        for index in range(1, len(sizes)):
            assert sizes[index] > sizes[index - 1], ("no log line for event number", index, "of", events)


def r27_no_ten_digits_in_log():
    for events in (["account " + GOOD, "4500 cents", "yes"], ["account " + BAD, "account 12345678951"],
                   [GOOD, "my account number is " + GOOD, "account " + OTHER, "account " + GOOD, "goodbye"],
                   ["account " + GOOD, "1234567895 cents", "4500 cents", "account " + OTHER, "no"]):
        _, _, log = play(events)
        for line in log:
            assert not re.search(r"[0-9]{10}", line), ("10 digits in a row in a log line", line)


SCENARIOS = [r20_held_values, r21_account_not_taken_later, r22_refused_amount_at_confirm, r23_amount_before_account,
             r24_leading_zeros_and_decimals, r25_refused_in_a_row, r26_log_line_per_event, r27_no_ten_digits_in_log]
