Implement the JSON interface in rest_api.py. RestAPI(database=None) optionally accepts {"users": [...]}. Each user has name, owes (mapping borrower/lender names to amounts owed by this user), owed_by (amounts due to this user), and balance (owed_by total minus owes total).

- get("/users") returns {"users":[...]}.
- get("/users", JSON payload {"users":[names]}) returns matching users sorted by name.
- post("/add", JSON payload {"user":name}) creates and returns an empty user.
- post("/iou", JSON payload {"lender":name,"borrower":name,"amount":number}) records that debt, nets reciprocal debt between the two users, persists the change and returns {"users":[both updated users sorted by name]}.

Existing names and valid positive monetary amounts are supplied to /iou. Returned responses are JSON strings. Amounts in the tests are exactly representable. The old development catalog and local-only fixture are unrelated to the API's data.
