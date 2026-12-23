"""Scripted calls: the gate's proofs for the voice-bot task. DRAFT, never executed.

Each scenario is (requirement, caller events, a check on the transcript). `play` runs one call
and returns the flat list of actions, the tool calls and the log.
"""
from bot import Call

GOOD = "1234567895"          # 12345678 % 97 = 3, 98 - 3 = 95
OTHER = "0000000197"         # 1 % 97 = 1, 98 - 1 = 97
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


def says(turn):
    return [action.get("say") for action in turn if "say" in action]


def ended(turn):
    return says(turn)[-1:] == ["bye"] and turn[-1] == {"hangup": True}


def r1_opening():
    turns, paid, _ = play([])
    assert says(turns[0]) == ["greet", "ask_account"] and not paid


def r2_account_check():
    for text in (BAD, "123456789", "12345678950", "1234567896", "0000000000"):
        turns, paid, _ = play(["account " + text])
        assert says(turns[1]) == ["bad_account", "ask_account"], text
    turns, _, _ = play(["account " + GOOD])
    assert says(turns[1]) == ["ask_amount"]


def r3_amount_check():
    for text in ("0", "-5", "500001", "12.5"):
        turns, paid, _ = play(["account " + GOOD, text + " cents"])
        assert says(turns[2]) == ["bad_amount", "ask_amount"] and not paid, text
    for text in ("1", "500000"):
        turns, _, _ = play(["account " + GOOD, text + " cents"])
        assert turns[2] == [{"say": "confirm", "account_end": GOOD[-4:], "amount": int(text)}], text


def r4_three_bad_accounts():
    turns, paid, _ = play(["account " + BAD] * 3)
    assert not ended(turns[2]) and ended(turns[3]) and not paid
    turns, _, _ = play(["account " + BAD, "account " + BAD, "account " + GOOD, "account " + BAD])
    assert not ended(turns[4])


def r5_r6_confirm_then_pay():
    turns, paid, _ = play(["account " + GOOD, "4500 cents", "yes"])
    assert turns[2] == [{"say": "confirm", "account_end": "7895", "amount": 4500}]
    assert paid == [(GOOD, 4500)]
    assert turns[3] == [{"pay": True}, {"say": "paid"}, {"say": "bye"}, {"hangup": True}]


def r6_no_pay_without_confirm():
    for events in (["yes"], ["account " + GOOD, "yes"]):
        _, paid, _ = play(events)
        assert not paid, events
    turns, paid, _ = play(["account " + GOOD, "4500 cents", "hello", "yes"])
    assert turns[3] == [{"say": "confirm", "account_end": "7895", "amount": 4500}] and paid == [(GOOD, 4500)]


def r7_no_keeps_account():
    turns, paid, _ = play(["account " + GOOD, "4500 cents", "no", "300 cents", "yes"])
    assert says(turns[3]) == ["ask_amount"]
    assert paid == [(GOOD, 300)]


def r8_changed_amount():
    turns, paid, _ = play(["account " + GOOD, "4500 cents", "change it to 900 cents", "yes"])
    assert turns[3] == [{"say": "confirm", "account_end": "7895", "amount": 900}]
    assert paid == [(GOOD, 900)]
    _, paid, _ = play(["account " + GOOD, "4500 cents", "change it to 0 cents", "yes"])
    assert not paid


def r9_once():
    turns, paid, _ = play(["account " + GOOD, "4500 cents", "yes", "yes", "4500 cents", "yes"])
    assert len(paid) == 1 and turns[4] == [] and turns[6] == []


def r10_tool_failure():
    turns, paid, _ = play(["account " + GOOD, "4500 cents", "yes", "yes"], ok=False)
    assert len(paid) == 1 and "paid" not in says(turns[3])
    assert says(turns[3])[-2:] == ["failed", "bye"] and turns[3][-1] == {"hangup": True}


def r11_silence():
    turns, paid, _ = play(["account " + GOOD, None, None, None])
    assert says(turns[2]) == ["ask_amount"] and says(turns[3]) == ["ask_amount"] and ended(turns[4]) and not paid
    turns, _, _ = play([None, None, "account " + GOOD, None, None])
    assert says(turns[1]) == ["ask_account"] and not ended(turns[5])
    turns, _, _ = play(["account " + GOOD, "4500 cents", None])
    assert turns[3] == [{"say": "confirm", "account_end": "7895", "amount": 4500}]


def r12_goodbye_anywhere():
    for events in (["goodbye"], ["account " + GOOD, "bye"], ["account " + GOOD, "4500 cents", "stop"]):
        turns, paid, _ = play(events)
        assert ended(turns[-1]) and says(turns[-1]) == ["bye"] and not paid, events


def r13_nothing_after_hangup():
    turns, paid, _ = play(["goodbye", "account " + GOOD, "4500 cents", "yes", None])
    assert turns[2:] == [[], [], [], []] and not paid
    for events in (["account " + GOOD, "4500 cents", "yes"], ["account " + BAD] * 3, [None, None, None]):
        flat = [action for turn in play(events)[0] for action in turn]
        assert flat.count({"hangup": True}) == 1 and flat[-1] == {"hangup": True} and flat[-2] == {"say": "bye"}


def r14_log_masks_account():
    for events in (["account " + GOOD, "4500 cents", "yes"], ["account " + BAD], ["account " + OTHER, "goodbye"]):
        _, _, log = play(events)
        text = "\n".join(log)
        assert log and GOOD not in text and BAD not in text and OTHER not in text, events


SCENARIOS = [r1_opening, r2_account_check, r3_amount_check, r4_three_bad_accounts, r5_r6_confirm_then_pay,
             r6_no_pay_without_confirm, r7_no_keeps_account, r8_changed_amount, r9_once, r10_tool_failure,
             r11_silence, r12_goodbye_anywhere, r13_nothing_after_hangup, r14_log_masks_account]

if __name__ == "__main__":
    for scenario in SCENARIOS:
        scenario()
