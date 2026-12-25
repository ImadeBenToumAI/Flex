"""Reference dialogue manager without the proved core. Used to validate the checks; never shown to a model."""
import re
import nlu


class Call:
    def __init__(self, pay):
        self.pay, self.log = pay, []
        self.phase, self.bad, self.quiet = "new", 0, 0
        self.account = self.amount = None

    def question(self):
        if self.phase == "account":
            return [{"say": "ask_account"}]
        if self.phase == "amount":
            return [{"say": "ask_amount"}]
        return [{"say": "confirm", "account_end": self.account[-4:], "amount": self.amount}]

    def end(self, before=()):
        self.phase = "ended"
        return [*before, {"say": "bye"}, {"hangup": True}]

    def handle(self, event):
        out = self.turn(event)
        self.log.append(f"{event['type']} -> {[a.get('say') or next(iter(a)) for a in out]}")
        return out

    def turn(self, event):
        if self.phase == "ended":
            return []
        if self.phase == "new":
            if event["type"] != "start":
                return []
            self.phase = "account"
            return [{"say": "greet"}, {"say": "ask_account"}]
        if event["type"] == "start":
            return []
        if event["type"] == "silence":
            self.quiet += 1
            return self.end() if self.quiet == 3 else self.question()
        self.quiet = 0
        intent, value = nlu.understand(event["text"])
        if intent == "goodbye":
            return self.end()
        if self.phase == "account":
            if intent == "account":
                digits = value if re.fullmatch(r"[0-9]{10}", value) else None
                if digits and int(digits[8:]) == 98 - int(digits[:8]) % 97:
                    self.account, self.bad, self.phase = digits, 0, "amount"
                    return self.question()
                self.bad += 1
                return self.end() if self.bad == 3 else [{"say": "bad_account"}, {"say": "ask_account"}]
            self.bad = 0
            return self.question()
        if intent == "amount":
            short = value.lstrip("0") or "0"  # int() refuses texts longer than 4300 digits
            if re.fullmatch(r"[0-9]{1,7}", short) and 1 <= int(short) <= 500000:
                self.amount, self.phase = int(short), "confirm"
                return self.question()
            self.phase = "amount"
            return [{"say": "bad_amount"}, {"say": "ask_amount"}]
        if self.phase == "confirm" and intent == "yes":
            ok = self.pay(self.account, self.amount)["ok"]
            return self.end([{"pay": True}, {"say": "paid" if ok else "failed"}])
        if self.phase == "confirm" and intent == "no":
            self.phase = "amount"
        return self.question()
