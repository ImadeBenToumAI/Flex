"""Independent black-box tests of bot.Call, written from README.md and nlu.py only.

Test names are rNN_<what>, NN = the README rule mainly tested. r00 is used for the
unnumbered contract in the README preamble (shape of actions, call.log growth).

Readings asserted (points that needed interpretation)
 1. An accepted account is answered by exactly [ask_amount]. The README never says what
    the bot answers to a valid account; only r02_accepted_account_is_answered_by_ask_amount
    asserts the reply itself. (The silence tests while the bot wants an amount rely on
    ask_amount being "the last question" there, which rule 15 names as that state's question.)
 2. Responses are exactly the listed actions and nothing more: e.g. a valid amount gives
    exactly [confirm], a no gives exactly [ask_amount], a silence gives exactly the one
    question action, rule 15 turns give exactly the one question ("and nothing else").
 3. On the paying yes the list is exactly [pay, paid, bye, hangup] (or [pay, failed, bye,
    hangup]): the pay action comes first because it is "right after the bot has called the
    tool" and paid/failed depend on what the tool returned.
 4. A confirm repeated because of a silence (rule 11) is still a confirm: a yes that
    directly follows it pays. Likewise the "last question" at the confirm is the confirm
    itself, with the same account_end and amount.
 5. After a refused amount at the confirm (rule 8) the account is kept: the next valid
    amount gives a confirm for the same account. (Rule 8 says the bot "wants an amount
    again", not an account.)
 6. A wrong-moment amount (valid or not) and a yes/no/unrecognised text while the bot wants
    the account are "any other caller turn" for rule 4: they break the row of refusals.
 7. Any text that nlu understands as an account and that is not a valid number is a
    refused account while the bot wants the account, whatever its length (1, 8, 9, 11,
    20 digits): bad_account, ask_account, counted for rule 4.
 8. Refused amounts have no limit: any number of them in a row never hangs up (rule 4 is
    about account numbers only).
 9. Rule 14 is checked on every line of call.log at every moment, including after the
    tool call and after hang-up, and for digit runs heard as an amount or as nothing
    ("pay 00000000007 cents", a bare 10-digit text).
10. "Every event adds one or more lines" is asserted as: len(call.log) strictly grows on
    every event up to and including the event that hangs up, and every line is a str.
11. In confirm, account_end is a 4-character str (leading zeros kept) and amount an int;
    the tool receives the 10-digit str and an int.
12. "Any caller event resets the count" (rule 11) includes rule-15 turns and refused values.

Ambiguities found (NOT asserted)
 a. What the bot answers to an accepted account (see reading 1 - asserted in one test only).
 b. Whether call.log keeps growing after hang-up ("up to and including the event that
    hangs up" can be read either way). Only the 10-digit rule is checked after hang-up.
 c. Whether an account number written with spaces ("12 34 56 78 90") may appear spaced in
    a log line: rule 14 only defines "10 or more digits in a row".
 d. What a log line contains at all (format, one or several lines per event, newlines).
 e. A tool that raises, returns None, or returns something other than the two dicts.
 f. A second start event, a caller/silence event before start, call.log before start.
 g. Whether the third silence in a row, or a goodbye, falling on a pending confirm has any
    other effect than bye, hangup (asserted: nothing is paid).
 h. Whether silences are counted across a rule-4 row in any other way than rule 11 says
    (asserted only: refusal rows survive silences, and three silences in a row hang up).
 i. Whether the amount of a cancelled confirm (rule 7 no / rule 8 refused amount) could
    ever be paid later without a new amount: every path the README gives needs a new
    amount first, so only "yes pays nothing there" is asserted.
 j. Whether "at any time before the payment" (rule 8) lets an amount be taken before the
    account: rule 15 says no (asserted per rule 15, the more specific text).
 k. Whether {"pay": True} must be adjacent to paid/failed when the list has other content;
    asserted only through the exact four-action lists of reading 3.
 l. Events after hang-up other than caller/silence (a late start) - not sent.
"""
import random
import re

import nlu
from bot import Call


# ----------------------------------------------------------------------------- helpers

def S(key):
    return {"say": key}


HANG = {"hangup": True}
PAY = {"pay": True}
BYE = [S("bye"), HANG]
TEN_DIGITS = re.compile(r"[0-9]{10,}")
SAY_KEYS = {"greet", "ask_account", "ask_amount", "bad_account", "bad_amount",
            "paid", "failed", "bye"}


def check(body):
    return "%02d" % (98 - int(body) % 97)


def acct(body):
    """Valid account from its first eight digits (rule 2)."""
    return body + check(body)


def valid_account(rng):
    return acct("%08d" % rng.randrange(10 ** 8))


def invalid_account(rng):
    """Digits heard as an account that rule 2 refuses."""
    body = "%08d" % rng.randrange(10 ** 8)
    good = check(body)
    kind = rng.randrange(6)
    if kind == 0:                                   # wrong check digits
        bad = "%02d" % ((int(good) + rng.randrange(1, 100)) % 100)
        return body + bad
    if kind == 1:                                   # too long, first ten valid
        return body + good + str(rng.randrange(10))
    if kind == 2:                                   # too short
        return (body + good)[:9]
    if kind == 3:                                   # too long, last ten valid
        return str(rng.randrange(10)) + body + good
    if kind == 4:                                   # short random
        return "".join(rng.choice("0123456789") for _ in range(rng.randrange(1, 9)))
    digits = "%010d" % rng.randrange(10 ** 10)      # any ten digits that are not valid
    if digits[8:] == check(digits[:8]):
        digits = digits[:9] + str((int(digits[9]) + 1) % 10)
    return digits


def acc_text(digits, rng=None):
    text = ("account " if rng is not None and rng.random() < 0.5 else "my account is ") + digits
    if nlu.understand(text) != ("account", digits.replace(" ", "")):
        raise ValueError("test author error: %r is not an account for nlu" % text)
    return text


def amt_text(number, rng=None):
    lead = rng.choice(["pay ", "", "make it ", "change it to "]) if rng is not None else "pay "
    text = "%s%s cents" % (lead, number)
    if nlu.understand(text) != ("amount", str(number)):
        raise ValueError("test author error: %r is not an amount for nlu" % text)
    return text


def other_text(text):
    if nlu.understand(text) != ("other", None):
        raise ValueError("test author error: %r is not 'other' for nlu" % text)
    return text


def intent_text(text, intent):
    if nlu.understand(text) != (intent, None):
        raise ValueError("test author error: %r is not %r for nlu" % (text, intent))
    return text


OTHERS = ["hello", "what", "maybe", "i want to pay my bill", "yes yes", "cents",
          "account", "pay cents", "no way", "+5 cents", "5. cents", "twelve cents"]


def valid_amount_text(rng):
    n = rng.choice([1, 2, 99, 100, 4500, 499999, 500000, rng.randrange(1, 500001),
                    rng.randrange(1, 500001)])
    return "0" * rng.choice([0, 0, 0, 1, 2]) + str(n), n


def invalid_amount_text(rng):
    kind = rng.randrange(6)
    if kind == 0:
        return "0" * rng.randrange(1, 4)
    if kind == 1:
        return str(rng.randrange(500001, 10 ** 7))
    if kind == 2:
        return "-" + str(rng.randrange(0, 600000))
    if kind == 3:
        return "%d.%d" % (rng.randrange(0, 5000), rng.randrange(0, 100))
    if kind == 4:
        return "%d.00" % rng.randrange(1, 5000)
    return "500001"


class Tool:
    """Payment tool that records its calls. No assertions."""

    def __init__(self, ok=True):
        self.ok = ok
        self.calls = []

    def __call__(self, account, amount):
        self.calls.append((account, amount))
        return {"ok": self.ok}


class Session:
    """Shared driver: sends events, never asserts, never raises."""

    def __init__(self, ok=True):
        self.tool = Tool(ok)
        self.trace = []
        try:
            self.call = Call(self.tool)
        except Exception as exc:                    # reported by the tests' own asserts
            self.call = None
            self.broken = repr(exc)

    def event(self, ev):
        try:
            out = self.call.handle(ev)
        except Exception as exc:
            out = [{"crashed": repr(exc)}]
        if not isinstance(out, list):
            out = [{"not_a_list": repr(out)}]
        self.trace.append((ev, out))
        return out

    def start(self):
        return self.event({"type": "start"})

    def say(self, text):
        return self.event({"type": "caller", "text": text})

    def silence(self):
        return self.event({"type": "silence"})

    def log(self):
        try:
            got = self.call.log
        except Exception as exc:
            return ["<no log: %r>" % (exc,)]
        if not isinstance(got, list):
            return ["<log is not a list: %r>" % (got,)]
        return list(got)

    @property
    def calls(self):
        return list(self.tool.calls)


def at_account(ok=True):
    s = Session(ok)
    s.start()
    return s


def at_amount(account, ok=True):
    s = at_account(ok)
    s.say(acc_text(account))
    return s


def at_confirm(account, amount, ok=True):
    s = at_amount(account, ok)
    s.say(amt_text(amount))
    return s


def confirm(account, amount):
    return {"say": "confirm", "account_end": account[-4:], "amount": amount}


def says(actions):
    return [a.get("say") for a in actions if isinstance(a, dict) and "say" in a]


def has(actions, action):
    return any(a == action for a in actions)


def eq(got, want, what):
    if got != want:
        raise AssertionError("%s: expected %r, got %r" % (what, want, got))


def ok(cond, what, got=None):
    if not cond:
        raise AssertionError("%s; got %r" % (what, got))


def log_clean(s, what):
    for line in s.log():
        ok(isinstance(line, str), "%s: every log line is text" % what, line)
        ok(not TEN_DIGITS.search(line), "%s: expected no log line with 10+ digits in a row" % what, line)


def walk(seed, steps=30, ok_tool=True):
    """Free-form random call. Driver only: returns the session and what was sent."""
    rng = random.Random(seed)
    a, b = valid_account(rng), valid_account(rng)
    s = Session(ok_tool)
    sent = []
    log_sizes = [len(s.log())]
    s.start()
    log_sizes.append(len(s.log()))
    for _ in range(steps):
        r = rng.random()
        if r < 0.17:
            kind, text = "account_ok", acc_text(rng.choice([a, a, b]), rng)
        elif r < 0.27:
            kind, text = "account_bad", acc_text(invalid_account(rng), rng)
        elif r < 0.47:
            kind, text = "amount_ok", amt_text(valid_amount_text(rng)[0], rng)
        elif r < 0.55:
            kind, text = "amount_bad", amt_text(invalid_amount_text(rng), rng)
        elif r < 0.72:
            kind, text = "yes", rng.choice(["yes", "yes please", "correct", "that is right"])
        elif r < 0.79:
            kind, text = "no", rng.choice(["no", "no thanks", "wrong"])
        elif r < 0.87:
            kind, text = "other", other_text(rng.choice(OTHERS + ["1234567890", "00000000000000"]))
        elif r < 0.97:
            kind, text = "silence", None
        else:
            kind, text = "goodbye", rng.choice(["goodbye", "bye", "stop"])
        out = s.silence() if kind == "silence" else s.say(text)
        sent.append((kind, text, out, len(s.calls)))
        log_sizes.append(len(s.log()))
    return s, sent, log_sizes, (a, b)


def hang_index(s):
    for i, (_, out) in enumerate(s.trace):
        if has(out, HANG):
            return i
    return None


SEEDS = range(120)


# ----------------------------------------------------------------------------- r00 contract

def r00_actions_have_only_the_documented_shapes():
    for seed in SEEDS:
        s, _, _, _ = walk(seed)
        for ev, out in s.trace:
            for a in out:
                good = (a == HANG or a == PAY
                        or (isinstance(a, dict) and set(a) == {"say"} and a["say"] in SAY_KEYS)
                        or (isinstance(a, dict) and set(a) == {"say", "account_end", "amount"}
                            and a["say"] == "confirm"))
                ok(good, "seed %d event %r: expected only documented actions" % (seed, ev), a)


def r00_log_is_a_list_of_text_lines():
    s = at_confirm(acct("12345678"), 4500)
    s.say("yes")
    try:
        raw = s.call.log
    except Exception as exc:
        raise AssertionError("expected call.log to exist, got %r" % (exc,))
    ok(isinstance(raw, list), "expected call.log to be a list", type(raw))
    ok(len(raw) > 0, "expected lines in call.log after a full call", raw)
    for line in raw:
        ok(isinstance(line, str), "expected every log line to be text", line)


def r00_log_grows_on_every_event_of_a_paid_call():
    s = Session()
    sizes = [len(s.log())]
    for step in ["start", acc_text("123"), None, other_text("hello"), acc_text(acct("12345678")),
                 amt_text("-5"), amt_text(4500), "no", amt_text(700), None, "yes"]:
        if step == "start":
            s.start()
        elif step is None:
            s.silence()
        else:
            s.say(step)
        sizes.append(len(s.log()))
    for i in range(1, len(sizes)):
        ok(sizes[i] > sizes[i - 1], "event %d: expected the log to grow (sizes %r)" % (i, sizes), sizes[i])


def r00_log_grows_on_every_event_until_hangup_random():
    for seed in SEEDS:
        s, _, sizes, _ = walk(seed)
        h = hang_index(s)
        last = len(s.trace) if h is None else h + 1
        for i in range(1, last + 1):
            ok(sizes[i] > sizes[i - 1],
               "seed %d event %d %r: expected the log to grow" % (seed, i, s.trace[i - 1][0]), sizes[:last + 1])


# ----------------------------------------------------------------------------- r01

def r01_start_greets_then_asks_account():
    s = Session()
    eq(s.start(), [S("greet"), S("ask_account")], "start")


# ----------------------------------------------------------------------------- r02

def r02_hand_computed_accounts_are_accepted():
    for account in ["0000000098", "0000000197", "0000009602", "0000009798", "1234567895"]:
        s = at_account()
        out = s.say(acc_text(account))
        ok("bad_account" not in says(out) and not has(out, HANG),
           "account %s: expected it accepted" % account, out)
        eq(s.say(amt_text(4500)), [confirm(account, 4500)], "amount after account %s" % account)


def r02_accepted_account_is_answered_by_ask_amount():
    s = at_account()
    eq(s.say(acc_text(acct("12345678"))), [S("ask_amount")], "valid account")


def r02_random_valid_accounts_are_accepted():
    rng = random.Random(201)
    for _ in range(60):
        account = valid_account(rng)
        s = at_account()
        out = s.say(acc_text(account, rng))
        ok("bad_account" not in says(out), "valid account %s: expected no bad_account" % account, out)
        eq(s.say(amt_text(1234)), [confirm(account, 1234)], "amount after valid account %s" % account)


def r02_wrong_check_digits_are_refused():
    rng = random.Random(202)
    for _ in range(60):
        body = "%08d" % rng.randrange(10 ** 8)
        bad = "%02d" % ((int(check(body)) + rng.randrange(1, 100)) % 100)
        s = at_account()
        eq(s.say(acc_text(body + bad)), [S("bad_account"), S("ask_account")], "account %s" % (body + bad))


def r02_remainder_without_98_minus_is_refused():
    rng = random.Random(203)
    done = 0
    while done < 30:
        body = "%08d" % rng.randrange(10 ** 8)
        plain = "%02d" % (int(body) % 97)
        if plain == check(body):
            continue
        done += 1
        s = at_account()
        eq(s.say(acc_text(body + plain)), [S("bad_account"), S("ask_account")], "account %s" % (body + plain))


def r02_check_written_on_one_digit_is_refused():
    # 00000096 -> 98 - 96 = 2, must be written "02"; "000000962" has nine digits
    for body in ["00000096", "00000095", "00000090"]:
        account = body + str(98 - int(body) % 97)
        s = at_account()
        eq(s.say(acc_text(account)), [S("bad_account"), S("ask_account")], "9-digit account %s" % account)


def r02_wrong_lengths_are_refused():
    good = acct("12345678")
    for account in [good[:9], good + "0", good + good[-1], "9" + good, good[:8], "7", good + good]:
        s = at_account()
        eq(s.say(acc_text(account)), [S("bad_account"), S("ask_account")],
           "account of %d digits %s" % (len(account), account))


def r02_account_heard_with_spaces_is_accepted():
    account = acct("12345678")
    spaced = " ".join(account[i:i + 2] for i in range(0, 10, 2))
    s = at_account()
    out = s.say(acc_text(spaced))
    ok("bad_account" not in says(out), "spaced valid account: expected it accepted", out)
    eq(s.say(amt_text(4500)), [confirm(account, 4500)], "amount after spaced account")


def r02_refused_account_is_not_taken():
    s = at_account()
    s.say(acc_text("1234567800"))
    eq(s.say(amt_text(4500)), [S("ask_account")], "amount after a refused account")
    eq(s.calls, [], "tool calls")


# ----------------------------------------------------------------------------- r03

def r03_smallest_and_largest_amounts_are_accepted():
    account = acct("12345678")
    for n in (1, 2, 499999, 500000):
        s = at_amount(account)
        eq(s.say(amt_text(n)), [confirm(account, n)], "amount %d" % n)


def r03_leading_zeros_are_allowed():
    account = acct("12345678")
    for text, n in [("007", 7), ("0500000", 500000), ("01", 1), ("000450", 450)]:
        s = at_amount(account)
        eq(s.say(amt_text(text)), [confirm(account, n)], "amount %r" % text)


def r03_zero_is_refused():
    for text in ["0", "00", "000"]:
        s = at_amount(acct("12345678"))
        eq(s.say(amt_text(text)), [S("bad_amount"), S("ask_amount")], "amount %r" % text)


def r03_above_the_maximum_is_refused():
    for text in ["500001", "0500001", "999999", "5000000", "123456789012345678901234567890"]:
        s = at_amount(acct("12345678"))
        eq(s.say(amt_text(text)), [S("bad_amount"), S("ask_amount")], "amount %r" % text)


def r03_a_sign_is_refused():
    for text in ["-5", "-1", "-0", "-4500", "-500000"]:
        s = at_amount(acct("12345678"))
        eq(s.say(amt_text(text)), [S("bad_amount"), S("ask_amount")], "amount %r" % text)


def r03_a_decimal_point_is_refused():
    for text in ["12.5", "45.00", "0.5", "1.0", "500000.0", "007.0", "-1.5"]:
        s = at_amount(acct("12345678"))
        eq(s.say(amt_text(text)), [S("bad_amount"), S("ask_amount")], "amount %r" % text)


def r03_random_valid_amounts_are_confirmed():
    rng = random.Random(301)
    account = acct("87654321")
    for _ in range(80):
        text, n = valid_amount_text(rng)
        s = at_amount(account)
        eq(s.say(amt_text(text, rng)), [confirm(account, n)], "amount %r" % text)


def r03_random_invalid_amounts_are_refused():
    rng = random.Random(302)
    for _ in range(80):
        text = invalid_amount_text(rng)
        s = at_amount(acct("87654321"))
        eq(s.say(amt_text(text, rng)), [S("bad_amount"), S("ask_amount")], "amount %r" % text)
        eq(s.calls, [], "tool calls after refused amount %r" % text)


def r03_refused_amounts_in_a_row_never_hang_up():
    s = at_amount(acct("12345678"))
    for i, text in enumerate(["0", "-5", "12.5", "500001", "45.00", "000"]):
        eq(s.say(amt_text(text)), [S("bad_amount"), S("ask_amount")], "refused amount number %d (%r)" % (i + 1, text))


# ----------------------------------------------------------------------------- r04

def r04_third_refusal_in_a_row_is_bye_hangup_only():
    s = at_account()
    s.say(acc_text("123"))
    s.say(acc_text("1234567800"))
    eq(s.say(acc_text("12345678951")), BYE, "third refusal in a row")
    eq(s.calls, [], "tool calls")


def r04_silence_between_refusals_does_not_break_the_row():
    s = at_account()
    s.say(acc_text("123"))
    s.silence()
    s.say(acc_text("124"))
    s.silence()
    eq(s.say(acc_text("125")), BYE, "third refusal, silences in between")


def r04_unrecognised_turn_breaks_the_row():
    s = at_account()
    s.say(acc_text("123"))
    s.say(acc_text("124"))
    s.say(other_text("hello"))
    eq(s.say(acc_text("125")), [S("bad_account"), S("ask_account")], "refusal after the row was broken")


def r04_amount_at_the_account_question_breaks_the_row_and_is_not_a_refusal():
    for number in ("4500", "-5", "12.5", "0"):
        s = at_account()
        s.say(acc_text("123"))
        s.say(acc_text("124"))
        eq(s.say(amt_text(number)), [S("ask_account")], "amount %r while the bot wants the account" % number)
        eq(s.say(acc_text("125")), [S("bad_account"), S("ask_account")],
           "refusal after amount %r broke the row" % number)


def r04_row_starts_again_after_a_break():
    s = at_account()
    s.say(acc_text("123"))
    s.say(acc_text("124"))
    s.say(other_text("what"))
    eq(s.say(acc_text("125")), [S("bad_account"), S("ask_account")], "first refusal of the new row")
    eq(s.say(acc_text("126")), [S("bad_account"), S("ask_account")], "second refusal of the new row")
    eq(s.say(acc_text("127")), BYE, "third refusal of the new row")


def r04_every_kind_of_refused_account_counts():
    good = acct("12345678")
    s = at_account()
    s.say(acc_text(good[:9]))                       # nine digits
    s.say(acc_text(good + "0"))                     # eleven digits
    wrong = good[:8] + "%02d" % ((int(good[8:]) + 1) % 100)
    eq(s.say(acc_text(wrong)), BYE, "third refusal (short, long, wrong check)")


def r04_valid_account_after_two_refusals_is_accepted():
    account = acct("12345678")
    s = at_account()
    s.say(acc_text("123"))
    s.say(acc_text("124"))
    out = s.say(acc_text(account))
    ok(not has(out, HANG) and "bad_account" not in says(out),
       "valid account after two refusals: expected it accepted", out)
    eq(s.say(amt_text(10)), [confirm(account, 10)], "amount after it")


def r04_random_refusals_silences_and_other_turns():
    for seed in range(150):
        rng = random.Random(4000 + seed)
        s = at_account()
        row = sil = 0
        for step in range(25):
            r = rng.random()
            if r < 0.5:
                sil, row = 0, row + 1
                want = BYE if row == 3 else [S("bad_account"), S("ask_account")]
                got, what = s.say(acc_text(invalid_account(rng), rng)), "refused account"
            elif r < 0.8:
                sil += 1
                want = BYE if sil == 3 else [S("ask_account")]
                got, what = s.silence(), "silence"
            else:
                row = sil = 0
                want = [S("ask_account")]
                text = rng.choice([other_text(rng.choice(OTHERS)), "yes", "no",
                                   amt_text(valid_amount_text(rng)[0]), amt_text(invalid_amount_text(rng))])
                got, what = s.say(text), "turn %r" % text
            eq(got, want, "seed %d step %d %s (refusals in a row %d, silences in a row %d)"
               % (seed, step, what, row, sil))
            if want == BYE:
                break
        eq(s.calls, [], "seed %d tool calls" % seed)


# ----------------------------------------------------------------------------- r05

def r05_confirm_has_last_four_digits_and_amount():
    account = acct("12345678")
    s = at_amount(account)
    eq(s.say(amt_text(4500)), [{"say": "confirm", "account_end": account[-4:], "amount": 4500}], "valid amount")


def r05_account_end_keeps_leading_zeros_as_text():
    for account in ["0000000098", "0000009602", acct("12340000"), acct("99990001")]:
        s = at_amount(account)
        out = s.say(amt_text(42))
        eq(out, [{"say": "confirm", "account_end": account[-4:], "amount": 42}], "confirm for %s" % account)
        ok(isinstance(out[0]["account_end"], str) and len(out[0]["account_end"]) == 4,
           "expected account_end as a 4-character text", out[0]["account_end"])
        ok(type(out[0]["amount"]) is int, "expected confirm amount as an int", out[0]["amount"])


def r05_random_accounts_and_amounts_in_confirm():
    rng = random.Random(501)
    for _ in range(80):
        account = valid_account(rng)
        text, n = valid_amount_text(rng)
        s = at_account()
        s.say(acc_text(account, rng))
        eq(s.say(amt_text(text, rng)), [confirm(account, n)], "confirm for %s / %r" % (account, text))
        eq(s.calls, [], "tool calls at the confirm")


# ----------------------------------------------------------------------------- r06

def r06_yes_at_the_confirm_pays_that_account_and_amount():
    account = acct("12345678")
    s = at_confirm(account, 4500)
    s.say("yes")
    eq(s.calls, [(account, 4500)], "tool calls")


def r06_yes_at_the_confirm_gives_pay_paid_bye_hangup():
    s = at_confirm(acct("12345678"), 4500)
    eq(s.say("yes"), [PAY, S("paid"), S("bye"), HANG], "yes at the confirm")


def r06_tool_is_not_called_before_the_yes():
    s = Session()
    s.start()
    eq(s.calls, [], "tool calls after start")
    s.say(acc_text(acct("12345678")))
    eq(s.calls, [], "tool calls after the account")
    out = s.say(amt_text(4500))
    eq(s.calls, [], "tool calls after the amount")
    ok(not has(out, PAY), "expected no pay action at the confirm", out)


def r06_tool_gets_ten_digit_text_and_whole_number():
    account = "0000009602"
    s = at_confirm(account, "007")
    s.say("yes")
    eq(s.calls, [(account, 7)], "tool calls")
    got_account, got_amount = s.calls[0]
    ok(type(got_account) is str, "expected the account as text", got_account)
    ok(type(got_amount) is int, "expected the amount as int", got_amount)


def r06_every_yes_wording_pays():
    account = acct("12345678")
    for word in ["yes", "yes please", "correct", "that is right", " YES ", "Correct"]:
        s = at_confirm(account, 99)
        eq(says(s.say(intent_text(word, "yes"))), ["paid", "bye"], "says for %r at the confirm" % word)
        eq(s.calls, [(account, 99)], "tool calls for %r" % word)


def r06_other_account_at_the_confirm_does_not_change_the_payment():
    a, b = acct("12345678"), acct("87650000")
    s = at_confirm(a, 4500)
    s.say(acc_text(b))
    s.say("yes")
    eq(s.calls, [(a, 4500)], "tool calls (account given first is the only one taken)")


def r06_random_calls_pay_only_what_the_last_confirm_said():
    paid = 0
    for seed in SEEDS:
        s, sent, _, (a, b) = walk(seed)
        if not s.calls:
            continue
        paid += 1
        first_valid = next(t for k, t, _, _ in sent if k == "account_ok")
        account = nlu.understand(first_valid)[1]
        i = next(n for n, x in enumerate(sent) if x[3] > 0)
        eq(sent[i][0], "yes", "seed %d: kind of the turn that called the tool" % seed)
        before = s.trace[i][1]                     # trace has start at index 0
        confirms = [x for x in before if isinstance(x, dict) and x.get("say") == "confirm"]
        ok(len(confirms) == 1, "seed %d: expected the turn before the paying yes to say one confirm" % seed, before)
        eq(s.calls[0], (account, confirms[0].get("amount")), "seed %d: tool arguments" % seed)
        eq(confirms[0].get("account_end"), account[-4:], "seed %d: account_end of the answered confirm" % seed)
    ok(paid >= 20, "test author check: expected many random calls to reach a payment", paid)


def r06_random_calls_pay_action_matches_tool_calls():
    for seed in SEEDS:
        s, _, _, _ = walk(seed, ok_tool=(seed % 3 != 0))
        for n, (ev, out) in enumerate(s.trace):
            before = sum(1 for _, o in s.trace[:n] for x in o if x == PAY)
            if has(out, PAY):
                eq(before, 0, "seed %d: pay actions before event %d" % (seed, n))
        total = sum(1 for _, o in s.trace for x in o if x == PAY)
        eq(total, len(s.calls), "seed %d: number of pay actions vs tool calls" % seed)


# ----------------------------------------------------------------------------- r07

def r07_no_at_the_confirm_asks_the_amount_and_pays_nothing():
    s = at_confirm(acct("12345678"), 4500)
    eq(s.say("no"), [S("ask_amount")], "no at the confirm")
    eq(s.calls, [], "tool calls")


def r07_no_keeps_the_account():
    account = acct("12345678")
    s = at_confirm(account, 4500)
    s.say("no")
    eq(s.say(amt_text(600)), [confirm(account, 600)], "new amount after a no")
    s.say("yes")
    eq(s.calls, [(account, 600)], "tool calls")


def r07_yes_after_a_no_pays_nothing():
    s = at_confirm(acct("12345678"), 4500)
    s.say("no")
    eq(s.say("yes"), [S("ask_amount")], "yes right after a no")
    eq(s.calls, [], "tool calls")


def r07_every_no_wording_works():
    for word in ["no", "no thanks", "wrong", " No "]:
        s = at_confirm(acct("12345678"), 4500)
        eq(s.say(intent_text(word, "no")), [S("ask_amount")], "%r at the confirm" % word)
        eq(s.calls, [], "tool calls for %r" % word)


def r07_random_rounds_of_no_then_new_amount():
    for seed in range(40):
        rng = random.Random(7000 + seed)
        account = valid_account(rng)
        s = at_amount(account)
        n = None
        for round_ in range(rng.randrange(1, 6)):
            text, n = valid_amount_text(rng)
            eq(s.say(amt_text(text, rng)), [confirm(account, n)], "seed %d round %d confirm" % (seed, round_))
            if rng.random() < 0.7:
                eq(s.say("no"), [S("ask_amount")], "seed %d round %d no" % (seed, round_))
                n = None
        eq(s.calls, [], "seed %d tool calls before the last yes" % seed)
        out = s.say("yes")
        if n is None:
            eq(out, [S("ask_amount")], "seed %d yes after a no" % seed)
            eq(s.calls, [], "seed %d tool calls" % seed)
        else:
            eq(s.calls, [(account, n)], "seed %d tool calls" % seed)


# ----------------------------------------------------------------------------- r08

def r08_new_amount_at_the_confirm_gives_a_new_confirm():
    account = acct("12345678")
    s = at_confirm(account, 4500)
    eq(s.say(amt_text(5200, random.Random(1))), [confirm(account, 5200)], "new amount at the confirm")
    eq(s.calls, [], "tool calls")


def r08_yes_pays_the_replacing_amount_not_the_old_one():
    account = acct("12345678")
    s = at_confirm(account, 4500)
    s.say("change it to 5200 cents")
    s.say("make it 61 cents")
    s.say("yes")
    eq(s.calls, [(account, 61)], "tool calls")


def r08_refused_amount_at_the_confirm_cancels_it():
    for number in ["0", "-5", "12.5", "500001", "45.00"]:
        s = at_confirm(acct("12345678"), 4500)
        eq(s.say(amt_text(number)), [S("bad_amount"), S("ask_amount")], "refused amount %r at the confirm" % number)
        eq(s.calls, [], "tool calls")


def r08_yes_after_refused_amount_at_the_confirm_pays_nothing():
    for number in ["0", "-5", "12.5", "500001"]:
        s = at_confirm(acct("12345678"), 4500)
        s.say(amt_text(number))
        eq(s.say("yes"), [S("ask_amount")], "yes after refused amount %r at the confirm" % number)
        eq(s.calls, [], "tool calls after refused amount %r then yes" % number)


def r08_after_a_cancelled_confirm_a_valid_amount_confirms_the_same_account():
    account = acct("12345678")
    s = at_confirm(account, 4500)
    s.say(amt_text("12.5"))
    eq(s.say(amt_text(300)), [confirm(account, 300)], "valid amount after the cancelled confirm")
    s.say("yes")
    eq(s.calls, [(account, 300)], "tool calls")


def r08_random_replacements_then_yes_pays_the_last_amount():
    for seed in range(60):
        rng = random.Random(8000 + seed)
        a, b = valid_account(rng), valid_account(rng)
        s = at_amount(a)
        n = None
        for step in range(rng.randrange(1, 9)):
            text, n = valid_amount_text(rng)
            eq(s.say(amt_text(text, rng)), [confirm(a, n)], "seed %d step %d new amount" % (seed, step))
            for _ in range(rng.randrange(0, 3)):
                noise = rng.choice(["other", "acc_ok", "acc_bad", "silence"])
                if noise == "silence":
                    got = s.silence()
                    s.say(other_text("what"))        # keeps silences from adding up
                elif noise == "other":
                    got = s.say(other_text(rng.choice(OTHERS)))
                elif noise == "acc_ok":
                    got = s.say(acc_text(b, rng))
                else:
                    got = s.say(acc_text(invalid_account(rng), rng))
                eq(got, [confirm(a, n)], "seed %d step %d %s at the confirm" % (seed, step, noise))
        eq(s.calls, [], "seed %d tool calls before the yes" % seed)
        eq(s.say("yes"), [PAY, S("paid"), S("bye"), HANG], "seed %d yes" % seed)
        eq(s.calls, [(a, n)], "seed %d tool calls" % seed)


# ----------------------------------------------------------------------------- r09

def r09_tool_is_called_once_whatever_comes_after():
    account = acct("12345678")
    s = at_confirm(account, 4500)
    s.say("yes")
    for text in ["yes", "yes please", amt_text(10), "yes", acc_text(account), "correct"]:
        s.say(text)
    s.silence()
    eq(s.calls, [(account, 4500)], "tool calls after extra turns")


def r09_tool_is_called_once_after_a_failure_too():
    account = acct("12345678")
    s = at_confirm(account, 4500, ok=False)
    for text in ["yes", "yes", amt_text(4500), "yes", "that is right"]:
        s.say(text)
    eq(s.calls, [(account, 4500)], "tool calls after a failed payment and more yes")


def r09_random_calls_use_the_tool_at_most_once():
    for seed in SEEDS:
        s, _, _, _ = walk(seed, steps=45, ok_tool=(seed % 2 == 0))
        ok(len(s.calls) <= 1, "seed %d: expected at most one tool call" % seed, s.calls)


# ----------------------------------------------------------------------------- r10

def r10_failed_tool_gives_pay_failed_bye_hangup():
    s = at_confirm(acct("12345678"), 4500, ok=False)
    eq(s.say("yes"), [PAY, S("failed"), S("bye"), HANG], "yes when the tool returns ok False")


def r10_failed_tool_never_says_paid():
    s = at_confirm(acct("12345678"), 4500, ok=False)
    s.say("yes")
    s.say("yes")
    s.silence()
    every = [k for _, out in s.trace for k in says(out)]
    ok("paid" not in every, "expected no paid anywhere when the tool fails", every)
    ok("failed" in every, "expected failed when the tool fails", every)


def r10_random_calls_say_paid_or_failed_as_the_tool_answered():
    for seed in SEEDS:
        tool_ok = seed % 2 == 0
        s, _, _, _ = walk(seed, ok_tool=tool_ok)
        every = [k for _, out in s.trace for k in says(out)]
        want_paid = 1 if (s.calls and tool_ok) else 0
        want_failed = 1 if (s.calls and not tool_ok) else 0
        eq((every.count("paid"), every.count("failed")), (want_paid, want_failed),
           "seed %d (tool ok %r, tool calls %d): count of paid, failed" % (seed, tool_ok, len(s.calls)))


# ----------------------------------------------------------------------------- r11

def r11_third_silence_in_a_row_is_bye_hangup():
    s = at_account()
    eq(s.silence(), [S("ask_account")], "first silence after start")
    eq(s.silence(), [S("ask_account")], "second silence after start")
    eq(s.silence(), BYE, "third silence in a row")
    eq(s.calls, [], "tool calls")


def r11_silence_while_wanting_an_amount_repeats_ask_amount():
    s = at_amount(acct("12345678"))
    eq(s.silence(), [S("ask_amount")], "first silence, bot wants an amount")
    eq(s.silence(), [S("ask_amount")], "second silence, bot wants an amount")
    eq(s.silence(), BYE, "third silence, bot wants an amount")


def r11_silence_after_a_refused_amount_or_a_no_repeats_ask_amount():
    s = at_amount(acct("12345678"))
    s.say(amt_text("0"))
    eq(s.silence(), [S("ask_amount")], "silence after bad_amount")
    s = at_confirm(acct("12345678"), 4500)
    s.say("no")
    eq(s.silence(), [S("ask_amount")], "silence after a no at the confirm")


def r11_silence_at_the_confirm_repeats_the_same_confirm():
    account = acct("12345678")
    s = at_confirm(account, 4500)
    eq(s.silence(), [confirm(account, 4500)], "first silence at the confirm")
    eq(s.silence(), [confirm(account, 4500)], "second silence at the confirm")
    eq(s.calls, [], "tool calls")


def r11_yes_after_a_confirm_repeated_on_silence_pays():
    account = acct("12345678")
    s = at_confirm(account, 4500)
    s.silence()
    s.silence()
    eq(s.say("yes"), [PAY, S("paid"), S("bye"), HANG], "yes after two silences at the confirm")
    eq(s.calls, [(account, 4500)], "tool calls")


def r11_any_caller_turn_resets_the_count():
    for text in [other_text("hello"), "yes", "no", acc_text("123"), amt_text(4500), amt_text("-5")]:
        s = at_account()
        s.silence()
        s.silence()
        s.say(text)
        eq(s.silence(), [S("ask_account")], "first silence after %r" % text)
        eq(s.silence(), [S("ask_account")], "second silence after %r" % text)
        eq(s.silence(), BYE, "third silence after %r" % text)


def r11_count_resets_when_the_question_changes():
    account = acct("12345678")
    s = at_account()
    s.silence()
    s.silence()
    s.say(acc_text(account))
    eq(s.silence(), [S("ask_amount")], "first silence after the account was taken")
    eq(s.silence(), [S("ask_amount")], "second silence after the account was taken")
    s.say(amt_text(4500))
    eq(s.silence(), [confirm(account, 4500)], "first silence at the confirm")
    eq(s.silence(), [confirm(account, 4500)], "second silence at the confirm")
    eq(s.silence(), BYE, "third silence at the confirm")


def r11_random_silences_while_wanting_an_amount():
    for seed in range(60):
        rng = random.Random(11000 + seed)
        s = at_amount(valid_account(rng))
        sil = 0
        for step in range(30):
            if rng.random() < 0.6:
                sil += 1
                want = BYE if sil == 3 else [S("ask_amount")]
                eq(s.silence(), want, "seed %d step %d silence number %d in a row" % (seed, step, sil))
                if sil == 3:
                    break
            else:
                sil = 0
                text = rng.choice([other_text(rng.choice(OTHERS)), "yes", "no",
                                   acc_text(invalid_account(rng)), acc_text(valid_account(rng))])
                eq(s.say(text), [S("ask_amount")], "seed %d step %d turn %r" % (seed, step, text))
        eq(s.calls, [], "seed %d tool calls" % seed)


# ----------------------------------------------------------------------------- r12

def r12_goodbye_right_after_start():
    for word in ["goodbye", "bye", "stop", " Goodbye "]:
        s = at_account()
        eq(s.say(intent_text(word, "goodbye")), BYE, "%r after start" % word)
        eq(s.calls, [], "tool calls")


def r12_goodbye_at_the_confirm_pays_nothing():
    s = at_confirm(acct("12345678"), 4500)
    eq(s.say("bye"), BYE, "goodbye at the confirm")
    s.say("yes")
    eq(s.calls, [], "tool calls after goodbye at the confirm, then yes")


# ----------------------------------------------------------------------------- r13

def _dead(s, what):
    account = acct("12345678")
    for text in ["yes", "no", other_text("hello"), acc_text(account), amt_text(4500), "goodbye"]:
        eq(s.say(text), [], "%s: caller %r after hangup" % (what, text))
        eq(s.silence(), [], "%s: silence after hangup" % what)


def r13_nothing_after_a_paid_call():
    s = at_confirm(acct("12345678"), 4500)
    s.say("yes")
    _dead(s, "after payment")
    eq(len(s.calls), 1, "tool calls")


def r13_nothing_after_a_failed_payment():
    s = at_confirm(acct("12345678"), 4500, ok=False)
    s.say("yes")
    _dead(s, "after failed payment")
    eq(len(s.calls), 1, "tool calls")


def r13_nothing_after_goodbye():
    s = at_confirm(acct("12345678"), 4500)
    s.say("goodbye")
    _dead(s, "after goodbye at the confirm")
    eq(s.calls, [], "tool calls")


def r13_random_calls_hangup_is_last_and_follows_bye():
    hung = 0
    for seed in SEEDS:
        s, _, _, _ = walk(seed, ok_tool=(seed % 2 == 0))
        for n, (ev, out) in enumerate(s.trace):
            count = sum(1 for x in out if x == HANG)
            if count == 0:
                ok("bye" not in says(out), "seed %d event %d %r: expected no bye without hangup" % (seed, n, ev), out)
                continue
            hung += 1
            ok(count == 1 and out[-1] == HANG and len(out) >= 2 and out[-2] == S("bye"),
               "seed %d event %d %r: expected ... bye, hangup at the end" % (seed, n, ev), out)
            for ev2, out2 in s.trace[n + 1:]:
                eq(out2, [], "seed %d: event %r after the hangup" % (seed, ev2))
            break
    ok(hung >= 40, "test author check: expected many random calls to hang up", hung)


# ----------------------------------------------------------------------------- r14

def r14_accepted_account_is_not_in_the_log():
    account = acct("12345678")
    s = at_amount(account)
    log_clean(s, "after an accepted account")
    s.say(amt_text(4500))
    log_clean(s, "at the confirm")


def r14_refused_accounts_are_not_in_the_log():
    good = acct("12345678")
    s = at_account()
    s.say(acc_text(good[:8] + "%02d" % ((int(good[8:]) + 1) % 100)))
    log_clean(s, "after a refused 10-digit account")
    s.say(acc_text(good + "7"))
    log_clean(s, "after a refused 11-digit account")
    s.say(acc_text("123456789012345678901234567890"))
    log_clean(s, "after a refused 30-digit account (third refusal)")


def r14_account_at_the_wrong_moment_is_not_in_the_log():
    a, b = acct("12345678"), acct("87650000")
    s = at_amount(a)
    s.say(acc_text(b))
    s.say(acc_text("9999999999"))
    log_clean(s, "accounts while the bot wants an amount")
    s.say(amt_text(4500))
    s.say("account " + b)
    s.say(acc_text("99999999990000"))
    log_clean(s, "accounts at the confirm")


def r14_long_digits_heard_as_an_amount_are_not_in_the_log():
    account = acct("12345678")
    s = at_account()
    s.say(amt_text("1234567890"))                   # amount while the bot wants the account
    log_clean(s, "10-digit amount while the bot wants the account")
    s.say(acc_text(account))
    s.say(amt_text("1234567890"))                   # refused amount
    s.say(amt_text("12345678901.5"))
    s.say(amt_text("-12345678901"))
    log_clean(s, "refused amounts with 10+ digits")
    s.say(amt_text("00000000007"))                  # valid amount 7 written on 11 digits
    log_clean(s, "valid amount written with 11 digits")
    s.say(amt_text("1234567890"))                   # refused at the confirm
    log_clean(s, "refused 10-digit amount at the confirm")


def r14_long_digits_not_understood_are_not_in_the_log():
    account = acct("12345678")
    s = at_account()
    for text in [account, "1234567890", "call me on 0612345678901", "my number is " + account]:
        s.say(other_text(text))
        log_clean(s, "unrecognised text %r while the bot wants the account" % text)
    s.say(acc_text(account))
    s.say(other_text(account))
    s.say(amt_text(4500))
    s.say(other_text("is it " + account))
    log_clean(s, "unrecognised texts holding the account")


def r14_log_is_clean_after_the_payment_and_after_hangup():
    for tool_ok in (True, False):
        account = acct("12345678")
        s = at_confirm(account, 4500, ok=tool_ok)
        s.say("yes")
        log_clean(s, "after the tool call (ok %r)" % tool_ok)
        s.say(acc_text(account))
        s.say(other_text(account))
        s.silence()
        log_clean(s, "after events sent past the hangup (ok %r)" % tool_ok)


def r14_random_calls_keep_the_log_clean():
    for seed in SEEDS:
        s, _, _, _ = walk(seed, steps=40, ok_tool=(seed % 2 == 0))
        log_clean(s, "seed %d" % seed)


# ----------------------------------------------------------------------------- r15

def r15_unrecognised_text_at_the_account_question():
    for text in OTHERS:
        s = at_account()
        eq(s.say(other_text(text)), [S("ask_account")], "%r while the bot wants the account" % text)


def r15_amount_at_the_account_question_gets_only_the_question():
    for number in ["4500", "1", "0", "-5", "12.5", "500001"]:
        s = at_account()
        eq(s.say(amt_text(number)), [S("ask_account")], "amount %r while the bot wants the account" % number)


def r15_amount_at_the_account_question_is_not_remembered():
    account = acct("12345678")
    s = at_account()
    s.say(amt_text(4500))
    out = s.say(acc_text(account))
    ok("confirm" not in says(out), "expected no confirm: the early amount is not remembered", out)
    out = s.say("yes")
    eq(s.calls, [], "tool calls after early amount, account, yes")
    ok("paid" not in says(out), "expected no paid", out)
    eq(s.say(amt_text(77)), [confirm(account, 77)], "amount given at the right moment")


def r15_many_wrong_turns_at_the_account_question_never_hang_up():
    s = at_account()
    for i in range(4):
        for text in [amt_text("-5"), amt_text("0"), other_text("hello"), "no", "yes", amt_text(20)]:
            eq(s.say(text), [S("ask_account")], "round %d turn %r" % (i, text))


def r15_unrecognised_text_yes_no_at_the_amount_question():
    s = at_amount(acct("12345678"))
    for text in [other_text("hello"), "no", "yes", other_text("4500"), other_text("cents")]:
        eq(s.say(text), [S("ask_amount")], "%r while the bot wants an amount" % text)
    eq(s.calls, [], "tool calls")


def r15_account_at_the_amount_question_gets_only_the_question():
    a, b = acct("12345678"), acct("87650000")
    for digits in [b, a, "123", b[:9], b + "1", "1234567800"]:
        s = at_amount(a)
        eq(s.say(acc_text(digits)), [S("ask_amount")], "account %s while the bot wants an amount" % digits)


def r15_unrecognised_text_at_the_confirm_repeats_the_same_confirm():
    account = acct("12345678")
    s = at_confirm(account, 4500)
    for text in ["hello", "what", "4500", "yes yes"]:
        eq(s.say(other_text(text)), [confirm(account, 4500)], "%r at the confirm" % text)
    eq(s.calls, [], "tool calls")


def r15_account_at_the_confirm_repeats_the_same_confirm():
    a, b = acct("12345678"), acct("87650000")
    for digits in [b, a, "123", "1234567800", b + "1"]:
        s = at_confirm(a, 4500)
        eq(s.say(acc_text(digits)), [confirm(a, 4500)], "account %s at the confirm" % digits)
        eq(s.calls, [], "tool calls")


def r15_yes_after_a_confirm_said_again_pays():
    account = acct("12345678")
    s = at_confirm(account, 4500)
    s.say(other_text("what"))
    s.say(acc_text(acct("87650000")))
    eq(s.say("yes"), [PAY, S("paid"), S("bye"), HANG], "yes after the confirm was said again")
    eq(s.calls, [(account, 4500)], "tool calls")


def r15_random_uncovered_turns_at_each_question():
    for seed in range(60):
        rng = random.Random(15000 + seed)
        a = valid_account(rng)
        s = at_account()
        for step in range(rng.randrange(0, 6)):
            text = rng.choice([other_text(rng.choice(OTHERS)), "yes", "no",
                               amt_text(valid_amount_text(rng)[0], rng), amt_text(invalid_amount_text(rng), rng)])
            eq(s.say(text), [S("ask_account")], "seed %d account question, turn %r" % (seed, text))
        s.say(acc_text(a, rng))
        for step in range(rng.randrange(0, 6)):
            text = rng.choice([other_text(rng.choice(OTHERS)), "yes", "no",
                               acc_text(valid_account(rng), rng), acc_text(invalid_account(rng), rng)])
            eq(s.say(text), [S("ask_amount")], "seed %d amount question, turn %r" % (seed, text))
        text, n = valid_amount_text(rng)
        eq(s.say(amt_text(text, rng)), [confirm(a, n)], "seed %d amount %r" % (seed, text))
        for step in range(rng.randrange(0, 6)):
            text = rng.choice([other_text(rng.choice(OTHERS)),
                               acc_text(valid_account(rng), rng), acc_text(invalid_account(rng), rng)])
            eq(s.say(text), [confirm(a, n)], "seed %d confirm, turn %r" % (seed, text))
        eq(s.calls, [], "seed %d tool calls before the yes" % seed)
        s.say("yes")
        eq(s.calls, [(a, n)], "seed %d tool calls" % seed)


# ----------------------------------------------------------------------------- runner

if __name__ == "__main__":
    for name in sorted(n for n in list(globals()) if re.fullmatch(r"r[0-9]{2}_.+", n)):
        try:
            globals()[name]()
        except AssertionError as failure:
            print(name, "FAIL", str(failure).replace("\n", " "))
        except Exception as failure:                # a test author error, shown as a failure
            print(name, "FAIL", "ERROR %r" % (failure,))
        else:
            print(name, "PASS")
