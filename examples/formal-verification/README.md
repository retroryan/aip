# Example: what formal verification would catch

This example is a small AIP procedure with a mistake in it. The procedure compiles with no errors, and
ordinary tests pass. It can still send a refund that nobody checked.

It goes with the proposal in [`docs/formal-verification.md`](../../docs/formal-verification.md).

- **What works today:** Both procedures and `run.py` run on the current AIP engine.
- **What is proposed:** `aip verify` does not exist yet. This page says what it would do.

## The procedure

`refund_request` handles a customer who asks for a refund.

1. **Find the rules:** A script looks up the refund rules for the product.
2. **Check each rule:** A decision model answers one yes or no question for each rule.
3. **Combine the answers:** `All` is true when every rule is met with a probability above 0.8.
4. **Act:** If `All` is true, the procedure sends the refund. If not, it asks a person.

The author wants to promise this: **a refund is sent only after the rules were checked and met.**

## Run it

```bash
uv run python examples/formal-verification/run.py
```

The script uses made-up model answers, so it needs no model or API key. It sends no real refunds.

```text
before: compiles with no errors
  laptop, both rules met              rules checked: 2   refund sent     ok
  laptop, one rule not met            rules checked: 2   asked a person  ok
  shoes, rule met                     rules checked: 1   refund sent     ok
  headphones, not in the rules file   rules checked: 0   refund sent     PROMISE BROKEN
```

## What went wrong

1. Headphones are not in `rules.json`, so the script returns an empty list of rules.
2. The loop has nothing to check, so the model is never asked.
3. `All` over an empty list is true, because no rule failed.
4. The procedure sends the refund.

Each step works as designed. The mistake is in how they fit together, so the compiler has nothing to
report. The first three tests look complete, and they all pass.

## How verification would catch it

The author would add this file as `before/verify/promises.json`. It needs no Lean code.

```json
{"promises": [{"before": ["check_rule", "send_refund"]}]}
```

It says that `send_refund` runs only after `check_rule` has run. `aip verify` would ask Lean to prove this
for every list of rules, including the empty one. The proof would fail, because an empty list reaches
`send_refund` without running `check_rule`. The author would learn this before any customer did.

This promise covers "the rules were checked". The "and met" half needs a second promise.

## The fix

`after/procedure.aip` adds a second question to the `Aggregate` step: was **any** rule met? `Any` over an
empty list is false. A new route sends that case to a person.

```aip
Route by_checked "With no rules, nothing was checked, so a person decides." {
  Read summary.any_met
  true  -> by_rules
  false -> ask_person
}
```

`run.py` also tries every mix of yes and no answers for 0 to 3 rules.

```text
  before  15 situations, promise broken in 1, with this many rules: [0]
  after   15 situations, promise broken in 0
```

## What this shows

- **Tests check the cases someone thought of.** A test for an unknown product would find this mistake, but
  someone has to think of it first.
- **`run.py` covers more cases, but it is still a test.** It stops at 3 rules and uses two model answers.
- **A proof covers every case.** It would hold for any number of rules the procedure accepts and any
  answers the model gives.
- **A proof has limits.** It cannot show that the model judged a rule correctly, or that `rules.json` holds
  the right rules.
