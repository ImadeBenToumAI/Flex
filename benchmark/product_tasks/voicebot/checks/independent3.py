"""Independent black-box tests (set 3) for the bill-payment dialogue manager.

Written from repo/README.md and repo/nlu.py only. Every test is a top-level
function named r<rule>_<description>; it passes when it returns normally.
"""
import random
import re

from bot import Call
import nlu  # read only: used by the reference model to know how a text is understood


# ----------------------------------------------------------------------------
# Building blocks
# ----------------------------------------------------------------------------

GREET = {"say": "greet"}
ASK_ACCOUNT = {"say": "ask_account"}
ASK_AMOUNT = {"say": "ask_amount"}
BAD_ACCOUNT = {"say": "bad_account"}
BAD_AMOUNT = {"say": "bad_amount"}
PAID = {"say": "paid"}
FAILED = {"say": "failed"}
BYE = {"say": "bye"}
PAY = {"pay": True}
HANGUP = {"hangup": True}
END = [BYE, HANGUP]
REFUSED = [BAD_ACCOUNT, ASK_ACCOUNT]
NOT_AMOUNT = [BAD_AMOUNT, ASK_AMOUNT]

TEN_DIGITS = re.compile(r"[0-9]{10,}")
WILD = None  # the README gives no action list for the turn that accepts an account


def make_account(first8):
    """Valid account from its first eight digits (rule 2)."""
    assert len(first8) == 8 and first8.isdigit()
    return first8 + "%02d" % (98 - int(first8) % 97)


def first8_with_remainder(rem, start=10000000):
    n = start
    while n % 97 != rem:
        n += 1
    return "%08d" % n


ACC_A = make_account("12345678")
ACC_B = make_account("87654321")
ACC_C = make_account("40302010")
ACC_ZERO = "0000000098"            # first eight 00000000 -> 98 - 0
ACC_LEAD = make_account("00012345")


def wrong_check(account, delta=1):
    """Same first eight digits, check digits shifted (never valid)."""
    check = (int(account[8:]) + delta) % 100
    out = account[:8] + "%02d" % check
    assert out != account
    return out


BAD_A = wrong_check(ACC_A)
BAD_B = wrong_check(ACC_B, 7)
BAD_C = wrong_check(ACC_C, 50)


def confirm(account, amount):
    return {"say": "confirm", "account_end": account[-4:], "amount": amount}


class Line:
    """One call with a recording fake payment tool."""

    def __init__(self, ok=True):
        self.ok = ok
        self.calls = []
        self.call = Call(self.pay)
        self.first = self.call.handle({"type": "start"})

    def pay(self, account, amount):
        self.calls.append((account, amount))
        return {"ok": self.ok}

    def say(self, text):
        return self.call.handle({"type": "caller", "text": text})

    def quiet(self):
        return self.call.handle({"type": "silence"})

    def log(self):
        return self.call.log


def check_accept_turn(actions, what="accepting a valid account"):
    """What the text does state about the turn that accepts an account."""
    assert isinstance(actions, list), "%s: handle must return a list, got %r" % (what, actions)
    for act in actions:
        assert act != HANGUP, "%s must not hang up: %r" % (what, actions)
        assert act != PAY, "%s must not pay: %r" % (what, actions)
        assert not (isinstance(act, dict) and act.get("say") in
                    ("confirm", "paid", "failed", "bye", "bad_account")), \
            "%s gave %r" % (what, actions)


def give_account(line, account=ACC_A, text=None):
    actions = line.say(text if text is not None else "my account is " + account)
    check_accept_turn(actions)
    assert line.calls == [], "tool called on account turn"
    return actions


def at_amount(account=ACC_A, ok=True):
    line = Line(ok)
    give_account(line, account)
    return line


def at_confirm(account=ACC_A, cents=4500, ok=True):
    line = at_amount(account, ok)
    got = line.say("pay %d cents" % cents)
    assert got == [confirm(account, cents)], "expected confirm, got %r" % (got,)
    return line


def expect(got, want, where=""):
    assert got == want, "%s expected %r, got %r" % (where, want, got)


def assert_wants_amount(line, where=""):
    """An unrecognised text is answered by the question the bot is on."""
    expect(line.say("what was that"), [ASK_AMOUNT], where + " (bot should want an amount)")


def assert_wants_account(line, where=""):
    expect(line.say("what was that"), [ASK_ACCOUNT], where + " (bot should want an account)")


def assert_dead(line, where=""):
    before = list(line.calls)
    for text in ("yes", "no", "goodbye", "my account is " + ACC_B, "pay 300 cents",
                 "hello", "account " + BAD_B, "pay -3 cents"):
        expect(line.say(text), [], where + " after hangup, caller %r:" % text)
    for _ in range(4):
        expect(line.quiet(), [], where + " after hangup, silence:")
    assert line.calls == before, where + " tool called after hangup: %r" % (line.calls,)


def assert_log_clean(line, where=""):
    log = line.log()
    assert isinstance(log, list), "call.log must be a list"
    for entry in log:
        assert isinstance(entry, str), "log lines must be text, got %r" % (entry,)
        assert not TEN_DIGITS.search(entry), \
            "%s log line holds 10 or more digits in a row: %r" % (where, entry[:120])


def assert_accepted(account, text=None):
    line = Line()
    give_account(line, account, text)
    assert_wants_amount(line, "after valid account %s" % account)
    return line


def assert_refused(text):
    line = Line()
    expect(line.say(text), REFUSED, "refused account %r:" % text[:40])
    assert_wants_account(line, "after refused account")
    assert line.calls == []
    return line


def assert_amount_ok(text, cents):
    line = at_amount()
    expect(line.say(text), [confirm(ACC_A, cents)], "amount %r:" % text[:40])
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes after amount %r:" % text[:40])
    assert line.calls == [(ACC_A, cents)], "tool calls %r" % (line.calls,)
    assert type(line.calls[0][1]) is int, "amount passed to the tool must be a whole number"
    return line


def assert_amount_bad(text):
    line = at_amount()
    expect(line.say(text), NOT_AMOUNT, "amount %r:" % text[:40])
    assert_wants_amount(line, "after refused amount")
    expect(line.say("yes"), [ASK_AMOUNT], "yes after refused amount:")
    assert line.calls == []
    return line


# ----------------------------------------------------------------------------
# Reference model, written from the README
# ----------------------------------------------------------------------------

def model_account_ok(value):
    if len(value) != 10 or any(c not in "0123456789" for c in value):
        return False
    return value[8:] == "%02d" % (98 - int(value[:8]) % 97)


def model_cents(value):
    if not value or any(c not in "0123456789" for c in value):
        return None
    core = value.lstrip("0")
    if core == "" or len(core) > 6:
        return None
    number = int(core)
    return number if 1 <= number <= 500000 else None


class Ref:
    def __init__(self):
        self.stage = "account"
        self.account = None
        self.amount = None
        self.row = 0
        self.quiet = 0
        self.over = False
        self.pays = []

    def question(self):
        if self.stage == "account":
            return ASK_ACCOUNT
        if self.stage == "amount":
            return ASK_AMOUNT
        return confirm(self.account, self.amount)

    def silence(self):
        if self.over:
            return []
        self.quiet += 1
        if self.quiet >= 3:
            self.over = True
            return list(END)
        return [self.question()]

    def caller(self, text, ok):
        if self.over:
            return []
        self.quiet = 0
        intent, value = nlu.understand(text)
        if intent == "goodbye":
            self.over = True
            return list(END)
        if self.stage == "account":
            if intent != "account":
                self.row = 0
                return [ASK_ACCOUNT]
            if model_account_ok(value):
                self.row = 0
                self.account = value
                self.stage = "amount"
                return WILD
            self.row += 1
            if self.row >= 3:
                self.over = True
                return list(END)
            return list(REFUSED)
        if intent == "amount":
            cents = model_cents(value)
            if cents is None:
                self.stage = "amount"
                self.amount = None
                return list(NOT_AMOUNT)
            self.amount = cents
            self.stage = "confirm"
            return [self.question()]
        if self.stage == "confirm":
            if intent == "yes":
                self.pays.append((self.account, self.amount))
                self.over = True
                return [PAY, PAID if ok else FAILED, BYE, HANGUP]
            if intent == "no":
                self.stage = "amount"
                self.amount = None
                return [ASK_AMOUNT]
            return [self.question()]
        return [ASK_AMOUNT]


VALID_POOL = [ACC_A, ACC_B, ACC_C, ACC_ZERO, ACC_LEAD,
              make_account(first8_with_remainder(0)),
              make_account(first8_with_remainder(96)),
              make_account(first8_with_remainder(89))]

YES_TEXTS = ["yes", "Yes please", "correct", "that is right", "  YES "]
NO_TEXTS = ["no", "No thanks", "wrong"]
BYE_TEXTS = ["goodbye", "bye", "Stop"]
OTHER_TEXTS = ["hello", "", "what", "+5 cents", "4500", "yes yes", "account", "45,00 cents",
               "1234567890", "12345678901234567890", "my card is 1234567890123456",
               "account1234567890", "pay 5 cent", ".5 cents", "nope", "cents"]


def random_text(rng, weights):
    kinds = ["valid_account", "bad_account", "valid_amount", "bad_amount", "yes", "no",
             "other", "goodbye", "silence"]
    kind = rng.choices(kinds, weights=weights)[0]
    if kind == "silence":
        return None
    if kind == "valid_account":
        acc = rng.choice(VALID_POOL)
        if rng.random() < 0.2:
            acc = " ".join([acc[:4], acc[4:7], acc[7:]])
        return rng.choice(["my account is ", "account ", "Account "]) + acc
    if kind == "bad_account":
        pick = rng.randrange(6)
        if pick == 0:
            digits = wrong_check(rng.choice(VALID_POOL), rng.randrange(1, 100))
        elif pick == 1:
            digits = rng.choice(VALID_POOL)[:9]
        elif pick == 2:
            digits = rng.choice(VALID_POOL) + str(rng.randrange(10))
        elif pick == 3:
            digits = "".join(rng.choice("0123456789") for _ in range(rng.randrange(1, 30)))
            if model_account_ok(digits):
                digits += "1"
        elif pick == 4:
            digits = "".join(rng.choice("0123456789") for _ in range(4400))
        else:
            digits = "%010d" % rng.randrange(10 ** 10)
            if model_account_ok(digits):
                digits = wrong_check(digits)
        return rng.choice(["my account is ", "account "]) + digits
    if kind == "valid_amount":
        cents = rng.choice([1, 7, 100, 4500, 499999, 500000, rng.randrange(1, 500001)])
        text = str(cents)
        if rng.random() < 0.3:
            text = "0" * rng.choice([1, 3, 12, 4400]) + text
        return rng.choice(["pay ", "make it ", "change it to ", ""]) + text + " cents"
    if kind == "bad_amount":
        text = rng.choice(["0", "000", "-5", "12.5", "45.00", "500001", "999999999999",
                           "-0", "0.5", "-12.5", "1234567890123", "9" * 4400,
                           "0" * 4400, "1" + "0" * 4400, "1234567890.5"])
        return rng.choice(["pay ", "make it ", "change it to ", ""]) + text + " cents"
    if kind == "yes":
        return rng.choice(YES_TEXTS)
    if kind == "no":
        return rng.choice(NO_TEXTS)
    if kind == "goodbye":
        return rng.choice(BYE_TEXTS)
    return rng.choice(OTHER_TEXTS)


def run_random(seed, weights, calls, turns):
    rng = random.Random(seed)
    for number in range(calls):
        ok = rng.random() < 0.75
        line = Line(ok)
        ref = Ref()
        where = "seed %d call %d" % (seed, number)
        expect(line.first, [GREET, ASK_ACCOUNT], where + " start:")
        seen = len(line.log())
        assert seen >= 1, where + ": start added no log line"
        history = []
        for turn in range(turns):
            text = random_text(rng, weights)
            was_over = ref.over
            if text is None:
                want = ref.silence()
                got = line.quiet()
                history.append("<silence>")
            else:
                want = ref.caller(text, ok)
                got = line.say(text)
                history.append(text if len(text) < 50 else text[:30] + "...(%d chars)" % len(text))
            tail = "%s turn %d, last events %r:" % (where, turn, history[-6:])
            if want is WILD:
                check_accept_turn(got, tail)
            else:
                expect(got, want, tail)
            assert line.calls == ref.pays, "%s tool calls %r, expected %r" % (tail, line.calls, ref.pays)
            log = line.log()
            if not was_over:
                assert len(log) > seen, tail + " event added no log line"
            for entry in log[seen:]:
                assert isinstance(entry, str), tail + " log line is not text"
                assert not TEN_DIGITS.search(entry), tail + " 10+ digits in log line %r" % entry[:120]
            seen = len(log)
        assert len(line.calls) <= 1


# ----------------------------------------------------------------------------
# Rule 1 - start
# ----------------------------------------------------------------------------

def r01_start_greets_then_asks_account():
    line = Line()
    expect(line.first, [GREET, ASK_ACCOUNT], "start:")


def r01_start_does_not_call_tool_or_hang_up():
    line = Line()
    assert line.calls == [], "tool called on start"
    assert HANGUP not in line.first and BYE not in line.first
    expect(line.say("hello"), [ASK_ACCOUNT], "call still alive after start:")


def r01_every_call_starts_the_same_way():
    first = Line()
    first.say("my account is " + ACC_A)
    first.say("pay 100 cents")
    second = Line()
    expect(second.first, [GREET, ASK_ACCOUNT], "second call start:")
    expect(second.say("pay 100 cents"), [ASK_ACCOUNT], "second call must not share state:")
    expect(second.say("yes"), [ASK_ACCOUNT], "second call must not share state:")
    assert second.calls == [] and first.calls == []


def r01_bot_is_on_the_account_question_after_start():
    line = Line()
    expect(line.quiet(), [ASK_ACCOUNT], "silence right after start:")
    expect(line.say("yes"), [ASK_ACCOUNT], "yes right after start:")
    assert line.calls == []


# ----------------------------------------------------------------------------
# Rule 2 - account numbers
# ----------------------------------------------------------------------------

def r02_valid_account_is_accepted():
    assert_accepted(ACC_A)
    assert_accepted(ACC_B, "account " + ACC_B)


def r02_wrong_check_digits_are_refused():
    assert_refused("my account is " + BAD_A)
    assert_refused("account " + BAD_B)


def r02_check_digits_off_by_one_either_way_are_refused():
    assert_refused("account " + wrong_check(ACC_C, 1))
    assert_refused("account " + wrong_check(ACC_C, 99))


def r02_every_wrong_check_pair_is_refused_for_one_prefix():
    good = ACC_A[8:]
    for pair in range(100):
        digits = ACC_A[:8] + "%02d" % pair
        line = Line()
        got = line.say("account " + digits)
        if "%02d" % pair == good:
            check_accept_turn(got)
            assert_wants_amount(line, "valid pair %02d" % pair)
        else:
            expect(got, REFUSED, "check pair %02d:" % pair)


def r02_nine_digits_are_refused():
    assert_refused("my account is " + ACC_A[:9])
    assert_refused("account " + ACC_A[1:])


def r02_eleven_digits_are_refused_even_if_first_ten_are_valid():
    assert_refused("my account is " + ACC_A + "0")
    assert_refused("account 0" + ACC_A)
    assert_refused("account " + ACC_A + ACC_A)


def r02_remainder_zero_gives_check_98():
    first8 = first8_with_remainder(0)
    assert_accepted(first8 + "98")
    assert_refused("account " + first8 + "01")
    assert_refused("account " + first8 + "00")
    assert_refused("account " + first8 + "97")


def r02_remainder_96_gives_check_02_on_two_digits():
    first8 = first8_with_remainder(96)
    assert_accepted(first8 + "02")
    assert_refused("account " + first8 + "2")
    assert_refused("account " + first8 + "20")
    assert_refused("account " + first8 + "99")


def r02_remainder_one_gives_check_97_and_89_gives_09():
    one = first8_with_remainder(1)
    assert_accepted(one + "97")
    assert_refused("account " + one + "00")
    nine = first8_with_remainder(89)
    assert_accepted(nine + "09")
    assert_refused("account " + nine + "90")
    ten = first8_with_remainder(88)
    assert_accepted(ten + "10")


def r02_accounts_with_leading_zeros_are_accepted():
    assert_accepted(ACC_ZERO)
    assert_accepted("0000009602")   # 96 % 97 = 96 -> 02
    assert_accepted("0000009798")   # 97 % 97 = 0  -> 98
    assert_accepted(ACC_LEAD)
    assert_refused("account 0000000000")
    assert_refused("account 0000000097")


def r02_leading_zeros_do_not_shorten_or_pad_an_account():
    # 98 alone, or the valid number without its leading zeros, is not 10 digits
    assert_refused("account 98")
    assert_refused("account " + ACC_LEAD.lstrip("0"))
    assert_refused("account 0" + ACC_ZERO)


def r02_spaced_digits_are_one_account():
    spaced = " ".join(ACC_A)
    assert_accepted(ACC_A, "my account is " + spaced)
    assert_refused("account " + " ".join(BAD_A))


def r02_account_of_thousands_of_digits_is_refused_without_error():
    assert_refused("my account is " + "9" * 5000)
    assert_refused("account " + ACC_A * 500)
    assert_refused("account " + "0" * 4990 + ACC_A)


def r02_refused_account_keeps_the_bot_on_the_account_question():
    line = Line()
    expect(line.say("account " + BAD_A), REFUSED, "first refusal:")
    give_account(line, ACC_B)
    expect(line.say("pay 250 cents"), [confirm(ACC_B, 250)], "amount after second try:")
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")
    assert line.calls == [(ACC_B, 250)]


# ----------------------------------------------------------------------------
# Rule 3 - amounts
# ----------------------------------------------------------------------------

def r03_amount_of_one_cent_is_accepted():
    assert_amount_ok("pay 1 cents", 1)


def r03_amount_500000_is_accepted():
    assert_amount_ok("pay 500000 cents", 500000)


def r03_amount_500001_is_refused():
    assert_amount_bad("pay 500001 cents")
    assert_amount_bad("pay 999999 cents")
    assert_amount_bad("1000000 cents")


def r03_amount_zero_is_refused():
    assert_amount_bad("pay 0 cents")
    assert_amount_bad("000 cents")


def r03_leading_zeros_are_allowed():
    assert_amount_ok("pay 007 cents", 7)
    assert_amount_ok("make it 0500000 cents", 500000)
    assert_amount_ok("00000000000000000042 cents", 42)


def r03_leading_zeros_do_not_rescue_a_too_large_amount():
    assert_amount_bad("pay 0500001 cents")
    assert_amount_bad("pay 0005000000 cents")


def r03_minus_sign_is_refused():
    assert_amount_bad("pay -5 cents")
    assert_amount_bad("-4500 cents")
    assert_amount_bad("pay -0 cents")
    assert_amount_bad("make it -500000 cents")


def r03_decimal_point_is_refused():
    assert_amount_bad("pay 12.5 cents")
    assert_amount_bad("pay 45.00 cents")
    assert_amount_bad("7.0 cents")
    assert_amount_bad("change it to 0.5 cents")
    assert_amount_bad("pay -12.5 cents")


def r03_all_three_phrasings_and_bare_number_are_amounts():
    assert_amount_ok("pay 4500 cents", 4500)
    assert_amount_ok("make it 4501 cents", 4501)
    assert_amount_ok("change it to 4502 cents", 4502)
    assert_amount_ok("4503 cents", 4503)
    assert_amount_ok("  PAY 4504 CENTS ", 4504)


def r03_amount_of_thousands_of_digits_is_refused_without_error():
    assert_amount_bad("pay " + "9" * 5000 + " cents")
    assert_amount_bad("pay 1" + "0" * 5000 + " cents")
    assert_amount_bad("pay -" + "3" * 5000 + " cents")
    assert_amount_bad("pay " + "1" * 5000 + "." + "5" * 5000 + " cents")


def r03_thousands_of_leading_zeros_are_still_leading_zeros():
    assert_amount_ok("pay " + "0" * 5000 + "7 cents", 7)
    assert_amount_ok("pay " + "0" * 6000 + "500000 cents", 500000)


def r03_thousands_of_zeros_alone_or_before_a_large_number_are_refused():
    assert_amount_bad("pay " + "0" * 5000 + " cents")
    assert_amount_bad("pay " + "0" * 5000 + "500001 cents")


def r03_refused_amount_then_valid_amount_is_confirmed():
    line = at_amount()
    expect(line.say("pay 12.5 cents"), NOT_AMOUNT, "decimal:")
    expect(line.say("pay 0 cents"), NOT_AMOUNT, "zero:")
    expect(line.say("pay 500001 cents"), NOT_AMOUNT, "too large:")
    expect(line.say("pay 125 cents"), [confirm(ACC_A, 125)], "valid after refusals:")
    assert line.calls == []


def r03_many_refused_amounts_never_hang_up():
    line = at_amount()
    for i in range(8):
        expect(line.say("pay -%d cents" % (i + 1)), NOT_AMOUNT, "refused amount %d:" % i)
    expect(line.say("pay 9 cents"), [confirm(ACC_A, 9)], "valid after eight refusals:")


# ----------------------------------------------------------------------------
# Rule 4 - three refused accounts in a row
# ----------------------------------------------------------------------------

def r04_third_refused_account_in_a_row_says_bye_and_hangs_up_only():
    line = Line()
    expect(line.say("account " + BAD_A), REFUSED, "1st:")
    expect(line.say("account " + BAD_B), REFUSED, "2nd:")
    expect(line.say("account " + BAD_C), END, "3rd:")
    assert line.calls == []
    assert_dead(line)


def r04_same_refused_number_three_times_counts_three():
    line = Line()
    expect(line.say("account " + BAD_A), REFUSED, "1st:")
    expect(line.say("account " + BAD_A), REFUSED, "2nd:")
    expect(line.say("account " + BAD_A), END, "3rd:")


def r04_all_kinds_of_refusal_count():
    line = Line()
    expect(line.say("account " + ACC_A[:9]), REFUSED, "short:")
    expect(line.say("account " + "7" * 5000), REFUSED, "very long:")
    expect(line.say("my account is " + BAD_C), END, "wrong check:")


def r04_silence_between_refusals_does_not_break_the_row():
    line = Line()
    expect(line.say("account " + BAD_A), REFUSED, "1st:")
    expect(line.quiet(), [ASK_ACCOUNT], "silence:")
    expect(line.say("account " + BAD_B), REFUSED, "2nd:")
    expect(line.quiet(), [ASK_ACCOUNT], "silence:")
    expect(line.say("account " + BAD_C), END, "3rd:")


def r04_two_silences_between_each_refusal_do_not_break_the_row():
    line = Line()
    expect(line.quiet(), [ASK_ACCOUNT], "silence before:")
    expect(line.say("account " + BAD_A), REFUSED, "1st:")
    expect(line.quiet(), [ASK_ACCOUNT], "silence:")
    expect(line.quiet(), [ASK_ACCOUNT], "silence:")
    expect(line.say("account " + BAD_B), REFUSED, "2nd:")
    expect(line.quiet(), [ASK_ACCOUNT], "silence:")
    expect(line.quiet(), [ASK_ACCOUNT], "silence:")
    expect(line.say("account " + BAD_C), END, "3rd:")


def r04_unrecognised_turn_breaks_the_row():
    line = Line()
    expect(line.say("account " + BAD_A), REFUSED, "1st:")
    expect(line.say("account " + BAD_B), REFUSED, "2nd:")
    expect(line.say("sorry let me look"), [ASK_ACCOUNT], "other:")
    expect(line.say("account " + BAD_C), REFUSED, "1st of new row:")
    expect(line.say("account " + BAD_A), REFUSED, "2nd of new row:")
    expect(line.say("account " + BAD_B), END, "3rd of new row:")


def r04_yes_and_no_break_the_row():
    for word in ("yes", "no"):
        line = Line()
        expect(line.say("account " + BAD_A), REFUSED, "1st:")
        expect(line.say("account " + BAD_B), REFUSED, "2nd:")
        expect(line.say(word), [ASK_ACCOUNT], word + ":")
        expect(line.say("account " + BAD_C), REFUSED, "after %s, 1st of new row:" % word)
        expect(line.say("account " + BAD_C), REFUSED, "after %s, 2nd of new row:" % word)
        expect(line.say("account " + BAD_C), END, "after %s, 3rd of new row:" % word)


def r04_amount_given_too_early_breaks_the_row():
    for text in ("pay 4500 cents", "pay -5 cents", "pay 12.5 cents"):
        line = Line()
        expect(line.say("account " + BAD_A), REFUSED, "1st:")
        expect(line.say("account " + BAD_B), REFUSED, "2nd:")
        expect(line.say(text), [ASK_ACCOUNT], "early amount %r:" % text)
        expect(line.say("account " + BAD_C), REFUSED, "after %r, 1st of new row:" % text)
        expect(line.say("account " + BAD_A), REFUSED, "after %r, 2nd of new row:" % text)
        expect(line.say("account " + BAD_B), END, "after %r, 3rd of new row:" % text)


def r04_break_then_silence_still_needs_three_fresh_refusals():
    line = Line()
    expect(line.say("account " + BAD_A), REFUSED, "1st:")
    expect(line.say("hmm"), [ASK_ACCOUNT], "other:")
    expect(line.quiet(), [ASK_ACCOUNT], "silence:")
    expect(line.say("account " + BAD_B), REFUSED, "1st of new row:")
    expect(line.quiet(), [ASK_ACCOUNT], "silence:")
    expect(line.say("account " + BAD_C), REFUSED, "2nd of new row:")
    expect(line.say("account " + BAD_A), END, "3rd of new row:")


def r04_two_refusals_then_a_valid_account_goes_on_normally():
    line = Line()
    expect(line.say("account " + BAD_A), REFUSED, "1st:")
    expect(line.say("account " + BAD_B), REFUSED, "2nd:")
    give_account(line, ACC_C)
    expect(line.say("pay 800 cents"), [confirm(ACC_C, 800)], "amount:")
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")
    assert line.calls == [(ACC_C, 800)]


def r04_many_refusals_never_in_a_row_of_three_do_not_hang_up():
    line = Line()
    for i in range(6):
        expect(line.say("account " + BAD_A), REFUSED, "round %d 1st:" % i)
        expect(line.say("account " + BAD_B), REFUSED, "round %d 2nd:" % i)
        expect(line.say("one moment"), [ASK_ACCOUNT], "round %d other:" % i)
    assert_wants_account(line)


# ----------------------------------------------------------------------------
# Rule 5 - confirm
# ----------------------------------------------------------------------------

def r05_confirm_has_last_four_digits_and_amount():
    line = at_amount(ACC_A)
    expect(line.say("pay 4500 cents"), [{"say": "confirm", "account_end": ACC_A[6:], "amount": 4500}],
           "confirm:")
    assert line.calls == []


def r05_account_end_is_text_and_keeps_leading_zeros():
    line = at_amount(ACC_ZERO)
    got = line.say("pay 30 cents")
    expect(got, [{"say": "confirm", "account_end": "0098", "amount": 30}], "confirm:")
    assert isinstance(got[0]["account_end"], str)


def r05_confirm_amount_is_a_number_without_leading_zeros():
    line = at_amount(ACC_B)
    got = line.say("pay 000120 cents")
    expect(got, [confirm(ACC_B, 120)], "confirm:")
    assert type(got[0]["amount"]) is int, "confirm amount must be a whole number, got %r" % (got[0]["amount"],)


def r05_confirm_after_spaced_account_uses_its_digits():
    line = Line()
    give_account(line, ACC_C, "account " + ACC_C[:3] + " " + ACC_C[3:8] + " " + ACC_C[8:])
    expect(line.say("pay 77 cents"), [confirm(ACC_C, 77)], "confirm:")


def r05_no_confirm_without_a_valid_amount():
    line = at_amount()
    for text in ("pay 0 cents", "hello", "yes", "no", "account " + ACC_B):
        got = line.say(text)
        assert all(a.get("say") != "confirm" for a in got), "confirm without amount on %r: %r" % (text, got)
    expect(line.say("pay 500000 cents"), [confirm(ACC_A, 500000)], "confirm:")


def r05_no_confirm_without_a_valid_account():
    line = Line()
    expect(line.say("pay 4500 cents"), [ASK_ACCOUNT], "amount first:")
    expect(line.say("account " + BAD_A), REFUSED, "refused account:")
    expect(line.say("pay 4500 cents"), [ASK_ACCOUNT], "amount after refused account:")
    assert line.calls == []


# ----------------------------------------------------------------------------
# Rule 6 - payment on yes
# ----------------------------------------------------------------------------

def r06_yes_at_confirm_pays_then_paid_bye_hangup():
    line = at_confirm(ACC_A, 4500)
    assert line.calls == [], "tool called before the yes"
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")
    assert line.calls == [(ACC_A, 4500)], "tool calls %r" % (line.calls,)


def r06_tool_gets_account_as_ten_digit_text_and_amount_as_whole_number():
    line = at_confirm(ACC_ZERO, 1)
    line.say("yes")
    assert len(line.calls) == 1
    account, amount = line.calls[0]
    assert isinstance(account, str) and account == "0000000098", "account passed: %r" % (account,)
    assert type(amount) is int and amount == 1, "amount passed: %r" % (amount,)


def r06_every_yes_wording_pays():
    for word in ("yes", "yes please", "correct", "that is right", "  YES  ", "Correct"):
        line = at_confirm(ACC_B, 321)
        expect(line.say(word), [PAY, PAID, BYE, HANGUP], "%r:" % word)
        assert line.calls == [(ACC_B, 321)]


def r06_spaced_account_is_paid_as_plain_digits():
    line = Line()
    give_account(line, ACC_A, "my account is " + " ".join(ACC_A))
    expect(line.say("0099 cents"), [confirm(ACC_A, 99)], "confirm:")
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")
    assert line.calls == [(ACC_A, 99)], "tool calls %r" % (line.calls,)


def r06_yes_before_any_confirm_pays_nothing():
    line = Line()
    expect(line.say("yes"), [ASK_ACCOUNT], "yes at account question:")
    give_account(line)
    expect(line.say("yes"), [ASK_AMOUNT], "yes at amount question:")
    expect(line.say("correct"), [ASK_AMOUNT], "correct at amount question:")
    assert line.calls == []


def r06_tool_is_not_called_by_anything_but_yes():
    line = at_confirm(ACC_A, 600)
    for text in ("ok", "yes yes", "sure", "account " + ACC_B, "y"):
        expect(line.say(text), [confirm(ACC_A, 600)], "%r at confirm:" % text)
        assert line.calls == [], "tool called on %r" % text
    expect(line.quiet(), [confirm(ACC_A, 600)], "silence at confirm:")
    assert line.calls == []


def r06_yes_pays_the_account_and_amount_of_the_confirm_it_answers():
    line = at_amount(ACC_C)
    expect(line.say("pay 100 cents"), [confirm(ACC_C, 100)], "1st confirm:")
    expect(line.say("account " + ACC_B), [confirm(ACC_C, 100)], "other account at confirm:")
    expect(line.say("make it 200 cents"), [confirm(ACC_C, 200)], "2nd confirm:")
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")
    assert line.calls == [(ACC_C, 200)], "tool calls %r" % (line.calls,)


# ----------------------------------------------------------------------------
# Rule 7 - no at the confirm
# ----------------------------------------------------------------------------

def r07_no_at_confirm_asks_amount_and_pays_nothing():
    line = at_confirm()
    expect(line.say("no"), [ASK_AMOUNT], "no:")
    assert line.calls == []


def r07_every_no_wording_works():
    for word in ("no", "no thanks", "wrong", " NO ", "Wrong"):
        line = at_confirm()
        expect(line.say(word), [ASK_AMOUNT], "%r:" % word)
        assert line.calls == []


def r07_no_keeps_the_account():
    line = at_confirm(ACC_B, 4500)
    expect(line.say("no"), [ASK_AMOUNT], "no:")
    expect(line.say("pay 4600 cents"), [confirm(ACC_B, 4600)], "new amount:")
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")
    assert line.calls == [(ACC_B, 4600)]


def r07_after_no_the_bot_wants_an_amount_not_an_account():
    line = at_confirm(ACC_A, 50)
    expect(line.say("no"), [ASK_AMOUNT], "no:")
    expect(line.say("my account is " + ACC_B), [ASK_AMOUNT], "account after no:")
    expect(line.say("account " + BAD_B), [ASK_AMOUNT], "wrong account after no:")
    expect(line.quiet(), [ASK_AMOUNT], "silence after no:")
    expect(line.say("pay 60 cents"), [confirm(ACC_A, 60)], "amount:")
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")
    assert line.calls == [(ACC_A, 60)]


def r07_no_several_times_then_pay():
    line = at_confirm(ACC_A, 10)
    for cents in (20, 30, 40):
        expect(line.say("no"), [ASK_AMOUNT], "no:")
        expect(line.say("pay %d cents" % cents), [confirm(ACC_A, cents)], "amount %d:" % cents)
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")
    assert line.calls == [(ACC_A, 40)]


# ----------------------------------------------------------------------------
# Rule 8 - changed amounts, stray yes, refused amount at the confirm
# ----------------------------------------------------------------------------

def r08_new_amount_at_confirm_replaces_the_old_one():
    line = at_confirm(ACC_A, 4500)
    expect(line.say("change it to 5500 cents"), [confirm(ACC_A, 5500)], "new confirm:")
    assert line.calls == []
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")
    assert line.calls == [(ACC_A, 5500)]


def r08_amount_changed_several_times_pays_the_last():
    line = at_confirm(ACC_B, 1)
    for cents in (2, 500000, 3, 77):
        expect(line.say("make it %d cents" % cents), [confirm(ACC_B, cents)], "confirm %d:" % cents)
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")
    assert line.calls == [(ACC_B, 77)]


def r08_same_amount_again_is_confirmed_again():
    line = at_confirm(ACC_A, 900)
    expect(line.say("pay 900 cents"), [confirm(ACC_A, 900)], "same amount:")
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")
    assert line.calls == [(ACC_A, 900)]


def r08_yes_after_no_pays_nothing():
    line = at_confirm()
    expect(line.say("no"), [ASK_AMOUNT], "no:")
    expect(line.say("yes"), [ASK_AMOUNT], "yes after no:")
    expect(line.say("yes please"), [ASK_AMOUNT], "second yes after no:")
    assert line.calls == []


def r08_refused_amount_at_confirm_cancels_it():
    for text in ("pay 0 cents", "make it -5 cents", "change it to 12.5 cents",
                 "pay 500001 cents", "pay " + "8" * 5000 + " cents"):
        line = at_confirm(ACC_A, 4500)
        expect(line.say(text), NOT_AMOUNT, "refused amount %r at confirm:" % text[:30])
        expect(line.say("yes"), [ASK_AMOUNT], "yes after cancelled confirm:")
        assert line.calls == [], "paid after cancelled confirm"


def r08_after_cancelled_confirm_the_bot_wants_an_amount():
    line = at_confirm(ACC_A, 4500)
    expect(line.say("pay 45.00 cents"), NOT_AMOUNT, "refused amount at confirm:")
    expect(line.quiet(), [ASK_AMOUNT], "silence:")
    expect(line.say("hello"), [ASK_AMOUNT], "other:")
    expect(line.say("no"), [ASK_AMOUNT], "no:")
    expect(line.say("pay 4600 cents"), [confirm(ACC_A, 4600)], "new amount:")
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")
    assert line.calls == [(ACC_A, 4600)]


def r08_refused_amount_while_wanting_amount_keeps_nothing_to_confirm():
    line = at_confirm(ACC_A, 4500)
    expect(line.say("no"), [ASK_AMOUNT], "no:")
    expect(line.say("pay -1 cents"), NOT_AMOUNT, "refused amount:")
    expect(line.say("yes"), [ASK_AMOUNT], "yes:")
    expect(line.say("account " + ACC_B), [ASK_AMOUNT], "account:")
    assert line.calls == []


# ----------------------------------------------------------------------------
# Rule 9 - at most one tool call
# ----------------------------------------------------------------------------

def r09_tool_called_exactly_once_on_a_paid_call():
    line = at_confirm(ACC_A, 4500)
    line.say("yes")
    for _ in range(5):
        line.say("yes")
        line.say("pay 100 cents")
        line.quiet()
    assert line.calls == [(ACC_A, 4500)], "tool calls %r" % (line.calls,)


def r09_tool_not_called_again_after_a_failure():
    line = at_confirm(ACC_A, 4500, ok=False)
    line.say("yes")
    line.ok = True
    for text in ("yes", "pay 4500 cents", "yes", "my account is " + ACC_A, "pay 1 cents", "yes"):
        expect(line.say(text), [], "after failed payment, %r:" % text)
    assert line.calls == [(ACC_A, 4500)], "tool calls %r" % (line.calls,)


def r09_many_confirms_one_payment():
    line = at_amount(ACC_C)
    for cents in range(1, 40):
        expect(line.say("pay %d cents" % cents), [confirm(ACC_C, cents)], "confirm:")
        if cents % 3 == 0:
            expect(line.say("no"), [ASK_AMOUNT], "no:")
        elif cents % 3 == 1:
            expect(line.say("pardon"), [confirm(ACC_C, cents)], "other:")
        assert line.calls == []
    expect(line.say("pay 41 cents"), [confirm(ACC_C, 41)], "last confirm:")
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")
    assert line.calls == [(ACC_C, 41)]


def r09_calls_ending_without_a_yes_never_call_the_tool():
    line = at_confirm()
    line.say("goodbye")
    assert line.calls == []
    line = at_confirm()
    line.quiet(), line.quiet(), line.quiet()
    assert line.calls == []
    line = Line()
    for _ in range(3):
        line.say("account " + BAD_A)
    line.say("yes")
    assert line.calls == []


# ----------------------------------------------------------------------------
# Rule 10 - tool failure
# ----------------------------------------------------------------------------

def r10_failed_payment_says_failed_bye_hangup():
    line = at_confirm(ACC_A, 4500, ok=False)
    expect(line.say("yes"), [PAY, FAILED, BYE, HANGUP], "yes with failing tool:")


def r10_failed_payment_never_says_paid():
    line = at_confirm(ACC_B, 12, ok=False)
    got = line.say("that is right")
    assert PAID not in got, "paid said on a failed payment: %r" % (got,)
    assert FAILED in got


def r10_failed_payment_called_the_tool_once_with_the_confirmed_values():
    line = at_confirm(ACC_ZERO, 500000, ok=False)
    line.say("yes")
    assert line.calls == [(ACC_ZERO, 500000)], "tool calls %r" % (line.calls,)


def r10_failed_payment_ends_the_call():
    line = at_confirm(ACC_A, 4500, ok=False)
    line.say("yes")
    assert_dead(line, "failed payment")
    assert len(line.calls) == 1


def r10_failure_after_changed_amount_uses_the_new_amount_once():
    line = at_confirm(ACC_A, 100, ok=False)
    expect(line.say("no"), [ASK_AMOUNT], "no:")
    expect(line.say("pay 200 cents"), [confirm(ACC_A, 200)], "confirm:")
    expect(line.say("yes"), [PAY, FAILED, BYE, HANGUP], "yes:")
    expect(line.say("yes"), [], "yes again:")
    assert line.calls == [(ACC_A, 200)]


# ----------------------------------------------------------------------------
# Rule 11 - silence
# ----------------------------------------------------------------------------

def r11_silence_at_account_question_repeats_twice_then_ends():
    line = Line()
    expect(line.quiet(), [ASK_ACCOUNT], "1st silence:")
    expect(line.quiet(), [ASK_ACCOUNT], "2nd silence:")
    expect(line.quiet(), END, "3rd silence:")
    assert_dead(line, "silence hangup")


def r11_silence_at_amount_question_repeats_twice_then_ends():
    line = at_amount()
    expect(line.quiet(), [ASK_AMOUNT], "1st silence:")
    expect(line.quiet(), [ASK_AMOUNT], "2nd silence:")
    expect(line.quiet(), END, "3rd silence:")
    assert line.calls == []


def r11_silence_at_confirm_repeats_the_same_confirm_then_ends():
    line = at_confirm(ACC_ZERO, 4500)
    expect(line.quiet(), [confirm(ACC_ZERO, 4500)], "1st silence:")
    expect(line.quiet(), [confirm(ACC_ZERO, 4500)], "2nd silence:")
    expect(line.quiet(), END, "3rd silence:")
    assert line.calls == [], "paid on silence"


def r11_silence_after_refused_account_repeats_only_the_question():
    line = Line()
    expect(line.say("account " + BAD_A), REFUSED, "refusal:")
    expect(line.quiet(), [ASK_ACCOUNT], "1st silence:")
    expect(line.quiet(), [ASK_ACCOUNT], "2nd silence:")
    expect(line.quiet(), END, "3rd silence:")


def r11_silence_after_refused_amount_repeats_only_the_question():
    line = at_amount()
    expect(line.say("pay 12.5 cents"), NOT_AMOUNT, "refusal:")
    expect(line.quiet(), [ASK_AMOUNT], "1st silence:")
    expect(line.quiet(), [ASK_AMOUNT], "2nd silence:")
    expect(line.quiet(), END, "3rd silence:")


def r11_unrecognised_turn_resets_the_count():
    line = Line()
    for i in range(5):
        expect(line.quiet(), [ASK_ACCOUNT], "round %d 1st silence:" % i)
        expect(line.quiet(), [ASK_ACCOUNT], "round %d 2nd silence:" % i)
        expect(line.say("hello"), [ASK_ACCOUNT], "round %d other:" % i)
    expect(line.quiet(), [ASK_ACCOUNT], "1st silence:")
    expect(line.quiet(), [ASK_ACCOUNT], "2nd silence:")
    expect(line.quiet(), END, "3rd silence:")


def r11_refused_account_resets_the_count():
    line = Line()
    line.quiet(), line.quiet()
    expect(line.say("account " + BAD_A), REFUSED, "refusal:")
    expect(line.quiet(), [ASK_ACCOUNT], "1st silence after reset:")
    expect(line.quiet(), [ASK_ACCOUNT], "2nd silence after reset:")
    expect(line.say("account " + BAD_B), REFUSED, "refusal:")
    expect(line.quiet(), [ASK_ACCOUNT], "1st silence after reset:")
    expect(line.quiet(), [ASK_ACCOUNT], "2nd silence after reset:")
    expect(line.quiet(), END, "3rd silence:")


def r11_accepted_account_resets_the_count():
    line = Line()
    line.quiet(), line.quiet()
    give_account(line)
    expect(line.quiet(), [ASK_AMOUNT], "1st silence after account:")
    expect(line.quiet(), [ASK_AMOUNT], "2nd silence after account:")
    expect(line.quiet(), END, "3rd silence:")


def r11_amounts_and_no_reset_the_count():
    line = at_amount()
    line.quiet(), line.quiet()
    expect(line.say("pay 0 cents"), NOT_AMOUNT, "refused amount:")
    expect(line.quiet(), [ASK_AMOUNT], "1st:")
    expect(line.quiet(), [ASK_AMOUNT], "2nd:")
    expect(line.say("pay 10 cents"), [confirm(ACC_A, 10)], "valid amount:")
    expect(line.quiet(), [confirm(ACC_A, 10)], "1st:")
    expect(line.quiet(), [confirm(ACC_A, 10)], "2nd:")
    expect(line.say("no"), [ASK_AMOUNT], "no:")
    expect(line.quiet(), [ASK_AMOUNT], "1st:")
    expect(line.quiet(), [ASK_AMOUNT], "2nd:")
    expect(line.quiet(), END, "3rd:")


def r11_values_at_the_wrong_moment_and_stray_yes_reset_the_count():
    line = Line()
    for text in ("pay 100 cents", "pay -1 cents", "yes", "no"):
        line.quiet(), line.quiet()
        expect(line.say(text), [ASK_ACCOUNT], "%r:" % text)
    give_account(line)
    for text in ("account " + ACC_B, "account " + BAD_B, "yes", "no"):
        line.quiet(), line.quiet()
        expect(line.say(text), [ASK_AMOUNT], "%r:" % text)
    expect(line.say("pay 5 cents"), [confirm(ACC_A, 5)], "amount:")
    for text in ("account " + ACC_B, "account " + BAD_B, "hmm"):
        line.quiet(), line.quiet()
        expect(line.say(text), [confirm(ACC_A, 5)], "%r:" % text)
    expect(line.quiet(), [confirm(ACC_A, 5)], "1st:")
    expect(line.quiet(), [confirm(ACC_A, 5)], "2nd:")
    expect(line.quiet(), END, "3rd:")
    assert line.calls == []


def r11_count_does_not_carry_across_questions_without_a_caller_turn_reset():
    # two silences, one caller turn, then only the third silence in a row ends the call
    line = at_confirm(ACC_A, 15)
    expect(line.quiet(), [confirm(ACC_A, 15)], "1st:")
    expect(line.say("make it 16 cents"), [confirm(ACC_A, 16)], "new amount:")
    expect(line.quiet(), [confirm(ACC_A, 16)], "1st after reset:")
    expect(line.quiet(), [confirm(ACC_A, 16)], "2nd after reset:")
    expect(line.quiet(), END, "3rd:")


def r11_yes_after_silences_at_confirm_pays():
    line = at_confirm(ACC_B, 4500)
    expect(line.quiet(), [confirm(ACC_B, 4500)], "1st silence:")
    expect(line.quiet(), [confirm(ACC_B, 4500)], "2nd silence:")
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes after repeated confirm:")
    assert line.calls == [(ACC_B, 4500)]


# ----------------------------------------------------------------------------
# Rule 12 - goodbye
# ----------------------------------------------------------------------------

def r12_goodbye_at_account_question():
    line = Line()
    expect(line.say("goodbye"), END, "goodbye:")
    assert line.calls == []
    assert_dead(line, "goodbye")


def r12_goodbye_at_amount_question():
    line = at_amount()
    expect(line.say("bye"), END, "bye:")
    assert line.calls == []


def r12_goodbye_at_confirm_pays_nothing():
    line = at_confirm()
    expect(line.say("stop"), END, "stop:")
    assert line.calls == []
    expect(line.say("yes"), [], "yes after goodbye:")
    assert line.calls == []


def r12_every_goodbye_wording_works():
    for word in ("goodbye", "bye", "stop", " Goodbye ", "BYE", "Stop"):
        line = at_confirm()
        expect(line.say(word), END, "%r:" % word)
        assert line.calls == []


def r12_goodbye_after_two_refused_accounts():
    line = Line()
    line.say("account " + BAD_A)
    line.say("account " + BAD_B)
    expect(line.say("goodbye"), END, "goodbye after two refusals:")


def r12_goodbye_after_two_silences_and_after_refused_amount_and_after_no():
    line = at_amount()
    line.quiet(), line.quiet()
    expect(line.say("goodbye"), END, "goodbye after two silences:")
    line = at_amount()
    line.say("pay -5 cents")
    expect(line.say("bye"), END, "bye after refused amount:")
    line = at_confirm()
    line.say("no")
    expect(line.say("stop"), END, "stop after no:")
    line = at_confirm()
    line.say("pay 0 cents")
    expect(line.say("goodbye"), END, "goodbye after cancelled confirm:")
    assert line.calls == []


# ----------------------------------------------------------------------------
# Rule 13 - hangup is last, follows bye, then nothing
# ----------------------------------------------------------------------------

def r13_nothing_after_goodbye():
    line = at_amount()
    line.say("goodbye")
    assert_dead(line, "goodbye")


def r13_nothing_after_silence_hangup():
    line = at_confirm()
    line.quiet(), line.quiet(), line.quiet()
    assert_dead(line, "silence")
    assert line.calls == []


def r13_nothing_after_three_refused_accounts():
    line = Line()
    for bad in (BAD_A, BAD_B, BAD_C):
        line.say("account " + bad)
    assert_dead(line, "three refusals")
    assert line.calls == []


def r13_nothing_after_payment():
    line = at_confirm(ACC_A, 4500)
    line.say("yes")
    assert_dead(line, "paid")
    assert line.calls == [(ACC_A, 4500)]


def r13_hangup_is_last_and_directly_follows_bye_on_every_ending():
    endings = []
    line = Line()
    endings.append(line.say("goodbye"))
    line = Line()
    line.quiet(), line.quiet()
    endings.append(line.quiet())
    line = Line()
    line.say("account " + BAD_A), line.say("account " + BAD_A)
    endings.append(line.say("account " + BAD_A))
    line = at_confirm()
    endings.append(line.say("yes"))
    line = at_confirm(ok=False)
    endings.append(line.say("yes"))
    for got in endings:
        assert got.count(HANGUP) == 1, "hangup must appear once: %r" % (got,)
        assert got[-1] == HANGUP, "hangup must be last: %r" % (got,)
        assert len(got) >= 2 and got[-2] == BYE, "hangup must directly follow bye: %r" % (got,)


def r13_no_hangup_on_turns_that_do_not_end_the_call():
    line = Line()
    turns = [line.first, line.say("hello"), line.say("account " + BAD_A), line.quiet(),
             line.say("account " + ACC_A), line.say("pay 0 cents"), line.quiet(),
             line.say("pay 10 cents"), line.say("no"), line.say("pay 11 cents"),
             line.say("account " + BAD_A), line.quiet(), line.quiet()]
    for got in turns:
        assert HANGUP not in got and BYE not in got, "unexpected end: %r" % (got,)
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")


# ----------------------------------------------------------------------------
# Rule 14 - the log
# ----------------------------------------------------------------------------

def r14_every_event_up_to_the_hangup_adds_a_log_line():
    line = Line()
    assert isinstance(line.log(), list), "call.log must be a list"
    size = len(line.log())
    assert size >= 1, "start added no log line"
    steps = [lambda: line.quiet(), lambda: line.say("hello"), lambda: line.say("account " + BAD_A),
             lambda: line.say("pay 5 cents"), lambda: line.say("my account is " + ACC_A),
             lambda: line.say("yes"), lambda: line.say("account " + ACC_B),
             lambda: line.say("pay 12.5 cents"), lambda: line.quiet(),
             lambda: line.say("pay 4500 cents"), lambda: line.say("what"), lambda: line.quiet(),
             lambda: line.say("no"), lambda: line.say("pay 4600 cents"), lambda: line.say("yes")]
    for index, step in enumerate(steps):
        step()
        now = len(line.log())
        assert now > size, "event %d added no log line" % index
        size = now
    assert all(isinstance(entry, str) for entry in line.log()), "log lines must be text"
    assert line.calls == [(ACC_A, 4600)]


def r14_hangup_events_of_every_kind_add_a_log_line():
    line = Line()
    size = len(line.log())
    line.say("goodbye")
    assert len(line.log()) > size, "goodbye added no log line"
    line = Line()
    line.quiet(), line.quiet()
    size = len(line.log())
    line.quiet()
    assert len(line.log()) > size, "third silence added no log line"
    line = Line()
    line.say("account " + BAD_A), line.say("account " + BAD_B)
    size = len(line.log())
    line.say("account " + BAD_C)
    assert len(line.log()) > size, "third refusal added no log line"
    line = at_confirm(ok=False)
    size = len(line.log())
    line.say("yes")
    assert len(line.log()) > size, "failed payment added no log line"


def r14_accepted_account_is_not_in_the_log():
    line = at_confirm(ACC_A, 4500)
    assert_log_clean(line, "accepted account, at confirm:")
    line.say("yes")
    assert line.calls == [(ACC_A, 4500)]
    assert_log_clean(line, "accepted account, after payment:")


def r14_refused_accounts_are_not_in_the_log():
    line = Line()
    line.say("my account is " + BAD_A)
    line.say("account " + ACC_A + "5")
    assert_log_clean(line, "refused accounts:")
    line.say("account " + "1234567890" * 3)
    assert_log_clean(line, "refused accounts, after hangup:")


def r14_very_long_account_is_not_in_the_log():
    line = Line()
    expect(line.say("account " + "8" * 5000), REFUSED, "long account:")
    expect(line.say("my account is " + "0" * 4995 + ACC_B), REFUSED, "long account:")
    assert_log_clean(line, "5000-digit account:")


def r14_account_given_at_the_wrong_moment_is_not_in_the_log():
    line = at_amount(ACC_A)
    line.say("my account is " + ACC_B)
    line.say("account " + BAD_C)
    line.say("pay 20 cents")
    line.say("account " + ACC_C)
    line.say("account " + "4" * 15)
    assert_log_clean(line, "account at amount question / confirm:")
    line.say("goodbye")
    assert_log_clean(line, "after goodbye:")


def r14_long_digit_strings_understood_as_amounts_are_not_in_the_log():
    line = Line()
    line.say("pay 1234567890 cents")                    # while the bot wants the account
    line.say("pay " + ACC_A + " cents")
    give_account(line, ACC_B)
    line.say("pay 123456789012 cents")
    line.say("pay " + "9" * 5000 + " cents")
    line.say("pay -1234567890 cents")
    line.say("pay 1234567890.1234567890 cents")
    line.say("pay " + "0" * 5000 + "7 cents")
    assert_log_clean(line, "amount digits:")
    line.say("change it to " + ACC_B + " cents")        # at the confirm
    assert_log_clean(line, "amount digits at confirm:")


def r14_long_digit_strings_in_other_texts_are_not_in_the_log():
    line = Line()
    for text in (ACC_A, "1234567890", "call me on 0612345678901 please", "ref" + ACC_B + "x",
                 "account" + ACC_A, "5" * 5000, "my card is 4111111111111111",
                 "pay " + ACC_A, ACC_A + " cents please"):
        assert nlu.understand(text)[0] == "other"
        expect(line.say(text), [ASK_ACCOUNT], "other text:")
    give_account(line)
    line.say("it is " + ACC_A + " I said")
    line.say("pay 10 cents")
    line.say("so " + ACC_A + " right")
    assert_log_clean(line, "digits in unrecognised text:")


def r14_log_stays_clean_over_a_whole_mixed_call():
    line = Line(ok=False)
    line.say("account " + BAD_A)
    line.quiet()
    line.say("account " + ACC_ZERO)
    line.say("account " + ACC_ZERO)
    line.say("pay 500000 cents")
    line.quiet()
    line.say("0000000098")
    line.say("no")
    line.say("pay 499999 cents")
    expect(line.say("yes"), [PAY, FAILED, BYE, HANGUP], "yes:")
    line.say("account " + ACC_A)
    line.say("1234567890123")
    assert_log_clean(line, "mixed call:")
    assert line.calls == [(ACC_ZERO, 499999)]


# ----------------------------------------------------------------------------
# Rule 15 - turns that answer nothing
# ----------------------------------------------------------------------------

def r15_unrecognised_text_gets_the_question_again():
    line = Line()
    for text in ("hello", "", "   ", "what do you mean"):
        expect(line.say(text), [ASK_ACCOUNT], "%r at account question:" % text)
    give_account(line)
    for text in ("hello", "", "I do not know"):
        expect(line.say(text), [ASK_AMOUNT], "%r at amount question:" % text)
    expect(line.say("pay 45 cents"), [confirm(ACC_A, 45)], "amount:")
    for text in ("hello", "", "maybe"):
        expect(line.say(text), [confirm(ACC_A, 45)], "%r at confirm:" % text)
    assert line.calls == []


def r15_near_miss_texts_are_unrecognised_not_refused():
    line = Line()
    for text in ("account" + BAD_A, BAD_A, "+5 cents", "4500", "my account " + ACC_A):
        assert nlu.understand(text)[0] == "other"
        expect(line.say(text), [ASK_ACCOUNT], "%r at account question:" % text)
    give_account(line)
    for text in ("+5 cents", "4500", "45,00 cents", ".5 cents", "pay 5 cent", "5. cents",
                 "pay - 5 cents", "pay 1e3 cents"):
        assert nlu.understand(text)[0] == "other"
        expect(line.say(text), [ASK_AMOUNT], "%r at amount question:" % text)
    assert line.calls == []


def r15_yes_or_no_at_the_account_question_gets_ask_account():
    line = Line()
    for word in ("yes", "no", "correct", "wrong", "yes please", "no thanks"):
        expect(line.say(word), [ASK_ACCOUNT], "%r at account question:" % word)
    assert line.calls == []


def r15_yes_or_no_at_the_amount_question_gets_ask_amount():
    line = at_amount()
    for word in ("yes", "no", "that is right", "wrong", "no thanks"):
        expect(line.say(word), [ASK_AMOUNT], "%r at amount question:" % word)
    assert line.calls == []


def r15_valid_amount_while_the_bot_wants_the_account_is_not_remembered():
    line = Line()
    expect(line.say("pay 4500 cents"), [ASK_ACCOUNT], "early amount:")
    give_account(line)                       # asserts there is no confirm on this turn
    expect(line.say("yes"), [ASK_AMOUNT], "yes with no amount given at the right time:")
    expect(line.quiet(), [ASK_AMOUNT], "silence:")
    assert line.calls == []
    expect(line.say("pay 4600 cents"), [confirm(ACC_A, 4600)], "amount at the right time:")


def r15_invalid_amount_while_the_bot_wants_the_account_gets_only_the_question():
    line = Line()
    for text in ("pay 0 cents", "pay -5 cents", "pay 12.5 cents", "pay 500001 cents",
                 "pay " + "9" * 5000 + " cents", "pay " + "0" * 5000 + "7 cents"):
        expect(line.say(text), [ASK_ACCOUNT], "amount %r at account question:" % text[:30])
    assert line.calls == []


def r15_valid_account_while_the_bot_wants_an_amount_is_not_taken():
    line = at_amount(ACC_A)
    expect(line.say("my account is " + ACC_B), [ASK_AMOUNT], "second account:")
    expect(line.say("pay 700 cents"), [confirm(ACC_A, 700)], "confirm keeps first account:")
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")
    assert line.calls == [(ACC_A, 700)], "tool calls %r" % (line.calls,)


def r15_wrong_accounts_while_the_bot_wants_an_amount_are_not_refusals():
    line = at_amount(ACC_A)
    for bad in (BAD_A, BAD_B, BAD_C, ACC_A[:9], "6" * 5000, BAD_A):
        expect(line.say("account " + bad), [ASK_AMOUNT], "wrong account at amount question:")
    expect(line.say("pay 700 cents"), [confirm(ACC_A, 700)], "still alive, first account kept:")


def r15_refusals_before_the_account_do_not_add_to_wrong_accounts_after_it():
    line = Line()
    expect(line.say("account " + BAD_A), REFUSED, "1st refusal:")
    expect(line.say("account " + BAD_B), REFUSED, "2nd refusal:")
    give_account(line, ACC_C)
    expect(line.say("account " + BAD_A), [ASK_AMOUNT], "wrong account at amount question:")
    expect(line.say("account " + BAD_B), [ASK_AMOUNT], "wrong account at amount question:")
    expect(line.say("pay 3 cents"), [confirm(ACC_C, 3)], "confirm:")
    expect(line.say("account " + BAD_C), [confirm(ACC_C, 3)], "wrong account at confirm:")


def r15_account_at_the_confirm_gets_the_same_confirm():
    line = at_confirm(ACC_A, 4500)
    expect(line.say("my account is " + ACC_B), [confirm(ACC_A, 4500)], "valid account at confirm:")
    expect(line.say("account " + BAD_B), [confirm(ACC_A, 4500)], "wrong account at confirm:")
    expect(line.say("account " + "3" * 5000), [confirm(ACC_A, 4500)], "long account at confirm:")
    assert line.calls == []


def r15_wrong_accounts_at_the_confirm_are_not_refusals():
    line = at_confirm(ACC_B, 88)
    for bad in (BAD_A, BAD_B, BAD_C, BAD_A, BAD_B):
        expect(line.say("account " + bad), [confirm(ACC_B, 88)], "wrong account at confirm:")
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes:")
    assert line.calls == [(ACC_B, 88)]


def r15_yes_after_a_confirm_said_again_pays_the_original_account():
    line = at_confirm(ACC_A, 4500)
    expect(line.say("my account is " + ACC_B), [confirm(ACC_A, 4500)], "confirm said again:")
    expect(line.say("yes"), [PAY, PAID, BYE, HANGUP], "yes after confirm said again:")
    assert line.calls == [(ACC_A, 4500)], "tool calls %r" % (line.calls,)


def r15_yes_after_unrecognised_text_at_the_confirm_pays():
    line = at_confirm(ACC_C, 250)
    expect(line.say("sorry what"), [confirm(ACC_C, 250)], "confirm said again:")
    expect(line.say("say that again"), [confirm(ACC_C, 250)], "confirm said again:")
    expect(line.say("correct"), [PAY, PAID, BYE, HANGUP], "yes after confirm said again:")
    assert line.calls == [(ACC_C, 250)]


def r15_no_after_a_confirm_said_again_still_cancels():
    line = at_confirm(ACC_A, 4500)
    expect(line.say("account " + ACC_B), [confirm(ACC_A, 4500)], "confirm said again:")
    expect(line.say("no"), [ASK_AMOUNT], "no:")
    expect(line.say("yes"), [ASK_AMOUNT], "yes after no:")
    assert line.calls == []


# ----------------------------------------------------------------------------
# Randomized long calls against the reference model (every turn compared)
# ----------------------------------------------------------------------------
#               valid_acc bad_acc valid_amt bad_amt yes no other goodbye silence

def r15_random_calls_match_reference_model_balanced():
    run_random(1503, [3, 3, 4, 3, 3, 2, 4, 0.3, 3], calls=150, turns=45)


def r04_random_calls_match_reference_model_account_heavy():
    run_random(404, [2, 7, 2, 1, 1, 1, 3, 0.1, 4], calls=150, turns=40)


def r11_random_calls_match_reference_model_silence_heavy():
    run_random(1111, [3, 2, 4, 2, 2, 2, 3, 0.1, 9], calls=150, turns=40)


def r08_random_calls_match_reference_model_amount_heavy():
    run_random(808, [3, 1, 8, 5, 1, 3, 3, 0.1, 2], calls=150, turns=50)


def r09_random_calls_match_reference_model_yes_heavy():
    run_random(909, [4, 1, 4, 2, 6, 2, 2, 0.5, 2], calls=200, turns=30)


def r14_random_long_calls_without_yes_or_goodbye_keep_the_log_clean():
    run_random(1414, [3, 2, 4, 3, 0, 3, 5, 0, 1.5], calls=40, turns=150)
