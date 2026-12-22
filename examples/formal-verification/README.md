# Two ways to check a promise

An AIP procedure can compile, pass its tests and still do something its author never wanted. These two
examples show two ways to find that out before it runs for real. They go with the proposal in
[`docs/formal-verification.md`](../../docs/formal-verification.md).

Both use the same small procedure. An agent drafts a reply to a customer, a decision model judges it, and the
agent fixes it until the model is sure enough. The author's promise is: **a reply is sent only if the model
judged that exact reply, and was more than 80% sure that it is good.**

| Example | What it shows | What it needs |
|---|---|---|
| [`python-checker/`](python-checker/README.md) | **The value of a checker.** It tries every kind of run, finds the mistake in two versions, prints the exact run that goes wrong, and passes the third. | This repository. It takes less than a second. |
| [`lean/`](lean/README.md) | **The value of Lean.** Change one number in the third version and the checker can no longer finish. A Lean proof covers that number and every other one. | This repository, and [Lean](https://lean-lang.org/) to check the proof yourself. |

**Start with the checker.** It finds mistakes and shows them to you. Lean is for the step after that: being
sure there are none left when there are too many runs to try.

| | Python checker | Lean |
|---|---|---|
| When the promise is broken | Prints the run that breaks it | Says the proof failed, which is not the same thing |
| When the promise holds | Certain, if every run was tried | Certain, for every size at once |
| When there are too many runs | Says that it did not finish | Still works |
| Who writes what | The promise, as three lines of JSON | The promise and its proof, in Lean |
| What it runs on | The real AIP engine | A copy of the procedure's rules, written in Lean |

Neither one can say whether the model judged a reply correctly.

`aip verify` does not exist yet. `python-checker/check.py` is a small prototype of it, and the Lean files were
written by hand.

## Run the procedure with a real decision model

Neither example needs a model or a key. To run the procedure itself, `judge` needs a decision model. AIP uses
TypeSafe's model, Jev, unless you name another endpoint.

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
aip run ./examples/formal-verification/python-checker/after --inputs '{"message": "Where is my order?"}'
```

The run pauses at `draft` and prints a `run_id`. You play the agent and write the reply:

```bash
aip resume <run_id> --answers '{"reply": "Sorry for the wait. Your order is on its way."}'
```

Jev judges the reply. The run then finishes, or it pauses at `fix` for a better reply. `aip runs <run_id>`
shows each step and how sure the model was.

An agent with the `aip` skill can do the writing instead. Ask it: "Use the aip skill to run
./examples/formal-verification/python-checker/after for the message 'Where is my order?'"

**To see the mistake for yourself,** run `before` and answer every pause with a rude reply, such as
`{"reply": "No."}`. If Jev rejects the first three, the fourth is sent and nothing has judged it. Do the same
with `after`, and the run stops at `ask_person`.
