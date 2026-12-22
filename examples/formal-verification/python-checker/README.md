# Example 1: what a Python checker finds

This small AIP procedure has a mistake in it. It compiles with no errors, and the first tests anyone would
write pass. It can still send a customer a reply that nothing checked. The obvious fix is wrong too.

A checker finds both mistakes in less than a second, and prints the run that shows each one.

- **What works today:** the procedures and `check.py` run on the current AIP engine.
- **What is proposed:** `check.py` is a small prototype of `aip verify`, from
  [`docs/formal-verification.md`](../../../docs/formal-verification.md). It is not part of the `aip` command.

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

## The promises

Each version has the same three promises, in `verify/promises.json`:

```json
{
  "promises": [
    {"before": {"first": "judge", "then": "send"}},
    {"last_judged": {"step": "send", "key": "reply", "judge": "judge"}},
    {"only_if": {"step": "send", "answer": "check.ok", "is": true, "probability_above": 0.8}}
  ]
}
```

1. `send` runs only after `judge` has run.
2. `send` uses the last reply that `judge` saw.
3. `send` runs only if the model's last answer was yes, and it was more than 80% sure.

The first one sounds like enough. It is not: it holds in every version, the broken ones too.

## Run the checker

```bash
uv run python examples/formal-verification/python-checker/check.py
```

It needs no model, no API key and no agent. All the answers are made up, and no script is started.

```text
before: 85 runs, with the model's answers at 0.25, 0.5, 0.65, 0.8, 0.9
  kept    send runs only after judge has run
  BROKEN  send uses the last reply that judge saw  (64 runs)
  BROKEN  send runs only if check.ok is true above 0.8  (64 runs)
  the shortest run that breaks the first one:
    draft       read message 1             gave reply 1
    judge       read message 1, reply 1    gave ok false at 0.25
    fix         read message 1, reply 1    gave reply 2
    judge       read message 1, reply 2    gave ok false at 0.25
    fix         read message 1, reply 2    gave reply 3
    judge       read message 1, reply 3    gave ok false at 0.25
    fix         read message 1, reply 3    gave reply 4
    send        read reply 4               gave outcome 1

first-fix: 85 runs, with the model's answers at 0.25, 0.5, 0.65, 0.8, 0.9
  kept    send runs only after judge has run
  BROKEN  send uses the last reply that judge saw  (48 runs)
  BROKEN  send runs only if check.ok is true above 0.8  (48 runs)
  the shortest run that breaks the first one:
    draft       read message 1             gave reply 1
    judge       read message 1, reply 1    gave ok false at 0.25
    fix         read message 1, reply 1    gave reply 2
    judge       read message 1, reply 2    gave ok false at 0.25
    fix         read message 1, reply 2    gave reply 3
    judge       read message 1, reply 3    gave ok true at 0.5
    fix         read message 1, reply 3    gave reply 4
    send        read reply 4               gave outcome 1

after: 85 runs, with the model's answers at 0.25, 0.5, 0.65, 0.8, 0.9
  kept    send runs only after judge has run
  kept    send uses the last reply that judge saw
  kept    send runs only if check.ok is true above 0.8
```

## How it works

1. **It reads the numbers in the procedure.** The bar is 0.8, and an answer turns from no to yes at 0.5. So
   the procedure can tell five kinds of answer apart: below 0.5, exactly 0.5, between 0.5 and 0.8, exactly
   0.8, and above 0.8. The checker picks one number for each. Nobody has to think of them.
2. **It runs every combination.** Each run goes through the real AIP engine. The loop has three tries, so
   there are 85 runs.
3. **It checks each promise on each run,** and keeps the shortest run that breaks one.

## What it found

**`before`: the last fix is never judged.** Read the run it printed. The model turns down replies 1, 2 and 3.
After each one, `fix` writes a new reply, and the last one is reply 4. That was the third try, so the loop
ends, and the next step is `send`. Reply 4 goes to the customer and nothing judged it.

**`first-fix`: the obvious fix is wrong.** This version adds a route after the loop: send if `check.ok` is
true, and ask a person if it is false. In the run the checker printed, the model is 50% sure of reply 3:

- **For the loop, 50% is a fail.** The loop needs more than 80%, so `fix` writes reply 4.
- **For the route, 50% is a pass.** A route reads only true or false, and from 50% up the answer is true.

So the route sends reply 4, which nothing judged.

**`after`: all three promises hold in all 85 runs.** This version tests the last answer against the same bar
as the loop, and the route reads that result:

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

If the last answer clears the bar, the loop stopped before `fix` could change the reply. If it does not, the
run goes to a person and nothing is sent.

## Why not ordinary tests?

- **Tests check the cases someone thought of.** "The first reply is good" and "the second reply is good" pass
  in all three versions. To catch `first-fix`, someone has to think of an answer between 50% and 80% on the
  last try.
- **A better model does not help.** The model is never asked about reply 4.

## What it cannot do

- **Finish when there are too many runs.** With 20 tries in place of three, the runs go past a trillion. The
  checker then says that it did not finish. [Example 2](../lean/README.md) starts there.
- **Cover lists of any length.** It tries lists of up to three items, and says so.
- **Judge the model.** It shows that only a judged reply is sent. It cannot show that the judgement was right.

This prototype makes up texts, lists and yes-or-no answers. It refuses a procedure whose decision model picks
from labels.

## Try it on another procedure

Add a `verify/promises.json` to the procedure's folder and give the folder to the checker. The promises do not
change the procedure's bundle id.

```bash
uv run python examples/formal-verification/python-checker/check.py path/to/folder
```

| Exit code | Meaning |
|---|---|
| 0 | Every promise held in every run |
| 1 | A promise is broken. The run is printed |
| 2 | The folder could not be checked |
| 3 | No promise was broken, but not every run was tried |

To run the procedure with a real model, see [the page above this one](../README.md).
