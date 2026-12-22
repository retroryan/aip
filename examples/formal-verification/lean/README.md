# Example 2: what Lean adds

[Example 1](../python-checker/README.md) ends with a version that keeps its promises. The checker could say so
because there were only 85 runs to try. This example changes one number, and the checker can no longer finish. A
short proof in [Lean](https://lean-lang.org/) covers that number and every other one.

Lean is a programming language that can also check mathematical proofs.

- **What works today:** the procedure, the checker and the proofs.
- **What is proposed:** `aip verify --prove`, from
  [`docs/formal-verification.md`](../../../docs/formal-verification.md). Here the Lean files were written by hand.

## Change one number

`twenty-tries/` is the correct version from Example 1, with one change. The agent gets twenty tries in place of
three:

```aip
Loop revise Until check.ok With Probability_Above 0.8, At_Most 20, Else_Exit {
```

Run the checker on it:

```bash
uv run python examples/formal-verification/python-checker/check.py examples/formal-verification/lean/twenty-tries
```

```text
twenty-tries: 2,000 runs, with the model's answers at 0.25, 0.5, 0.65, 0.8, 0.9
  OPEN    send runs only after judge has run
  OPEN    send uses the last reply that judge saw
  OPEN    send runs only if check.ok is true above 0.8
  not every run was tried: stopped after 2,000 runs
```

**`OPEN` means "I do not know".** It found nothing wrong in 2,000 runs, but there are 1,466,015,503,701 of them.
At the speed of this prototype that would take about 60 years.

A cleverer checker could do better. It could notice when two runs reach the same point, and continue only one of
them. That could settle twenty tries. It would still be an answer about twenty, and not about the next number
someone types.

## The proof

A person can see why the promise holds, without trying any runs: **when the last answer clears the bar, `fix` has
not run since, so the reply is still the one the model judged.** The number of tries does not matter.

[`SendReply.lean`](SendReply.lean) says this in a form that Lean can check.

| Theorem | What it says |
|---|---|
| `revise_judged_the_reply` | The reason above. It stays true through every try, for any number of tries. |
| `after_keeps_the_promise` | **The promise holds,** for every number of tries, every bar and every answer the model can give. |
| `twenty_tries_keeps_the_promise` | The same for this example: a bar of 80 and 20 tries. |
| `first_fix_breaks_the_promise` | The obvious fix from Example 1 does not keep the promise. |
| `kinds_are_enough` | The checker's shortcut is safe for these procedures. See below. |

This is the main one, word for word:

```lean
theorem after_keeps_the_promise (bar tries : Nat) (model : Nat → Nat) :
    Kept bar (after bar tries model) := by
```

It says: take any bar, any number of tries, and any model at all. The version called `after` keeps the promise.

## Check it yourself

1. **Install Lean.** Its [install page](https://lean-lang.org/install/) has the steps. They set up a tool called
   `elan`, which downloads the version named in `lean-toolchain`. Version 4.37.1 is a
   690 MB download on a Mac with Apple silicon, and takes 3.3 GB on disk.
2. **Check the proofs.**

   ```bash
   cd examples/formal-verification/lean
   lake build
   ```

`lake build` ends with `Build completed successfully`. It takes a few seconds. If any proof were wrong, it would
print an error instead.

## What a failed proof looks like

[`NotProved.lean`](NotProved.lean) tries the same proof on `first-fix`, the version that is still wrong.

```bash
lake env lean NotProved.lean
```

```text
NotProved.lean:14:93: error: Application type mismatch: The argument
  yes
has type
  50 ≤ (loop bar tries model).answer
but is expected to have type
  bar < (revise bar model tries { reply := 1, judged := 0, answer := 0 }).answer
in the application
  revise_judged_the_reply bar model tries { reply := 1, judged := 0, answer := 0 }
    (fun h => absurd h (Nat.not_lt_zero bar)) yes
```

Lean stopped at one step of the proof. The two formulas in the message are the useful part.

- **What the proof has:** `50 ≤ answer`. This version sends a reply when the answer is 50% or more.
- **What the proof needs:** `bar < answer`. The reason above only works when the answer clears the bar.

Someone who knows the proof can guess the mistake from that.

**But it does not say "the promise is broken", and it does not show a bad run.** You would see the same kind of
message if the promise were true and the proof had a mistake in it. Compare that with the checker, which printed
the run:

| | What it told us about `first-fix` |
|---|---|
| Lean, after a failed proof | This proof does not work. |
| The checker | Here is the run. The model was 50% sure of reply 3, and reply 4 was sent. |

This is why the proposal runs the checker first.

**The two work well together.** Once the checker has printed a bad run, Lean can use it.
`first_fix_breaks_the_promise` gives Lean that same model: 25% sure of replies 1 and 2, and 50% sure of reply 3. Lean
then accepts, as a proof, that `first-fix` does not keep its promise.

## Lean also backs up the checker

The checker tries five answers: 0.25, 0.5, 0.65, 0.8 and 0.9. A real model could say 0.83, or 0.7142. Is it safe to
skip those?

`kinds_are_enough` says yes. If two answers are on the same side of the bar, and both mean yes or both mean no, the
procedure does the same thing with them. So one answer of each kind is enough. This is proved here for `after` and
`first-fix`. The proposal would prove it once for every AIP procedure.

## What it cannot do

- **Check the real procedure.** The Lean file is a copy of the procedure's rules, written by hand. If the copy is
  wrong, the proof is about the wrong thing. The proposal has `aip` write the copy from the compiled procedure, and
  check that they match.
- **Check the AIP engine.** The proof is about the rules. The checker runs the real engine.
- **Judge the model.** A proof shows that only a judged reply is sent. It cannot show that the judgement was right.
- **Come for free.** Someone had to find the reason and write it in Lean. That is why it is the second step.
