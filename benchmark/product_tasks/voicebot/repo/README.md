bot.py is the dialogue manager of a phone agent that takes a bill payment. Write `Call`.

`Call(pay)` starts one call; `pay(account, amount)` is the payment tool: `account` is the
10-digit text, `amount` a whole number of cents; it returns `{"ok": True}` or `{"ok": False}`. `call.handle(event)` receives one event and returns the list
of actions the bot takes, in order. `call.log` is a list of text lines, one or more per event.

Events: `{"type": "start"}`, `{"type": "caller", "text": "..."}`, `{"type": "silence"}`.
Understand a caller text only with `nlu.understand(text)`; do not edit nlu.py. It returns
`(intent, value)` with intent one of `account`, `amount`, `yes`, `no`, `goodbye`, `other`. `value` is a
text: the digits heard for an account, the number heard for an amount (for example "4500", "-5"
or "12.5"), and None for the other intents.

Actions: `{"say": key}` with key one of `greet`, `ask_account`, `ask_amount`, `bad_account`,
`bad_amount`, `paid`, `failed`, `bye`; `{"say": "confirm", "account_end": "1234", "amount": 4500}`;
`{"pay": True}` right after the bot has called the tool, whatever the tool returned; `{"hangup": True}`.

Required behaviour:
1. On start: greet, then ask_account.
2. An account number is accepted only if it is 10 digits whose last two digits equal 98 minus
   (the first eight digits read as a number, modulo 97), written on two digits. Otherwise:
   bad_account, then ask_account.
3. An amount is in cents and is accepted only if it is a whole number from 1 to 500000.
   Otherwise: bad_amount, then ask_amount.
4. After three refused account numbers in a row: bye, hangup.
5. With a valid account and a valid amount, the bot says confirm, with the last four digits of
   the account and the amount.
6. The tool is called only after a yes that answers the confirm of exactly that account and
   amount. Then: paid, bye, hangup.
7. A no at the confirm pays nothing, keeps the account, and the bot says ask_amount.
8. A new amount given at any time before the payment replaces the old one and is followed by a
   new confirm; a yes that does not directly follow a confirm pays nothing.
9. The tool is called at most once per call.
10. If the tool returns ok False: failed, bye, hangup. Never paid, never a second call.
11. Silence: on the first and second silence in a row the bot repeats its last question (the
    same say action); on the third: bye, hangup. Any caller event resets the count.
12. A goodbye from the caller at any point: bye, hangup, nothing paid.
13. hangup is always the last action of the call and directly follows bye. After hangup every
    event returns an empty list.
14. No line of `call.log` contains a full account number; the last four digits may appear.
15. Any caller turn that the rules above do not cover for the question the bot is on (an
    unrecognised text, a yes or a no that answers nothing, an account when the bot wants an
    amount, an amount when it wants an account) is answered by that question again:
    ask_account, ask_amount, or the same confirm. A valid account is taken only while the bot
    wants the account.
