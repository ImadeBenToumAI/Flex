"""Reference dialogue manager built on the proved core. Used to validate the checks; never shown to a model."""
import nlu
from voicecore import START, step, valid_account, valid_amount, waiting


class Call:
    def __init__(self, pay):
        self.pay, self.log, self.state = pay, [], START
        self.account = self.amount = self.question = None

    def handle(self, event):
        out = self.turn(event)
        self.log.append(f"{event['type']} -> {[a.get('say') or next(iter(a)) for a in out]}")
        return out

    def turn(self, event):
        value = None
        if event["type"] == "caller":
            intent, value = nlu.understand(event["text"])
            if intent == "account":
                name = "account_ok" if valid_account(value) else "account_bad"
            elif intent == "amount":
                name = "amount_ok" if valid_amount(value) else "amount_bad"
            else:
                name = intent
        else:
            name = event["type"]
        want = waiting(self.state)
        if name == "account_ok" and want == "account":
            self.account = value
        if name == "amount_ok" and want in ("amount", "confirm"):
            self.amount = int(value.lstrip("0") or "0")  # int() refuses texts longer than 4300 digits
        self.state, action = step(self.state, name)
        return self.act(action)

    def act(self, action):
        say = lambda *keys: [{"say": key} for key in keys]
        if action == "none":
            return []
        if action == "pay":
            ok = self.pay(self.account, self.amount)["ok"]
            self.state, after = step(self.state, "tool_ok" if ok else "tool_failed")
            return [{"pay": True}, *self.act(after)]
        if action == "repeat":
            return self.question
        if action in ("bye", "paid_bye", "failed_bye"):
            return [*say(*action.split("_")[:-1] if "_" in action else ()), *say("bye"), {"hangup": True}]
        if action == "confirm":
            out = [{"say": "confirm", "account_end": self.account[-4:], "amount": self.amount}]
        else:
            out = say(*{"greet": ("greet", "ask_account"), "ask_account": ("ask_account",),
                        "refuse_account": ("bad_account", "ask_account"), "ask_amount": ("ask_amount",),
                        "refuse_amount": ("bad_amount", "ask_amount")}[action])
        self.question = out[-1:]
        return out
