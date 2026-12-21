# Example: a check-and-fix loop that sends an unchecked reply

This example is a small AIP procedure with a mistake in it. The procedure compiles with no errors, and the
first tests anyone would write pass. It can still send a customer a reply that nothing checked. The obvious
fix is wrong too.

It goes with the proposal in [`docs/formal-verification.md`](../../docs/formal-verification.md).

- **What works today:** All three versions and `run.py` run on the current AIP engine.
- **What is proposed:** `aip verify` does not exist yet. This page says what it would do.

## The procedure

An agent writes a reply to a customer. A decision model judges it. If the reply is not good enough, the
agent rewrites it and the model judges again, up to three times.

```text
draft -> judge -> good enough? -> send
           ^           | no
           +--- fix <--+
```

This is the loop, from `before/procedure.aip`:

```aip
Loop revise Until check.ok With Probability_Above 0.8, At_Most 3, Else_Exit {
```

- **`Until check.ok With Probability_Above 0.8`:** Stop when the model is more than 80% sure that the reply
  is good.
- **`At_Most 3`:** Try three times at most.
- **`Else_Exit`:** After the third try, leave the loop and carry on.

The author wants to promise this: **a reply is sent only if the model judged that exact reply, and was more
than 80% sure that it is good.**

## Run it without a key

```bash
uv run python examples/formal-verification/run.py
```

The script makes up the model's answers and the agent's replies, so it needs no model or API key. The send
step is a stand-in and sends nothing.

```text
before: compiles with no errors
  the first reply is good          sent reply 1     ok
  the second reply is good         sent reply 2     ok
  no reply is good                 sent reply 4     PROMISE BROKEN
  the model is never sure enough   sent reply 4     PROMISE BROKEN

first-fix: compiles with no errors
  the first reply is good          sent reply 1     ok
  the second reply is good         sent reply 2     ok
  no reply is good                 asked a person   ok
  the model is never sure enough   sent reply 4     PROMISE BROKEN

after: compiles with no errors
  the first reply is good          sent reply 1     ok
  the second reply is good         sent reply 2     ok
  no reply is good                 asked a person   ok
  the model is never sure enough   asked a person   ok

Every order of the answers 0.95, 0.80, 0.70 and 0.10, 40 situations:
  before     promise broken in 27
  first-fix  promise broken in 18
  after      promise broken in 0
```

## What went wrong

Follow "no reply is good" in `before`.

1. The model judges replies 1, 2 and 3, and none is good enough.
2. After each one, `fix` writes a new reply. The last one is reply 4.
3. That was the third try, so the loop ends. Nothing judges reply 4.
4. The next step is `send`, so reply 4 goes to the customer.

Each step works as designed. The mistake is in how they fit together, so the compiler has nothing to report.

## The obvious fix is wrong too

`first-fix` adds a route after the loop: send if `check.ok` is true, and ask a person if it is false.

This stops the run where no reply is good. It does not stop the run where the model is 70% sure each time:

- **For the loop, 70% is a fail.** The loop needs more than 80%, so `fix` writes another reply.
- **For the route, 70% is a pass.** A route reads only true or false, and at 70% the answer is true.

So the loop rejects reply 3, `fix` writes reply 4, and the route sends reply 4 unjudged.

## The fix

`after` tests the last answer against the same bar as the loop, and the route reads that result.

```aip
Aggregate passed "Did the last check clear the same bar as the loop?" {
  Read check
  Aggregations {
    ok: All check.ok With Probability_Above 0.8
  }
  Produce last_check
  Next_Step gate
}
```

If the last answer clears the bar, the loop stopped before `fix` could change the reply. The reply that is
sent is the reply that was judged. If not, the run goes to a person and nothing is sent.

## Run it with a real decision model

`judge` is a `Decide` step, so a decision model must answer it. AIP uses TypeSafe's model, Jev, unless you
name another endpoint.

### Set up TypeSafe

1. **Get a key.** Sign in at [console.typesafe.ai](https://console.typesafe.ai/) and create an API key.
   TypeSafe's [quick start](https://docs.typesafe.ai/introduction/quickstart) has the details. Jev is in
   early access, so you may have to ask for access first.
2. **Give the key to AIP.** Run this in your own terminal and paste the key when it waits. Nothing is shown
   as you paste, and the key stays out of your shell history.

   ```bash
   read -rs KEY && aip config --decision-model-key "$KEY"; unset KEY
   ```

3. **Check it.** `aip config` should now say `key: set` on the `decision model` line.

AIP saves the key in `~/.config/aip/config.json` and never prints it. It does not read `TYPESAFE_API_KEY`,
the name TypeSafe's own docs use. To set a key for one command only, use `AIP_DECISION_MODEL_KEY`. To remove
the saved key, run `aip config --decision-model-key ""`.

With a key set, `judge` sends the customer's message and the reply to TypeSafe. Use made-up text to try it.

### Run it

Run these from the top of the repository. If `aip` is not installed, write `uv run aip` instead.

```bash
aip run ./examples/formal-verification/after --inputs '{"message": "Where is my order?"}'
```

The run pauses at `draft` and prints a `run_id`. You play the agent and write the reply:

```bash
aip resume <run_id> --answers '{"reply": "Sorry for the wait. Your order is on its way."}'
```

Jev judges the reply. The run then finishes, or it pauses at `fix` for a better reply. `aip runs <run_id>`
shows each step and how sure the model was.

An agent with the `aip` skill can do the writing instead. Ask it: "Use the aip skill to run
./examples/formal-verification/after for the message 'Where is my order?'"

**To see the mistake for yourself,** run `before` and answer every pause with a rude reply, such as
`{"reply": "No."}`. If Jev rejects the first three, the fourth is sent and nothing has judged it. Do the same
with `after`, and the run stops at `ask_person`.

## How verification would catch it

The proposal has two kinds of promise that matter here.

- **Only if** is ready-made and needs no Lean code: "`send` runs only if `check.ok` was true". It catches
  `before`. It does **not** catch `first-fix`, where `check.ok` is true at 70%.
- **Last judged** says that the reply sent is the last one `judge` saw. It catches both. At first it needs a
  proof written by hand, which is level 3 of the proposal.

For `after`, Lean would accept a proof that covers every probability the model can give.

## What this shows

- **Tests check the cases someone thought of.** "The first reply is good" and "the second reply is good"
  pass in all three versions.
- **A better model does not help.** The model is never asked about the last reply.
- **A sweep in Python goes a long way here.** The loop has three tries, so `run.py` can try every order of
  four answers. Someone still had to choose those four numbers. Without 0.80 and 0.70, `first-fix` would
  look correct.
- **A proof does not depend on that choice.** It also covers procedures that are too large to sweep, such as
  one with a long list of items.
- **A proof has limits.** It cannot show that the model judged a reply correctly.
