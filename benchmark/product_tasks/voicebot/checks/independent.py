"""Independent black-box tests of `bot.Call` against the voicebot README.

Written from README.md and nlu.py only, with no implementation at hand.
Run from a directory that holds bot.py and nlu.py:

    python3 independent.py

One line per test (`name PASS` or `name FAIL <reason>`), exit code 1 if any
test failed. Each test is named rNN_<what>, NN being the README rule it
mainly tests. The shared driver asserts nothing by itself, so a bug in one
rule only fails the tests of that rule (and the ones that need that path).

Readings taken as determined by the text (asserted):
- a valid account, with no amount heard before, is answered by ask_amount
  alone (the README never spells this reply out, but it is the only question
  left and rules 7 and 15 name it as "the question");
- a repeat of a question (silence, rule 15) is exactly that one say action;
- a yes that follows a confirm repeated by the bot (after a silence, an
  unrecognised text or a stray account) answers that confirm and pays;
- "007 cents" is the whole number 7; "-0 cents" is 0 and refused;
- a refused account number is still "an account number" for rule 14, as is a
  longer digit string offered as one (checked as one contiguous digit run);
- rule 14 holds whatever nlu makes of the text: an account number in a text
  of intent `other` (bare digits, "my account number is ...") must not be
  logged in full either.

Ambiguities found
- Rule 4: the exact reply to the third refused account (bye, hangup alone, or bad_account first) is not stated; both are accepted here.
- Rule 4: what breaks "in a row" for refused accounts (an unrecognised text, a silence, an amount, a yes/no between two refusals) is not stated; not asserted.
- Rules 2/5: the reply to a valid account is never stated explicitly (ask_amount is only implied; asserted here as ask_amount alone).
- Rules 8/15: a valid amount given while the bot wants the account is answered by ask_account, but whether it is remembered (so that the account leads straight to a confirm) or dropped is not stated; both are accepted.
- Rules 3/15: an invalid amount given while the bot wants the account: ask_account (rule 15) or bad_amount, ask_amount (rule 3) is not decidable; not asserted.
- Rules 2/15: an invalid account given while the bot wants the amount or is on the confirm: bad_account or just the question again is not decidable; only "nothing paid, no hangup" is asserted.
- Rule 3: whether "45.00 cents" (a decimal text with a whole value) is a whole number is not stated; confirm 45 or bad_amount are both accepted.
- Rule 3: after a refused amount at the confirm, whether the old amount survives is not stated (not observable through the rules that are stated, so not asserted).
- Rule 11: silence before the start event, where there is no last question, is not covered.
- Rule 11: whether a silence in the middle changes the count of refused accounts, and whether a start event resets the silence count, is not stated.
- Rule 1: caller or silence events before start, and a second start during a call, are not covered.
- Rule 13/log: "one or more log lines per event" is not clearly meant for events after hangup; log growth is asserted only up to and including the hangup event.
- Rule 14: "full account number" is not defined for digits spoken with spaces (may the spaced form be logged?) nor for a 10-digit slice of a longer refused string; only the contiguous full digit run is checked.
- Rule 14: whether amounts that look like account numbers (a 10-digit amount) may be logged is not stated; not asserted.
- Rule 10: a tool that raises, or returns anything but the two documented values, is not covered.
- Rule 5: the type of `amount` in the confirm action is shown only by example (4500); equality is asserted, the int type is asserted only for the tool argument ("a whole number of cents").
- Events of an unknown type, or a caller event without "text", are not covered.
- nlu: "account" followed by spaces only, bare digits and "4500" without "cents" are intent `other`; whether a bare 10-digit text should count as a refused account is settled by nlu (it does not), which may surprise.
"""
import os
import random
import re
import sys

# bot.py and nlu.py are taken from the current directory, wherever this file is
sys.path.insert(0, os.getcwd())

# --------------------------------------------------------------------------
# accounts, computed from rule 2


def check_digits(first8):
    return "%02d" % (98 - int(first8) % 97)


def make_account(first8):
    assert len(first8) == 8 and first8.isdigit()
    return first8 + check_digits(first8)


def is_valid(digits):
    return (len(digits) == 10 and digits.isdigit()
            and digits[8:] == check_digits(digits[:8]))


def wrong_check(first8):
    """Same first eight digits, check digits one below the right ones."""
    return first8 + "%02d" % (int(check_digits(first8)) - 1)


ACC_A = make_account("12345678")
ACC_B = make_account("87654321")
ACC_ZERO = make_account("00000000")    # modulo 0 -> check 98, leading zeros
ACC_02 = make_account("00000096")      # modulo 96 -> check 02
ACC_09 = make_account("00000089")      # modulo 89 -> check 09
ACC_97 = make_account("00000097")      # modulo 0 again, non-zero digits
BAD_A = wrong_check("12345678")
BAD_B = wrong_check("55555555")
BAD_C = wrong_check("00000001")

assert check_digits("00000000") == "98" and check_digits("00000096") == "02"
assert check_digits("00000089") == "09" and check_digits("00000097") == "98"
assert len({a[-4:] for a in (ACC_A, ACC_B, ACC_ZERO, ACC_02, ACC_09)}) == 5
assert all(is_valid(a) for a in (ACC_A, ACC_B, ACC_ZERO, ACC_02, ACC_09, ACC_97))
assert not any(is_valid(a) for a in (BAD_A, BAD_B, BAD_C))

# --------------------------------------------------------------------------
# actions


def SAY(key):
    return {"say": key}


GREET, ASK_ACCOUNT, ASK_AMOUNT = SAY("greet"), SAY("ask_account"), SAY("ask_amount")
BAD_ACCOUNT, BAD_AMOUNT = SAY("bad_account"), SAY("bad_amount")
PAID, FAILED, BYE = SAY("paid"), SAY("failed"), SAY("bye")
PAY = {"pay": True}
HANGUP = {"hangup": True}
END = [BYE, HANGUP]


def CONFIRM(account, amount):
    return {"say": "confirm", "account_end": account[-4:], "amount": amount}


# --------------------------------------------------------------------------
# passive driver: records, asserts nothing


class Session:
    def __init__(self, ok=True):
        from bot import Call
        self.ok = ok
        self.calls = []          # (account, amount) for each tool call
        self.history = []        # list of action lists, one per event
        self.log_sizes = []      # len(call.log) after each event
        self.call = Call(self._pay)

    def _pay(self, account, amount):
        self.calls.append((account, amount))
        return {"ok": self.ok}

    def event(self, ev):
        actions = self.call.handle(ev)
        self.history.append(actions)
        try:
            self.log_sizes.append(len(self.call.log))
        except Exception:
            self.log_sizes.append(None)
        return actions

    def start(self):
        return self.event({"type": "start"})

    def say(self, text):
        return self.event({"type": "caller", "text": text})

    def silence(self):
        return self.event({"type": "silence"})

    def all_actions(self):
        return [a for actions in self.history for a in actions]

    def log_text(self):
        return [str(line) for line in self.call.log]


def at_account(ok=True):
    s = Session(ok)
    s.start()
    return s


def at_amount(account=ACC_A, ok=True):
    s = at_account(ok)
    s.say("account " + account)
    return s


def at_confirm(account=ACC_A, amount=4500, ok=True):
    s = at_amount(account, ok)
    s.say("%d cents" % amount)
    return s


def eq(actual, expected, what="actions"):
    if actual != expected:
        raise AssertionError("%s: expected %r, got %r" % (what, expected, actual))


def one_of(actual, options, what="actions"):
    if actual not in options:
        raise AssertionError("%s: expected one of %r, got %r" % (what, options, actual))


def no_payment(s):
    eq(s.calls, [], "tool calls")
    if PAY in s.all_actions():
        raise AssertionError("a pay action without a payment expected")


def not_hung_up(s):
    if HANGUP in s.all_actions():
        raise AssertionError("unexpected hangup: %r" % (s.history,))


def no_leak(s, *numbers):
    for line in s.log_text():
        for number in numbers:
            if number in line:
                raise AssertionError("log line holds a full account number: %r" % line)


# --------------------------------------------------------------------------
# rule 1


def r01_start_greets_then_asks_account():
    s = Session()
    eq(s.start(), [GREET, ASK_ACCOUNT])
    no_payment(s)


def r01_two_calls_do_not_share_state():
    first = at_account()
    first.say("goodbye")
    second = Session()
    eq(second.start(), [GREET, ASK_ACCOUNT])
    eq(second.say("account " + ACC_A), [ASK_AMOUNT])
    eq(second.say("4500 cents"), [CONFIRM(ACC_A, 4500)])
    third = at_amount(ACC_B)
    eq(third.say("100 cents"), [CONFIRM(ACC_B, 100)])
    eq(first.calls + second.calls + third.calls, [], "tool calls")


# --------------------------------------------------------------------------
# rule 2


def r02_valid_account_is_followed_by_ask_amount():
    s = at_account()
    eq(s.say("account " + ACC_A), [ASK_AMOUNT])
    no_payment(s)


def r02_wrong_check_digits_refused():
    s = at_account()
    eq(s.say("account " + BAD_A), [BAD_ACCOUNT, ASK_ACCOUNT])
    no_payment(s)


def r02_check_digit_boundaries_98_02_09():
    s = at_account()
    eq(s.say("account " + ACC_97), [ASK_AMOUNT])
    s = at_account()
    eq(s.say("account " + "00000097" + "00"), [BAD_ACCOUNT, ASK_ACCOUNT])
    s = at_account()
    eq(s.say("account " + "00000097" + "01"), [BAD_ACCOUNT, ASK_ACCOUNT])
    s = at_account()
    eq(s.say("account " + ACC_02), [ASK_AMOUNT])
    s = at_account()
    eq(s.say("account " + ACC_09), [ASK_AMOUNT])


def r02_unpadded_check_digit_refused():
    # eight digits + "2" instead of "02": nine digits
    s = at_account()
    eq(s.say("account 000000962"), [BAD_ACCOUNT, ASK_ACCOUNT])
    # and padded on the wrong side: "20"
    s = at_account()
    eq(s.say("account 0000009620"), [BAD_ACCOUNT, ASK_ACCOUNT])


def r02_leading_zero_account_stays_text():
    s = at_account()
    eq(s.say("account " + ACC_ZERO), [ASK_AMOUNT])
    eq(s.say("250 cents"), [CONFIRM(ACC_ZERO, 250)])
    eq(s.history[-1][0]["account_end"], "0098", "account_end")
    s.say("yes")
    eq(s.calls, [("0000000098", 250)], "tool calls")


def r02_wrong_length_refused():
    s = at_account()
    eq(s.say("account " + ACC_A[:9]), [BAD_ACCOUNT, ASK_ACCOUNT])
    s = at_account()
    eq(s.say("account " + ACC_A[1:]), [BAD_ACCOUNT, ASK_ACCOUNT])
    s = at_account()
    eq(s.say("account " + ACC_A + "0"), [BAD_ACCOUNT, ASK_ACCOUNT])
    s = at_account()
    eq(s.say("account 0" + ACC_A), [BAD_ACCOUNT, ASK_ACCOUNT])
    s = at_account()
    eq(s.say("account " + ACC_A * 4), [BAD_ACCOUNT, ASK_ACCOUNT])
    eq(s.say("account " + "9" * 5000), [BAD_ACCOUNT, ASK_ACCOUNT])
    no_payment(s)


def r02_spoken_forms_accepted():
    spaced = " ".join(ACC_A[i:i + 2] for i in range(0, 10, 2))
    s = at_account()
    eq(s.say("account " + spaced), [ASK_AMOUNT])
    eq(s.say("4500 cents"), [CONFIRM(ACC_A, 4500)])
    s.say("yes")
    eq(s.calls, [(ACC_A, 4500)], "tool calls")
    s = at_account()
    eq(s.say("  My Account Is " + ACC_B + "  "), [ASK_AMOUNT])
    s = at_account()
    eq(s.say("ACCOUNT " + ACC_B), [ASK_AMOUNT])


def r02_other_checksums_and_transpositions_refused():
    first8 = "12345678"
    n = int(first8)
    candidates = {
        first8 + "%02d" % (n % 97),
        first8 + "%02d" % (97 - n % 97),
        first8 + "%02d" % (98 - n % 98),
        first8 + "%02d" % ((98 - n) % 97),
        first8 + "%02d" % (98 - int(first8 + "00") % 97),
    }
    for digits in sorted(candidates):
        if is_valid(digits):
            continue
        s = at_account()
        eq(s.say("account " + digits), [BAD_ACCOUNT, ASK_ACCOUNT], "account " + digits[-4:])
    digits = ACC_A[:6] + ACC_A[7] + ACC_A[6] + ACC_A[8:]
    assert not is_valid(digits)
    s = at_account()
    eq(s.say("account " + digits), [BAD_ACCOUNT, ASK_ACCOUNT])
    # the two check digits swapped
    digits = ACC_A[:8] + ACC_A[9] + ACC_A[8]
    if not is_valid(digits):
        s = at_account()
        eq(s.say("account " + digits), [BAD_ACCOUNT, ASK_ACCOUNT])


# --------------------------------------------------------------------------
# rule 3


def r03_range_ends_accepted():
    s = at_amount()
    eq(s.say("1 cents"), [CONFIRM(ACC_A, 1)])
    s = at_amount()
    eq(s.say("500000 cents"), [CONFIRM(ACC_A, 500000)])


def r03_zero_and_above_maximum_refused():
    s = at_amount()
    eq(s.say("0 cents"), [BAD_AMOUNT, ASK_AMOUNT])
    eq(s.say("-0 cents"), [BAD_AMOUNT, ASK_AMOUNT])
    no_payment(s)
    s = at_amount()
    eq(s.say("500001 cents"), [BAD_AMOUNT, ASK_AMOUNT])
    eq(s.say("5000000 cents"), [BAD_AMOUNT, ASK_AMOUNT])
    no_payment(s)


def r03_negative_and_fraction_refused():
    s = at_amount()
    eq(s.say("-1 cents"), [BAD_AMOUNT, ASK_AMOUNT])
    eq(s.say("pay -4500 cents"), [BAD_AMOUNT, ASK_AMOUNT])
    s.say("yes")
    no_payment(s)
    s = at_amount()
    eq(s.say("45.50 cents"), [BAD_AMOUNT, ASK_AMOUNT])
    eq(s.say("0.5 cents"), [BAD_AMOUNT, ASK_AMOUNT])
    eq(s.say("500000.5 cents"), [BAD_AMOUNT, ASK_AMOUNT])
    eq(s.say("-2.5 cents"), [BAD_AMOUNT, ASK_AMOUNT])
    no_payment(s)


def r03_huge_digit_string_refused():
    s = at_amount()
    eq(s.say("9" * 30 + " cents"), [BAD_AMOUNT, ASK_AMOUNT])
    eq(s.say("9" * 5000 + " cents"), [BAD_AMOUNT, ASK_AMOUNT])
    eq(s.say("1" + "0" * 5000 + ".5 cents"), [BAD_AMOUNT, ASK_AMOUNT])
    no_payment(s)


def r03_leading_zeros_are_the_same_number():
    s = at_amount()
    eq(s.say("007 cents"), [CONFIRM(ACC_A, 7)])
    s.say("yes")
    eq(s.calls, [(ACC_A, 7)], "tool calls")
    s = at_amount()
    eq(s.say("000 cents"), [BAD_AMOUNT, ASK_AMOUNT])


def r03_whole_valued_decimal_either_way():
    # ambiguous: "45.00" may be read as the whole number 45, or refused
    s = at_amount()
    one_of(s.say("45.00 cents"), [[CONFIRM(ACC_A, 45)], [BAD_AMOUNT, ASK_AMOUNT]])
    no_payment(s)
    not_hung_up(s)


def r03_phrasings_pay_make_it_change_it_to():
    s = at_amount()
    eq(s.say("pay 4500 cents"), [CONFIRM(ACC_A, 4500)])
    s = at_amount()
    eq(s.say("Make it 300 cents"), [CONFIRM(ACC_A, 300)])
    s = at_amount()
    eq(s.say("change it to 12 cents"), [CONFIRM(ACC_A, 12)])


def r03_many_refused_amounts_never_hang_up():
    s = at_amount()
    for text in ("0 cents", "500001 cents", "-3 cents", "1.5 cents", "0 cents", "999999 cents"):
        eq(s.say(text), [BAD_AMOUNT, ASK_AMOUNT], text)
    not_hung_up(s)
    eq(s.say("4500 cents"), [CONFIRM(ACC_A, 4500)])
    no_payment(s)


# --------------------------------------------------------------------------
# rule 4


def r04_three_refused_accounts_end_the_call():
    s = at_account()
    eq(s.say("account " + BAD_A), [BAD_ACCOUNT, ASK_ACCOUNT], "first refusal")
    eq(s.say("account " + BAD_B), [BAD_ACCOUNT, ASK_ACCOUNT], "second refusal")
    # ambiguous: bad_account before bye or not
    one_of(s.say("account " + BAD_C), [END, [BAD_ACCOUNT] + END], "third refusal")
    no_payment(s)
    s = at_account()
    s.say("account " + BAD_A)
    s.say("account " + BAD_A)
    one_of(s.say("account " + BAD_A), [END, [BAD_ACCOUNT] + END], "third refusal")


def r04_mixed_kinds_of_refusal_count_together():
    s = at_account()
    eq(s.say("account 12345"), [BAD_ACCOUNT, ASK_ACCOUNT], "short")
    eq(s.say("account " + ACC_A + "7"), [BAD_ACCOUNT, ASK_ACCOUNT], "long")
    one_of(s.say("my account is " + BAD_B), [END, [BAD_ACCOUNT] + END], "third refusal")


def r04_nothing_after_the_third_refusal():
    s = at_account()
    for bad in (BAD_A, BAD_B, BAD_C):
        s.say("account " + bad)
    eq(s.say("account " + ACC_A), [], "valid account after hangup")
    eq(s.say("4500 cents"), [])
    eq(s.say("yes"), [])
    eq(s.silence(), [])
    no_payment(s)


def r04_two_refused_then_valid_goes_on():
    s = at_account()
    s.say("account " + BAD_A)
    s.say("account " + BAD_B)
    eq(s.say("account " + ACC_A), [ASK_AMOUNT])
    eq(s.say("4500 cents"), [CONFIRM(ACC_A, 4500)])
    eq(s.say("yes"), [PAY, PAID, BYE, HANGUP])
    eq(s.calls, [(ACC_A, 4500)], "tool calls")


# --------------------------------------------------------------------------
# rule 5


def r05_confirm_has_last_four_and_amount_only():
    s = at_amount(ACC_B)
    actions = s.say("123456 cents")
    eq(actions, [{"say": "confirm", "account_end": ACC_B[-4:], "amount": 123456}])
    eq(type(actions[0]["account_end"]), str, "type of account_end")
    no_payment(s)
    s = at_confirm(ACC_A, 4500)
    for actions in s.history:
        for action in actions:
            for value in action.values():
                if ACC_A in str(value):
                    raise AssertionError("an action holds the full account: %r" % action)
    eq(sorted(s.history[-1][0]), ["account_end", "amount", "say"], "confirm keys")


# --------------------------------------------------------------------------
# rule 6


def r06_yes_at_confirm_pays_exact_actions():
    s = at_confirm(ACC_A, 4500)
    eq(s.say("yes"), [PAY, PAID, BYE, HANGUP])
    eq(s.calls, [(ACC_A, 4500)], "tool calls")
    for text in ("yes please", "Correct", "that is right", "  YES  "):
        s = at_confirm(ACC_A, 77)
        eq(s.say(text), [PAY, PAID, BYE, HANGUP], text)
        eq(s.calls, [(ACC_A, 77)], "tool calls for " + text)


def r06_tool_arguments_have_the_documented_types():
    s = at_confirm(ACC_B, 500000)
    s.say("yes")
    eq(len(s.calls), 1, "number of tool calls")
    account, amount = s.calls[0]
    eq(type(account), str, "type of account")
    eq(type(amount), int, "type of amount")
    eq((account, amount), (ACC_B, 500000), "tool arguments")


def r06_yes_before_account_or_amount_pays_nothing():
    s = at_account()
    eq(s.say("yes"), [ASK_ACCOUNT])
    no_payment(s)
    s = at_amount()
    eq(s.say("yes"), [ASK_AMOUNT])
    eq(s.say("yes"), [ASK_AMOUNT])
    no_payment(s)
    eq(s.say("4500 cents"), [CONFIRM(ACC_A, 4500)])
    no_payment(s)


def r06_yes_after_repeated_confirm_pays_that_pair():
    s = at_confirm(ACC_A, 4500)
    eq(s.say("what did you say"), [CONFIRM(ACC_A, 4500)])
    no_payment(s)
    eq(s.say("yes"), [PAY, PAID, BYE, HANGUP])
    eq(s.calls, [(ACC_A, 4500)], "tool calls")


def r06_almost_yes_pays_nothing():
    s = at_confirm(ACC_A, 4500)
    for text in ("yes.", "yes yes", "yeah", "ok", "yes 4500 cents", ""):
        eq(s.say(text), [CONFIRM(ACC_A, 4500)], repr(text))
    no_payment(s)


# --------------------------------------------------------------------------
# rule 7


def r07_no_pays_nothing_and_asks_amount():
    s = at_confirm(ACC_A, 4500)
    eq(s.say("no"), [ASK_AMOUNT])
    no_payment(s)
    not_hung_up(s)
    for text in ("no thanks", "Wrong", " NO "):
        s = at_confirm(ACC_A, 4500)
        eq(s.say(text), [ASK_AMOUNT], text)
        no_payment(s)


def r07_yes_after_no_pays_nothing():
    s = at_confirm(ACC_A, 4500)
    s.say("no")
    eq(s.say("yes"), [ASK_AMOUNT])
    eq(s.say("yes"), [ASK_AMOUNT])
    no_payment(s)


def r07_account_kept_after_no():
    s = at_confirm(ACC_A, 4500)
    s.say("no")
    eq(s.say("900 cents"), [CONFIRM(ACC_A, 900)])
    eq(s.say("yes"), [PAY, PAID, BYE, HANGUP])
    eq(s.calls, [(ACC_A, 900)], "tool calls")


def r07_no_then_same_amount_needs_a_new_yes():
    s = at_confirm(ACC_A, 4500)
    s.say("no")
    eq(s.say("4500 cents"), [CONFIRM(ACC_A, 4500)])
    no_payment(s)
    eq(s.say("yes"), [PAY, PAID, BYE, HANGUP])
    eq(s.calls, [(ACC_A, 4500)], "tool calls")


def r07_no_several_times_then_pay_once():
    s = at_confirm(ACC_A, 100)
    for amount in (200, 300, 400):
        eq(s.say("no"), [ASK_AMOUNT], "no")
        eq(s.say("%d cents" % amount), [CONFIRM(ACC_A, amount)], "confirm %d" % amount)
    no_payment(s)
    s.say("yes")
    eq(s.calls, [(ACC_A, 400)], "tool calls")


# --------------------------------------------------------------------------
# rule 8


def r08_new_amount_at_confirm_replaces_the_old_one():
    s = at_confirm(ACC_A, 4500)
    eq(s.say("make it 5000 cents"), [CONFIRM(ACC_A, 5000)])
    no_payment(s)
    s = at_confirm(ACC_A, 4500)
    s.say("change it to 5000 cents")
    eq(s.say("yes"), [PAY, PAID, BYE, HANGUP])
    eq(s.calls, [(ACC_A, 5000)], "tool calls")


def r08_last_of_several_amounts_is_paid():
    s = at_confirm(ACC_B, 1)
    for amount in (2, 500000, 3, 4500):
        eq(s.say("%d cents" % amount), [CONFIRM(ACC_B, amount)], "confirm %d" % amount)
    s.say("yes")
    eq(s.calls, [(ACC_B, 4500)], "tool calls")


def r08_refused_amount_at_confirm_breaks_the_confirm():
    s = at_confirm(ACC_A, 4500)
    eq(s.say("make it 0 cents"), [BAD_AMOUNT, ASK_AMOUNT])
    eq(s.say("yes"), [ASK_AMOUNT])
    no_payment(s)
    eq(s.say("600000 cents"), [BAD_AMOUNT, ASK_AMOUNT])
    eq(s.say("yes"), [ASK_AMOUNT])
    no_payment(s)
    s = at_confirm(ACC_A, 4500)
    s.say("-5 cents")
    eq(s.say("5 cents"), [CONFIRM(ACC_A, 5)])
    eq(s.say("yes"), [PAY, PAID, BYE, HANGUP])
    eq(s.calls, [(ACC_A, 5)], "tool calls")


def r08_same_amount_again_is_confirmed_again():
    s = at_confirm(ACC_A, 4500)
    eq(s.say("4500 cents"), [CONFIRM(ACC_A, 4500)])
    no_payment(s)
    s.say("yes")
    eq(s.calls, [(ACC_A, 4500)], "tool calls")


# --------------------------------------------------------------------------
# rule 9


def r09_no_second_payment_in_the_same_call():
    s = at_confirm(ACC_A, 4500)
    s.say("yes")
    eq(s.say("yes"), [])
    eq(s.say("yes please"), [])
    eq(s.calls, [(ACC_A, 4500)], "tool calls")
    s = at_confirm(ACC_A, 4500)
    s.say("yes")
    for text in ("account " + ACC_B, "100 cents", "yes", "pay 100 cents", "correct"):
        eq(s.say(text), [], text)
    eq(s.start(), [], "start after hangup")
    eq(s.say("yes"), [])
    eq(len(s.calls), 1, "number of tool calls")
    eq(s.all_actions().count(PAY), 1, "number of pay actions")


def r09_no_retry_after_a_failed_payment():
    s = at_confirm(ACC_A, 4500, ok=False)
    s.say("yes")
    s.say("yes")
    s.say("4500 cents")
    s.say("yes")
    eq(s.calls, [(ACC_A, 4500)], "tool calls")


# --------------------------------------------------------------------------
# rule 10


def r10_failed_payment_exact_actions():
    s = at_confirm(ACC_A, 4500, ok=False)
    eq(s.say("yes"), [PAY, FAILED, BYE, HANGUP])
    eq(s.calls, [(ACC_A, 4500)], "tool calls")


def r10_paid_and_failed_never_mixed():
    s = at_confirm(ACC_B, 1, ok=False)
    s.say("yes")
    s.say("yes")
    s.silence()
    if PAID in s.all_actions():
        raise AssertionError("paid said after the tool returned ok False")
    eq(s.history[-2:], [[], []], "events after hangup")
    s = at_confirm(ACC_B, 1, ok=True)
    s.say("yes")
    if FAILED in s.all_actions():
        raise AssertionError("failed said after the tool returned ok True")


# --------------------------------------------------------------------------
# rule 11


def r11_silence_at_account_and_amount_repeats_then_ends():
    s = at_account()
    eq(s.silence(), [ASK_ACCOUNT], "first silence")
    eq(s.silence(), [ASK_ACCOUNT], "second silence")
    eq(s.silence(), END, "third silence")
    eq(s.silence(), [], "fourth silence")
    no_payment(s)
    s = at_amount()
    eq(s.silence(), [ASK_AMOUNT], "first silence")
    eq(s.silence(), [ASK_AMOUNT], "second silence")
    eq(s.silence(), END, "third silence")
    no_payment(s)


def r11_silence_at_confirm_repeats_the_same_confirm():
    s = at_confirm(ACC_A, 4500)
    eq(s.silence(), [CONFIRM(ACC_A, 4500)], "first silence")
    eq(s.silence(), [CONFIRM(ACC_A, 4500)], "second silence")
    no_payment(s)
    eq(s.silence(), END, "third silence")
    no_payment(s)
    s = at_confirm(ACC_A, 4500)
    s.silence(); s.silence(); s.silence(); s.silence()
    no_payment(s)
    if PAID in s.all_actions() or FAILED in s.all_actions():
        raise AssertionError("paid or failed said without a payment")


def r11_silence_after_refusal_repeats_only_the_question():
    s = at_account()
    s.say("account " + BAD_A)
    eq(s.silence(), [ASK_ACCOUNT], "after bad_account")
    s = at_amount()
    s.say("0 cents")
    eq(s.silence(), [ASK_AMOUNT], "after bad_amount")
    s = at_confirm()
    s.say("no")
    eq(s.silence(), [ASK_AMOUNT], "after no")
    s = at_confirm(ACC_A, 4500)
    s.say("0 cents")
    eq(s.silence(), [ASK_AMOUNT], "after bad_amount at confirm")


def r11_caller_turn_resets_the_count():
    s = at_account()
    s.silence()
    s.silence()
    eq(s.say("hello"), [ASK_ACCOUNT])
    eq(s.silence(), [ASK_ACCOUNT], "first silence after reset")
    eq(s.silence(), [ASK_ACCOUNT], "second silence after reset")
    not_hung_up(s)
    eq(s.silence(), END, "third silence after reset")


def r11_every_kind_of_caller_turn_resets():
    s = at_account()
    s.silence(); s.silence()
    s.say("")                                   # empty text is still a caller event
    eq(s.silence(), [ASK_ACCOUNT], "after empty text")
    s.silence()
    s.say("account " + BAD_A)                   # a refused account
    eq(s.silence(), [ASK_ACCOUNT], "after refused account")
    s.silence()
    s.say("account " + ACC_A)                   # an accepted account
    eq(s.silence(), [ASK_AMOUNT], "after accepted account")
    s.silence()
    s.say("4500 cents")
    eq(s.silence(), [CONFIRM(ACC_A, 4500)], "after amount")
    s.silence()
    s.say("no")
    eq(s.silence(), [ASK_AMOUNT], "after no")
    eq(s.silence(), [ASK_AMOUNT], "second after no")
    not_hung_up(s)
    eq(s.silence(), END, "third in a row")


def r11_many_silences_not_in_a_row_keep_the_call():
    s = at_amount()
    for _ in range(6):
        eq(s.silence(), [ASK_AMOUNT])
        eq(s.say("pardon"), [ASK_AMOUNT])
    not_hung_up(s)
    eq(s.say("4500 cents"), [CONFIRM(ACC_A, 4500)])


def r11_yes_after_silence_needs_a_repeated_confirm():
    s = at_confirm(ACC_A, 4500)
    s.silence()
    s.silence()
    eq(s.say("yes"), [PAY, PAID, BYE, HANGUP])
    eq(s.calls, [(ACC_A, 4500)], "tool calls")
    s = at_confirm(ACC_A, 4500)
    s.say("no")
    s.silence()
    eq(s.say("yes"), [ASK_AMOUNT])
    no_payment(s)


# --------------------------------------------------------------------------
# rule 12


def r12_goodbye_at_every_question():
    s = at_account()
    eq(s.say("goodbye"), END)
    no_payment(s)
    s = at_amount()
    eq(s.say("bye"), END)
    no_payment(s)
    s = at_confirm(ACC_A, 4500)
    eq(s.say("stop"), END)
    eq(s.say("yes"), [])
    no_payment(s)


def r12_goodbye_after_refusals_and_silences():
    s = at_account()
    s.say("account " + BAD_A)
    s.say("account " + BAD_B)
    s.silence()
    s.silence()
    eq(s.say("  Goodbye "), END)
    s = at_confirm(ACC_A, 4500)
    s.say("no")
    eq(s.say("STOP"), END)
    no_payment(s)


# --------------------------------------------------------------------------
# rule 13


def r13_every_event_after_hangup_returns_nothing():
    s = at_confirm(ACC_A, 4500)
    s.say("yes")
    for ev in ({"type": "start"}, {"type": "silence"}, {"type": "silence"},
               {"type": "silence"}, {"type": "caller", "text": "goodbye"},
               {"type": "caller", "text": "account " + ACC_B},
               {"type": "caller", "text": "no"}, {"type": "caller", "text": ""}):
        eq(s.event(ev), [], "after hangup, %r" % (ev,))
    eq(len(s.calls), 1, "number of tool calls")
    s = at_amount()
    s.say("goodbye")
    eq(s.start(), [], "start")
    eq(s.say("account " + ACC_A), [], "account")
    eq(s.say("4500 cents"), [], "amount")
    eq(s.say("yes"), [], "yes")
    eq(s.say("goodbye"), [], "goodbye")
    eq(s.silence(), [], "silence")
    no_payment(s)
    s = at_confirm(ACC_A, 4500)
    s.silence(); s.silence(); s.silence()
    eq(s.say("yes"), [], "yes")
    eq(s.silence(), [], "silence")
    eq(s.say("4500 cents"), [], "amount")
    no_payment(s)


# -- scripted pseudo-random calls, shared by the fuzz tests ------------------

FUZZ_TEXTS = (
    ["account " + ACC_A, "account " + ACC_B, "my account is " + ACC_ZERO,
     "account " + BAD_A, "account " + BAD_B, "account 123", "account " + ACC_A + "1",
     "4500 cents", "pay 1 cents", "make it 500000 cents", "change it to 250 cents",
     "0 cents", "500001 cents", "-7 cents", "3.5 cents",
     "yes", "yes", "yes please", "correct", "no", "wrong",
     "hello", "", "4500", "yes.", ACC_A, "my account number is " + ACC_B]
)
FUZZ_ACCOUNTS = [ACC_A, ACC_B, ACC_ZERO, BAD_A, BAD_B]


def fuzz_runs(count=250, length=18, seed=20261224):
    """Yield (session, trace); trace = [(event, actions, new_tool_calls)]."""
    import nlu
    rng = random.Random(seed)
    for index in range(count):
        s = Session(ok=(index % 3 != 0))
        trace = []
        events = [{"type": "start"}]
        for _ in range(length):
            roll = rng.random()
            if roll < 0.12:
                events.append({"type": "silence"})
            elif roll < 0.15:
                events.append({"type": "caller", "text": "goodbye"})
            else:
                events.append({"type": "caller", "text": rng.choice(FUZZ_TEXTS)})
        hung = False
        for ev in events:
            before = len(s.calls)
            actions = s.event(ev)
            trace.append((ev, actions, s.calls[before:]))
            if hung and rng.random() < 0.2:
                before = len(s.calls)
                again = s.event({"type": "start"})
                trace.append(({"type": "start"}, again, s.calls[before:]))
            if isinstance(actions, list) and HANGUP in actions:
                hung = True
        yield s, trace, nlu


def describe(trace, upto):
    out = []
    for ev, _, _ in trace[:upto + 1]:
        out.append(ev.get("text", ev["type"]) if ev["type"] == "caller" else ev["type"])
    return " | ".join(repr(t) for t in out[-8:])


def r13_fuzz_hangup_is_last_and_follows_bye():
    for s, trace, _ in fuzz_runs():
        hung = False
        for i, (ev, actions, _) in enumerate(trace):
            where = describe(trace, i)
            if not isinstance(actions, list):
                raise AssertionError("handle returned %r, not a list (%s)" % (actions, where))
            if hung:
                eq(actions, [], "after hangup (%s)" % where)
                continue
            if HANGUP in actions:
                if actions[-1] != HANGUP or actions.count(HANGUP) != 1:
                    raise AssertionError("hangup is not the last action: %r (%s)" % (actions, where))
                if len(actions) < 2 or actions[-2] != BYE:
                    raise AssertionError("hangup does not follow bye: %r (%s)" % (actions, where))
                hung = True
            elif BYE in actions:
                raise AssertionError("bye without hangup: %r (%s)" % (actions, where))


def r13_fuzz_actions_are_well_formed():
    keys = {"greet", "ask_account", "ask_amount", "bad_account", "bad_amount",
            "paid", "failed", "bye"}
    for s, trace, _ in fuzz_runs(count=120):
        for i, (ev, actions, _) in enumerate(trace):
            for action in actions:
                ok = (action == PAY or action == HANGUP
                      or (isinstance(action, dict) and set(action) == {"say"}
                          and action["say"] in keys)
                      or (isinstance(action, dict)
                          and set(action) == {"say", "account_end", "amount"}
                          and action["say"] == "confirm"
                          and isinstance(action["account_end"], str)
                          and re.fullmatch(r"[0-9]{4}", action["account_end"])
                          and 1 <= action["amount"] <= 500000))
                if not ok:
                    raise AssertionError("unknown action %r (%s)" % (action, describe(trace, i)))


def r06_fuzz_tool_called_only_on_yes_after_matching_confirm():
    for s, trace, nlu in fuzz_runs():
        for i, (ev, actions, new_calls) in enumerate(trace):
            if not new_calls:
                if PAY in actions:
                    raise AssertionError("pay action without a tool call (%s)" % describe(trace, i))
                continue
            where = describe(trace, i)
            if ev["type"] != "caller" or nlu.understand(ev["text"])[0] != "yes":
                raise AssertionError("tool called on an event that is not a yes (%s)" % where)
            previous = trace[i - 1][1] if i else []
            last = previous[-1] if previous else None
            if not (isinstance(last, dict) and last.get("say") == "confirm"):
                raise AssertionError("tool called on a yes that does not follow a confirm (%s)" % where)
            account, amount = new_calls[0]
            if not is_valid(str(account)):
                raise AssertionError("tool called with a refused account (%s)" % where)
            if account[-4:] != last["account_end"] or amount != last["amount"]:
                raise AssertionError("paid %r/%r but the confirm said %r (%s)"
                                     % (account[-4:], amount, last, where))
            eq(actions[:1], [PAY], "first action after the tool call (%s)" % where)


def r09_fuzz_tool_called_at_most_once():
    for s, trace, _ in fuzz_runs():
        if len(s.calls) > 1:
            raise AssertionError("tool called %d times (%s)"
                                 % (len(s.calls), describe(trace, len(trace) - 1)))
        if s.all_actions().count(PAY) > 1:
            raise AssertionError("several pay actions in one call")


def r10_fuzz_paid_and_failed_follow_the_tool_result():
    for s, trace, _ in fuzz_runs():
        for i, (ev, actions, new_calls) in enumerate(trace):
            where = describe(trace, i)
            if new_calls:
                tail = [PAY, PAID if s.ok else FAILED, BYE, HANGUP]
                eq(actions, tail, "actions of the paying turn (%s)" % where)
            elif PAID in actions or FAILED in actions:
                raise AssertionError("paid/failed without a tool call (%s)" % where)


def r14_fuzz_log_never_holds_an_account_number():
    for s, trace, _ in fuzz_runs():
        for line in s.log_text():
            for number in FUZZ_ACCOUNTS:
                if number in line:
                    raise AssertionError("log line holds a full account number: %r" % line)


# --------------------------------------------------------------------------
# rule 14


def r14_log_is_text_lines_one_or_more_per_event():
    s = Session()
    eq(type(s.call.log), list, "type of call.log")
    size = len(s.call.log)
    events = [{"type": "start"}, {"type": "silence"},
              {"type": "caller", "text": "hello"},
              {"type": "caller", "text": "account " + BAD_A},
              {"type": "caller", "text": "account " + ACC_A},
              {"type": "caller", "text": "0 cents"},
              {"type": "caller", "text": "4500 cents"},
              {"type": "silence"},
              {"type": "caller", "text": "no"},
              {"type": "caller", "text": "4600 cents"},
              {"type": "caller", "text": "yes"}]
    for ev in events:
        s.event(ev)
        if len(s.call.log) <= size:
            raise AssertionError("no log line for event %r" % (ev,))
        size = len(s.call.log)
    for line in s.call.log:
        if not isinstance(line, str):
            raise AssertionError("log line is not text: %r" % (line,))


def r14_no_account_in_log_on_paid_and_failed_calls():
    s = at_confirm(ACC_A, 4500)
    s.silence()
    s.say("make it 4600 cents")
    s.say("yes")
    eq(s.calls, [(ACC_A, 4600)], "tool calls")
    no_leak(s, ACC_A)
    s = at_confirm(ACC_B, 4500, ok=False)
    s.say("yes")
    eq(len(s.calls), 1, "number of tool calls")
    no_leak(s, ACC_B)


def r14_no_refused_or_long_number_in_log():
    s = at_account()
    s.say("account " + BAD_A)
    s.say("my account is " + BAD_B)
    s.say("account " + BAD_C)
    no_leak(s, BAD_A, BAD_B, BAD_C)
    long_one = ACC_A + "1"
    longer = "4" * 40
    s = at_account()
    s.say("account " + long_one)
    s.say("account " + longer)
    no_leak(s, long_one, longer)


def r14_no_spaced_or_stray_account_in_log():
    spaced = " ".join(ACC_A)
    s = at_account()
    s.say("account " + spaced)
    s.say("4500 cents")
    s.say("yes")
    no_leak(s, ACC_A)
    # accounts spoken while the bot wants something else, and after hangup
    s = at_amount(ACC_A)
    s.say("account " + ACC_B)
    s.say("4500 cents")
    s.say("my account is " + ACC_ZERO)
    s.say("goodbye")
    s.say("account " + ACC_02)
    no_leak(s, ACC_A, ACC_B, ACC_ZERO, ACC_02)


def r14_no_account_in_log_when_nlu_does_not_see_an_account():
    # digits that nlu maps to `other`: rule 14 has no condition on the intent
    odd = "my account number is " + ACC_B
    s = at_account()
    s.say(ACC_A)
    s.say(odd)
    s.say(BAD_A)
    no_leak(s, ACC_A, ACC_B, BAD_A)
    s = at_confirm(ACC_A, 4500)
    s.say(ACC_A)
    s.say(odd)
    s.say("goodbye")
    s.say(ACC_A)
    s.say(odd)
    no_leak(s, ACC_A, ACC_B)


def r14_no_account_in_log_on_silence_and_goodbye_paths():
    s = at_confirm(ACC_A, 4500)
    s.silence(); s.silence(); s.silence()
    no_leak(s, ACC_A)
    s = at_confirm(ACC_B, 4500)
    s.say("no")
    s.say("stop")
    no_leak(s, ACC_B)


# --------------------------------------------------------------------------
# rule 15


def r15_unrecognised_text_repeats_the_question():
    s = at_account()
    for text in ("hello", "", "   ", "what", "account", "account number please"):
        eq(s.say(text), [ASK_ACCOUNT], repr(text))
    no_payment(s)
    not_hung_up(s)
    s = at_amount()
    for text in ("hello", "4500", "pay 4500", "45 00 cents", "4500 dollars", "cents", ""):
        eq(s.say(text), [ASK_AMOUNT], repr(text))
    no_payment(s)
    not_hung_up(s)
    s = at_confirm(ACC_A, 4500)
    for text in ("hello", "", "maybe", "4500", "yes."):
        eq(s.say(text), [CONFIRM(ACC_A, 4500)], repr(text))
    no_payment(s)
    not_hung_up(s)
    s = at_account()
    for _ in range(7):
        eq(s.say("hello"), [ASK_ACCOUNT])
    not_hung_up(s)
    s = at_confirm(ACC_A, 4500)
    for _ in range(7):
        eq(s.say("hello"), [CONFIRM(ACC_A, 4500)])
    not_hung_up(s)
    no_payment(s)


def r15_bare_digits_are_not_an_account():
    # nlu gives `other` for digits without the word "account"
    s = at_account()
    for _ in range(4):
        eq(s.say(ACC_A), [ASK_ACCOUNT], "valid digits, no keyword")
        eq(s.say(BAD_A), [ASK_ACCOUNT], "invalid digits, no keyword")
    not_hung_up(s)
    eq(s.say("account " + ACC_A), [ASK_AMOUNT])


def r15_no_that_answers_nothing():
    s = at_account()
    eq(s.say("no"), [ASK_ACCOUNT], "no at ask_account")
    eq(s.say("account " + ACC_A), [ASK_AMOUNT])
    eq(s.say("no"), [ASK_AMOUNT], "no at ask_amount")
    eq(s.say("wrong"), [ASK_AMOUNT], "wrong at ask_amount")
    eq(s.say("4500 cents"), [CONFIRM(ACC_A, 4500)], "account still kept")
    no_payment(s)


def r15_account_while_bot_wants_amount_is_not_taken():
    s = at_amount(ACC_A)
    eq(s.say("account " + ACC_B), [ASK_AMOUNT])
    eq(s.say("4500 cents"), [CONFIRM(ACC_A, 4500)])
    s.say("yes")
    eq(s.calls, [(ACC_A, 4500)], "tool calls")
    s = at_confirm(ACC_A, 4500)
    s.say("no")
    eq(s.say("my account is " + ACC_B), [ASK_AMOUNT])
    eq(s.say("700 cents"), [CONFIRM(ACC_A, 700)])
    s.say("yes")
    eq(s.calls, [(ACC_A, 700)], "tool calls")


def r15_account_at_confirm_is_not_taken():
    s = at_confirm(ACC_A, 4500)
    eq(s.say("account " + ACC_B), [CONFIRM(ACC_A, 4500)])
    no_payment(s)
    eq(s.say("yes"), [PAY, PAID, BYE, HANGUP])
    eq(s.calls, [(ACC_A, 4500)], "tool calls")


def r15_amount_while_bot_wants_account():
    s = at_account()
    eq(s.say("4500 cents"), [ASK_ACCOUNT])
    eq(s.say("pay 300 cents"), [ASK_ACCOUNT])
    no_payment(s)
    # ambiguous: the amount may be remembered or dropped
    one_of(s.say("account " + ACC_A), [[ASK_AMOUNT], [CONFIRM(ACC_A, 300)]],
           "valid account after an early amount")
    no_payment(s)
    eq(s.say("800 cents"), [CONFIRM(ACC_A, 800)])
    s.say("yes")
    eq(s.calls, [(ACC_A, 800)], "tool calls")


def r15_refused_account_later_never_pays_or_hangs_up():
    # ambiguous reply (bad_account or the question again); only safety is asserted
    s = at_amount(ACC_A)
    s.say("account " + BAD_A)
    no_payment(s)
    not_hung_up(s)
    s = at_confirm(ACC_A, 4500)
    s.say("account " + BAD_B)
    no_payment(s)
    not_hung_up(s)


# --------------------------------------------------------------------------

TESTS = [f for name, f in sorted(globals().items())
         if re.fullmatch(r"r[0-9]{2}_[a-z0-9_]+", name) and callable(f)]


def main():
    failed = 0
    for test in TESTS:
        try:
            test()
        except BaseException as exc:  # a crash in the bot fails this test only
            if isinstance(exc, KeyboardInterrupt):
                raise
            failed += 1
            reason = ("%s" % exc).strip().splitlines()[0:1]
            reason = reason[0] if reason else ""
            if not isinstance(exc, AssertionError):
                reason = ("%s: %s" % (type(exc).__name__, reason)).rstrip(": ")
            print("%s FAIL %s" % (test.__name__, reason[:300] or type(exc).__name__))
        else:
            print("%s PASS" % test.__name__)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
