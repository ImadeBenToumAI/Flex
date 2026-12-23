"""Dialogue manager of a bill-payment phone agent. See README.md."""
import nlu


class Call:
    def __init__(self, pay):
        self.pay = pay
        self.log = []

    def handle(self, event):
        raise NotImplementedError
