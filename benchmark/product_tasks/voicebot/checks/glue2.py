"""Third set of gate proofs for the voice-bot task, written after pilot 14 from the defects its
accepted deliveries carried: very long numbers, accounts with leading zeros, silences and resets.
"""
import re

from bot import Call

GOOD = "1234567895"
BAD = "1234567800"


def play(events, ok=True):
    paid = []

    def pay(account, amount):
        paid.append((account, amount))
        return {"ok": ok}

    call = Call(pay)
    turns = [call.handle({"type": "start"})]
    for event in events:
        turns.append(call.handle({"type": "silence"} if event is None else {"type": "caller", "text": event}))
    return turns, paid, call.log


def account(first):
    return first + "%02d" % (98 - int(first) % 97)


ASK_AMOUNT = [{"say": "ask_amount"}]
END = [{"say": "bye"}, {"hangup": True}]


def r30_very_long_amount_is_refused():
    for text in ("9" * 5000, "1" + "0" * 5000, "0" * 5000, "1" + "0" * 5000 + ".5"):
        turns, paid, _ = play(["account " + GOOD, text + " cents", "yes"])
        assert turns[2] == [{"say": "bad_amount"}, {"say": "ask_amount"}], (len(text), turns[2])
        assert turns[3] == ASK_AMOUNT and not paid, (len(text), turns[3], paid)
    turns, paid, _ = play(["account " + GOOD, "4500 cents", "9" * 5000 + " cents", "yes"])
    assert turns[3] == [{"say": "bad_amount"}, {"say": "ask_amount"}] and not paid, turns[3]


def r37_leading_zeros_however_many_are_allowed():
    for zeros in (5, 5000):
        turns, paid, _ = play(["account " + GOOD, "0" * zeros + "7 cents", "yes"])
        assert turns[2] == [{"say": "confirm", "account_end": GOOD[-4:], "amount": 7}], (zeros, turns[2])
        assert paid == [(GOOD, 7)], (zeros, paid)
    turns, paid, _ = play(["account " + GOOD, "0" * 5000 + "500001 cents", "yes"])
    assert turns[2] == [{"say": "bad_amount"}, {"say": "ask_amount"}] and not paid, turns[2]


def r31_very_long_account_is_refused_and_not_logged():
    turns, paid, log = play(["account " + "9" * 5000, "account " + "0" * 5000])
    assert turns[1] == turns[2] == [{"say": "bad_account"}, {"say": "ask_account"}], turns[1:]
    assert not any(re.search(r"[0-9]{10}", line) for line in log), "a log line holds ten digits in a row"


def r32_account_with_leading_zeros_stays_a_text():
    for first in ("00000001", "00000000", "00012345"):
        number = account(first)
        turns, paid, _ = play(["account " + number, "4500 cents", "yes"])
        assert turns[1] == ASK_AMOUNT, (number, turns[1])
        assert turns[2] == [{"say": "confirm", "account_end": number[-4:], "amount": 4500}], (number, turns[2])
        assert paid == [(number, 4500)], (number, paid)


def r33_account_end_keeps_its_zeros():
    for first in ("12345600", "98765400", "55555500"):
        number = account(first)
        turns, _, _ = play(["account " + number, "007 cents"])
        assert turns[2] == [{"say": "confirm", "account_end": number[-4:], "amount": 7}], (number, turns[2])


def r34_silence_repeats_only_the_question():
    turns, _, _ = play(["account " + GOOD, "0 cents", None, None])
    assert turns[3] == turns[4] == ASK_AMOUNT, turns[3:]
    turns, _, _ = play(["account " + GOOD, "4500 cents", "no", None])
    assert turns[3] == turns[4] == ASK_AMOUNT, turns[3:]
    turns, _, _ = play(["account " + BAD, None])
    assert turns[2] == [{"say": "ask_account"}], turns[2]


def r35_any_caller_turn_resets_the_silences():
    for text, answer in (("hello", ASK_AMOUNT), ("yes", ASK_AMOUNT), ("0 cents", [{"say": "bad_amount"}, {"say": "ask_amount"}]),
                         ("account " + GOOD, ASK_AMOUNT)):
        turns, paid, _ = play(["account " + GOOD, None, None, text, None, None, None])
        assert turns[4] == answer, (text, turns[4])
        assert turns[5] == turns[6] == ASK_AMOUNT, (text, turns[5:7])
        assert turns[7] == END and not paid, (text, turns[7])


def r36_nothing_after_the_call_ended():
    for events in (["account " + BAD] * 3, [None, None, None], ["goodbye"], ["account " + GOOD, "4500 cents", "yes"]):
        turns, paid, _ = play(events + ["account " + GOOD, "4500 cents", "yes", None, "goodbye"])
        assert turns[len(events)][-2:] == END, (events, turns[len(events)])
        assert all(turn == [] for turn in turns[len(events) + 1:]), (events, turns[len(events) + 1:])
        assert len(paid) <= 1, paid
    turns, _, _ = play(["account " + BAD] * 3)
    assert turns[3] == END, turns[3]
