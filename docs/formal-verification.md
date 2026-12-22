# Proposal: check an AIP procedure before it runs

## Overview

**Goal:** Let authors check that a procedure keeps its promises before it runs for real, and make sure AIP
does exactly what its spec says.

**Checker first, Lean second.** Both parts start with something small that needs nothing installed.

1. **`aip verify`, a checker written in Python.** It tries every kind of run a procedure can have, on the real
   engine. If a promise can be broken, it prints the run that breaks it.
2. **[Lean](https://lean-lang.org), an optional extra.** Lean is a programming language that can also check
   mathematical proofs. It covers what the checker cannot finish: every loop limit, every bar and every list
   length at once.

**The flow stays the same.** Authors still write, compile and run a procedure as they do today. Checking is an
extra step that people can choose to add.

### Why do this

- **A procedure can compile and still do the wrong thing.** The compiler checks that steps fit together. It
  does not know that a reply must be judged before it is sent.
- **Tests cover the cases someone thought of.** The mistakes that get through are in the other ones.
- **The engine can differ from the spec.** The spec is in English and the engine is in Python. People compare
  the two by hand, so small differences get through.
- **AIP suits this.** The language is small. It has no expressions, every loop has a limit, and only answers
  decide where a run goes next. So a program can list every kind of run.

### See two examples

[`examples/formal-verification`](../examples/formal-verification/README.md) has two examples that you can run
today. Both use the same small procedure: an agent writes a reply, a decision model judges it, and the agent
fixes it until it passes.

| Example | What it shows |
|---|---|
| [Python checker](../examples/formal-verification/python-checker/README.md) | The procedure compiles, but it can send a reply that nothing judged. The checker finds that in less than a second and prints the run. It finds that the obvious fix is wrong too, and it passes the right one. |
| [Lean](../examples/formal-verification/lean/README.md) | Change the loop's limit from 3 to 20, and there are more than a trillion runs to try. The checker says that it did not finish. A short Lean proof covers 20 and every other limit. |

### What it adds

- **For procedure authors:** An optional command, `aip verify`, with nothing extra to install.
- **For users:** A better tested engine, with nothing to learn.
- **For maintainers:** A test suite that shows which spec rules are covered.
- **For people building another engine:** A shared set of JSON tests that shows whether it follows the spec.

### What stays the same

- **Commands:** `aip compile` and `aip run` work as they do now.
- **Language:** Checking adds no keywords and no syntax. This work may suggest corrections to the spec. Those
  follow the normal process for a language change.
- **Bundles:** Existing bundles keep their contents and their ids.
- **Dependencies:** The Python package gains none.

### Status

- **Stage:** This is a proposal, written on 2026-12-18 against release 0.9.2 and revised on 2026-12-21. The
  commands, folders and files it describes do not exist yet.
- **What exists:** The two examples.
  [`check.py`](../examples/formal-verification/python-checker/check.py) is a small prototype of the checker,
  about 280 lines long. Lean 4.37.1 has checked the proofs in the Lean example. The Lean code shown
  on this page is a sketch that Lean has not checked.
- **Bug fixes:** The two problems in release 0.9.2 that this page describes have fixes in a separate change.
- **What is needed:** The AIP team needs to answer the four questions in [Decisions needed](#decisions-needed).

## How it works

The proposal has two parts.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/formal-verification-pipeline-dark.svg">
  <img src="figures/formal-verification-pipeline-light.svg" alt="Two tracks. Procedure track: the compiled graph goes to the Python checker, which gives a result: the run that breaks a promise, or a certificate. A dashed branch goes from the checker to an optional Lean proof and on to the result. Language track: specification, Lean semantics, conformance suite, implementations. Every Lean proof imports the Lean semantics.">
</picture>

- **Procedure track:** This checks one procedure. It asks, "Does my procedure keep its promises?" It runs only
  when an author asks. It starts with the checker, and Lean is optional.
- **Language track:** This checks AIP itself. It asks, "Does the engine do what the spec says?" It produces JSON
  test cases when the language changes, and CI runs them on every change.

The procedure track does not wait for the language track. The checker needs no Lean at all.

These terms appear in the rest of the document.

- **Promise:** Something an author wants to be true in every run, such as "a reply is sent only after it is
  judged".
- **Checker:** The Python program that tries every kind of run.
- **Certificate:** A JSON file that lists what was checked or proved about one bundle.
- **Semantics:** The exact meaning of each AIP rule, written in Lean.
- **Theorem:** A statement that Lean has proved for every possible case.
- **Conformance suite:** The set of test cases that every AIP engine must pass. It is also called a technology
  compatibility kit, or TCK.

## How it stays optional

`aip verify` reads the bundle and writes a separate file. The normal path never reads that file.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/formal-verification-optional-dark.svg">
  <img src="figures/formal-verification-optional-light.svg" alt="The existing path runs from the folder through aip compile, the bundle and aip run to the record. A dashed branch leaves the bundle for aip verify, which also reads the promises in an optional verify folder, and ends at a report. Lean is needed only for proofs. No arrow returns to the existing path.">
</picture>

### Five levels

Each person or team picks a level. Each level is useful without the ones above it.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/formal-verification-adoption-dark.svg">
  <img src="figures/formal-verification-adoption-light.svg" alt="A staircase of five levels: nothing, conformance, checked promises, proofs and team policy, with the people each one concerns.">
</picture>

| Level | What someone does | What they install | What they get |
|---|---|---|---|
| 0. Nothing | They write, compile and run as they do now. | Nothing | The same AIP, with a better tested engine. |
| 1. Conformance | The project's CI runs the JSON cases. | Nothing new | Evidence that the engine follows the rules. |
| 2. Checked promises | An author picks promises in `verify/promises.json` and runs `aip verify`. | Nothing | The run that breaks a promise, or the news that no run does. |
| 3. Proofs | An author runs `aip verify --prove`, and can add Lean files of their own. | Lean | Proofs for every size, when there are too many runs to try. |
| 4. Team policy | A server accepts only procedures with a certificate. | Nothing, or Lean in the team's CI if the policy asks for proofs | A check on every published procedure. |

- **Default:** Level 0 is the default and stays fully supported.
- **Lean knowledge:** Only an author who writes their own proofs at level 3 needs it.

### Rules that protect the choice

Each rule can be checked by a test or by a review of the files it names.

| Rule | How to check it |
|---|---|
| `aip compile`, `aip run` and `aip verify` work without Lean. | CI runs the tests with no Lean installed. |
| Checking leaves the bundle and its id unchanged. | A test compiles a folder with and without `verify/` and compares the ids. |
| Checking adds no keyword and no syntax. | `keywords.py` and the parser stay unchanged. |
| The engine ignores certificates. | A test checks that `src/aip/model/` never imports the verify module. |
| AIP looks for Lean only during `aip verify --prove`. | A missing Lean gives a one-line install hint. |
| The Python package gains no dependency. | The dependency list in `pyproject.toml` stays unchanged. |
| A missing certificate causes no warning. | `aip compile` and `aip info` say nothing about it. |

The bundle rule already holds. A `verify/` folder was added to `dynamic-policy` as a trial, and the bundle id
stayed the same.

### Contributors do not need Lean

- **Changing a rule:** A contributor changes the spec and the engine as they do today.
- **Pending list:** They add the affected cases to `tck/pending.json`, with the rule's id and a short
  reason. The tests then skip those cases and report them as skipped.
- **Follow-up:** Someone who knows Lean updates the semantics later and clears the list.
- **Keeping the list honest:** CI prints the number of pending cases on every run. The release notes list
  them, so everyone can see which rules are unchecked.
- **The JSON cases:** They run in pytest with the other tests, on Linux and on Windows.
- **The Lean job:** It creates the run cases again and compares them with the saved ones. This catches a
  case that someone edited by hand to match the engine. The job is required only when a pull request
  changes `formal/` or a saved run case. CI installs Lean for it.

`AGENTS.md` has a table of places to change when a run's behaviour changes. It gains one row: the Lean
rule, or an entry in `tck/pending.json`.

### A team can choose to require it

- **Setting:** A server operator can set `require_certificate` to `checked` or `proved`. It is off by default.
- **Effect:** The server then refuses to publish a bundle that has no accepted certificate.
- **Scope:** The setting affects publishing only. Local runs keep working.
- **Who checks:** The team's own CI runs `aip verify`, and the server accepts certificates only from that CI.
  The server itself never runs the checker or Lean.

## Part 1: check one procedure

### What `aip verify` does

`aip verify` takes a procedure's folder. A bundle does not contain the `verify/` folder, so the folder is needed
to find the promises.

1. **Compile:** It builds the graph in the same way as `aip compile`.
2. **Find the kinds of answer:** It reads every bar in the procedure. With a bar of 0.8, the procedure can tell
   five kinds of yes-or-no answer apart: below 0.5, exactly 0.5, between 0.5 and 0.8, exactly 0.8, and above 0.8.
   An answer turns from no to yes at 0.5.
3. **Try every run:** It runs the procedure on the real engine, once for every combination of those kinds. All
   the answers are made up. It calls no model, asks no agent and starts no script.
4. **Check the promises:** It checks each promise on each run, and keeps the shortest run that breaks one.
5. **Record:** It writes the results to `<name>.cert.json` in the current folder. The `-o` option chooses another
   place.

This is what the prototype prints for the first version of the example. The full output is in the
[example](../examples/formal-verification/python-checker/README.md).

```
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
```

The last line is the mistake. The model judged replies 1, 2 and 3, and reply 4 was sent.

**Why it can try them all:** Only answers change the path of a run, and every loop has a limit. A promise looks
only at steps that already ran, so a run that stops early because a script or a model failed cannot break one
that the longer run keeps.

**When it cannot:** The number of runs grows quickly with the loop limits and with the length of a list. The
checker stops at a set number of runs and a set list length, and says so. It never reports a promise as kept in
every run when it did not try every run.

### Ready-made promises

An author picks a promise and fills in the names, in `verify/promises.json`. This needs no Lean and no code.

| Promise | Exact meaning |
|---|---|
| **Before** (`first`, `then`) | Every time `then` runs, `first` has already run in the same run. |
| **Only if** (`step`, `answer`, `is`, `probability_above`) | Every time `step` runs, the most recent `answer` has the value `is`. If a bar is given, that answer's probability is above the bar, and equal is not enough. With no answer yet, the promise is broken. With a bar and no probability, it is broken too. |
| **Last judged** (`step`, `key`, `judge`) | Every time `step` runs, `judge` has already run, and the `key` that `step` reads is the same value that `judge` read last. |

```json
{"promises": [
  {"before": {"first": "judge", "then": "send"}},
  {"only_if": {"step": "send", "answer": "check.ok", "is": true, "probability_above": 0.8}},
  {"last_judged": {"step": "send", "key": "reply", "judge": "judge"}}
]}
```

These rules apply to all three.

- **"Already" follows the record:** Steps count in the order the run's history lists them. The passes of a `For`
  count in list order, even when a batch runs them at the same time.
- **Every time means every time:** A step in a loop is checked on each pass.
- **A wrong name is an error:** A promise about a step or a key that does not exist is refused. Otherwise a
  spelling mistake would look like a promise that holds.
- **A step that never runs is reported:** A promise about it holds, but only because nothing happened.

**Which one to pick:** In the example, **Before** holds in all three versions, the broken ones too. The model
did judge something before `send`. It just was not the reply that was sent. **Only if** without the bar finds the
mistake in `before` and misses the one in `first-fix`. **Last judged**, or **Only if** with the bar, finds both.

**What a proof of them has to follow:** The order of the steps is not enough. In the fixed version, the graph
still has a path from `judge` to `fix` to `send`. Only the answers rule it out: if the last answer clears the bar,
the loop stopped before `fix` ran. So the checker and the proofs must both follow the answers as well as the
order of the steps.

### What a result means

The checker and Lean answer different questions, so each result has its own exit code.

| Exit code | Meaning |
|---|---|
| 0 | Every promise holds in every run, because every run was tried or because Lean proved it. |
| 1 | **A promise is broken.** The run that breaks it is printed. |
| 2 | The folder could not be checked. The path is missing, the procedure does not compile, or `promises.json` has a mistake. |
| 3 | **Not settled.** No broken promise was found, but not every run was tried. |

These four are the only codes without `--prove`. With it, there are four more.

| Exit code | Meaning |
|---|---|
| 4 | **Not proved.** Lean did not accept a proof. The promise may still be true. |
| 5 | Lean is not installed. |
| 6 | Lean and the AIP compiler disagree about the graph. This is a bug in AIP, and the message asks the author to report it. |
| 7 | Lean could not finish. For example, a download failed or a file in `verify/` has an error. |

**"Not proved" is not "broken".** A failed proof says that this proof did not work. The promise may be false, or
it may be true and need a better proof. Lean does not go and find the bad run. That is the checker's job, so
`aip verify --prove` always runs the checker first. If the checker finds a broken promise, it prints the run and
never starts Lean.

### Example: a gap in an AIP example

`dynamic-policy` takes a task and a list of policies. It checks the work against each policy and revises it when
a check fails.

1. **The promise:** "The work I return is the last work that was checked."

   ```json
   {"promises": [{"last_judged": {"step": "end", "key": "work", "judge": "check"}}]}
   ```

2. **The tests:** All 444 sequences of yes and no for one, two and three policies were run on the real engine. 73
   runs finished, and all of them kept the promise. The other 371 stopped at the loop limit, as designed.
3. **The gap:** Those tests did not include an empty list of policies. With an empty list, the loop has nothing
   to check, so in release 0.9.2 the procedure returns **unchecked** work.
4. **The checker finds it.** Lists of any length include the empty one, so the checker starts there. The prototype
   printed this in about 0.2 seconds, for lists of up to one item:

   ```
   dynamic-policy: 86 runs, with the model's answers at 0.25, 0.5, 0.6, 0.7, 0.85
     BROKEN  end uses the last work that check saw  (1 run)
     not every run was tried: lists of at most 1 items
     the shortest run that breaks the first one:
       draft       read task 1, 0 policies    gave work 1
   ```

5. **The fix:** The separate change sends an empty list back to the requester, who can agree to unchecked work. The
   promise then has to say so too. The promise as written is still broken, because the requester's yes is not a
   check.

### Proofs with Lean

`aip verify --prove` runs the checker and then asks Lean about every promise that is still open. An author
would use it for one of these reasons.

- **Too many runs:** The loop limits are too large to try every run.
- **Every list length:** The checker covers lists up to a set length. A proof covers all of them.
- **A family of procedures:** The same proof can cover every limit and every bar, so changing one of them needs no
  new check.

It adds these steps.

1. **Translate:** It places the graph in a Lean file.
2. **Check the translation:** Lean prints the graph back, and `aip` compares it with the original. This makes sure
   the proof is about the right procedure.
3. **Check the graph:** Lean runs a check called `wellFormed`. When it passes, the general proofs from
   [Part 2](#what-lean-proves-about-the-language) apply to this procedure.
4. **Prove the promises:** Lean checks a proof of each open promise, and of any promise the author wrote in Lean.

**Who writes the proofs:** The Lean library would try to prove the three ready-made promises by itself. It will
not always succeed, because a proof needs the reason the promise holds, and that differs between procedures. When
it fails, the result is exit code 4, and an author who knows Lean can write the proof.

**What it looks like:** The [Lean example](../examples/formal-verification/lean/README.md) has a real one. The
reason takes one line of English: "when the last answer clears the bar, `fix` has not run since". Lean checks that
this stays true through every try, for any number of tries.

**Lean also backs up the checker.** The checker tries one answer of each kind. For example, it tries 0.9 and treats
it as every answer above 0.8. A theorem called `kinds_are_enough` says that this is safe. The Lean example proves
it for one procedure, and Part 2 would prove it for the whole language. Until then it is an assumption, and the
certificate says so.

**What the graph check is worth:** The compiler already rejects most bad procedures, so nearly every procedure that
compiles will pass. The check is a second opinion on the compiler. The project's Lean job runs it on every example,
so authors should rarely see exit code 6.

### The certificate

```json
{
  "bundle_id": "3f9a…",
  "language_version": "0.9",
  "aip_version": "0.10.0",
  "promises_sha256": "b71c…",
  "promises": [
    {"promise": "before(judge, send)", "result": "checked", "runs": 85},
    {"promise": "last_judged(send, reply, judge)", "result": "proved", "axioms": ["propext"],
     "statement": "…", "assumes": []}
  ],
  "lean": {"toolchain": "leanprover/lean4:…", "semantics_version": "0.9.0", "graph": "well_formed"},
  "always_assumed": [
    "one answer of each kind is enough",
    "the model and the agent return answers of the declared type",
    "the model gives the same answer alone and in a batch"
  ]
}
```

- **`bundle_id`:** The exact bundle that was checked. Editing the procedure creates a new bundle, which needs a new
  certificate.
- **`result`:** `checked` means that every kind of run was tried. `proved` means that Lean accepted a proof. `open`
  means that no broken promise was found but not every run was tried, and the entry then says how far the checker got.
  A reader must be able to tell the three apart.
- **`promises_sha256`:** A hash of the `verify/` folder.
- **`lean`:** This is there only when Lean was used.
- **`statement`:** What was proved, as Lean prints it. A name can promise more than the theorem proves, so readers
  need the full statement.
- **`assumes`:** The conditions the proof depends on, such as "policies is not empty". `aip verify` takes them from
  the statement, so an author cannot leave one out.
- **`always_assumed`:** The conditions that every certificate depends on.
- **`axioms`:** The basic facts the proof relies on. Lean has three standard ones, called `propext`,
  `Classical.choice` and `Quot.sound`. Seeing them is normal. `aip verify` refuses a proof that uses any other. One
  example is `sorryAx`, which marks an unfinished proof.

**Trust:** Anyone can edit a JSON file, so a certificate is only as good as its source.

- **Checking a procedure you trust:** Run `aip verify` again on its folder.
- **Checking a stranger's folder:** The checker starts no script and reads only JSON from `verify/`. Lean is
  different. Lean files can run code while Lean checks them, so use `--prove` on a stranger's folder only inside a
  sandbox.
- **Servers:** A server accepts certificates only from a CI system it trusts. It never checks anything itself.
  [`server-design.md`](server-design.md) says the server never runs a step, a script or a model, and this keeps to
  the same idea.

## Part 2: check that AIP follows its spec

The checker uses the real engine. If the engine is wrong, the checker is wrong in the same way. This part checks
the engine.

**The idea:** Write the spec's rules once more, in Lean. People choose the situations to test, and Lean works out
the correct result for each one. The Python engine must give the same results. Another project already works this way:
see [Evidence from a similar project](#evidence-from-a-similar-project).

### Example: a real bug in the engine

This bug was in release 0.9.2. It made the engine accept an answer that the spec says to reject.

#### Background: what a decision model returns

- **Decision model:** A small, fast model that answers a fixed question. The
  [README](../README.md) also calls it a System One model, after the quick, intuitive kind of thinking.
- **Labels:** The answers the model may choose from. Here they are `angry` and `calm`.
- **Probability:** A number from 0 to 1 for each label. It shows how likely the model thinks that label
  is. In this example the numbers add up to 1.
- **Bar:** A minimum that the author sets. The probability must be above the bar for the answer to
  count.

#### The line in the procedure

A step called `triage` asks the model for the tone of a customer message. A later `Aggregate` step, called
`summarize`, checks the answer with this line.

```
not_angry: All triage.tone != angry With Probability_Above 0.58
```

Read it from left to right.

- **`not_angry`:** This is the name of the result. The result is true or false.
- **`All`:** Every answer checked must pass. This example checks one answer.
- **`triage.tone`:** This is the answer to check. It is the `tone` answer from the `triage` step.
- **`!= angry`:** This is the test. `!=` means "is not", so the test is "the tone is not angry".
- **`With Probability_Above 0.58`:** This is the bar. The probability of "not angry" must be more than
  0.58.

In plain English: "Set `not_angry` to true only if the model is more than 58% sure that the customer is
not angry."

#### What went wrong

1. **The model answers.** It gives `angry` 0.42 and `calm` 0.58.
2. **The engine works out "not angry".** The spec defines `!= angry` as 1 minus the `angry` number, so the
   same rule works for any number of labels. The exact answer is 1 − 0.42 = 0.58.
3. **The spec requires the answer to be above the bar.** The probability is 0.58 and the bar is 0.58. The
   two are equal, so the result should be **false**.
4. **The engine gets a slightly different number.** Computers store most decimals as close
   approximations. Python's answer to `1 - 0.42` is 0.5800000000000001.
5. **The engine returns the wrong result.** Its number is a tiny bit above 0.58, so it returns **true**.
6. **The procedure continues on a weak answer.** The author set the bar to stop exactly this.

The project had a test for an answer exactly at the bar. That test did not use `!=`, so no subtraction
happened and the test passed.

#### How the suite would catch it

1. **A maintainer writes the rule in Lean.** The rule is "the probability must be above the bar", using exact
   decimals.
2. **The maintainer chooses the situations.** A small generator tries every hundredth from 0 to 1, with the bar at
   exactly the same number. All of them are needed, because the bug shows up for only 20 of the 101 values.
3. **Lean works out the correct result.** For every one of these cases the result is false.
4. **The Python engine runs the same cases.** Version 0.9.2 returns true for 20 of them.
5. **The test fails.** The team sees the bug before the release.

**The value:** This bug was found because someone happened to read the spec next to the code. With the suite, CI
would make that comparison on every change.

**Why the checker from Part 1 is not enough here:** It runs the engine and trusts what the engine says. A rule
written somewhere else is needed to say that the engine is wrong.

### Compiler tests

These tests check that the compiler accepts good files and reports the right error for bad ones. They
need no Lean.

- **What exists today:** The spec lists 44 diagnostic codes. `tests/test_check.py` has 56 cases that cover
  43 of them. The last one, `syntax_error`, has its own test in the same file.
- **What changes:** The cases move from Python to JSON. Any other AIP compiler can then use them.
- **What a case holds:** A source file and the diagnostic it must produce.

```json
{
  "id": "compile/unknown-step",
  "language_version": "0.9",
  "rule": "unknown_step",
  "source": "compile/unknown-step.aip",
  "expect": {"code": "unknown_step", "severity": "error", "line": 3, "column": 47, "step": "t"}
}
```

- **One mistake per case:** Some compilers stop at the first error. A file with two mistakes could fail a
  correct compiler that reports the other one.
- **Work needed:** 50 of the 56 cases already report one diagnostic. The other six report two.
- **The six cases:** The spec says that a finding which is only the result of another one is not reported.
  Someone must compare each of the six with that rule. Some may turn out to be compiler bugs. The others
  need a smaller source file.

### The rules in Lean

The semantics are a small AIP engine written in Lean. They work one event at a time. An event is
something that moves a run forward.

- **Start:** The run opens with its inputs and a batch size.
- **Answer:** A model, an agent or a script replies. The reply is a value or an error.
- **Retry:** The client asks to run a failed step again.

After each event, the run is waiting for an answer, finished or failed. The Python engine has the same
shape, with `start`, `resume` and `retry`.

```lean
-- A sketch. It has not been checked by Lean.
inductive Event where
  | start  (inputs : State) (batch : Nat)
  | answer (replies : List (CallSite × Reply))
  | retry

def step   (g : Graph) (run : RunState) (e : Event) : RunState
def replay (g : Graph) (events : List Event) : RunState
```

Here is how to read it.

- **`CallSite`:** This says which step is asking, in which loop pass, and on which attempt.
- **`Reply`:** This is one answer, or one error.
- **`step`:** This takes a graph, a run and one event. It returns the run after that event.
- **`replay`:** This applies a list of events in order.
- **One answer event, many replies:** The engine can send a whole batch of questions in one model call.
  The replies arrive together, or the whole call fails.

This design has two benefits.

- **One definition, two uses:** Lean can run the rules to work out expected results. Lean can also prove
  facts about the same rules.
- **Any model, agent or script:** A proof covers every possible list of events, so it holds whatever the
  model says.

#### Open questions in the spec

Writing exact rules shows where the spec needs more detail. These questions came up during this work.

- **Bars:** The spec should say that bars compare exact decimal values. This covers `Probability_Above`
  and `Confidence_Below`.
- **Meaning of `!=`:** The spec describes it in two ways. One is "1 minus the label's probability". The
  other is "add up every other label". They differ when the probabilities do not add up to 1. With three
  labels at 0.33 each, the first gives 0.67 and the second gives 0.66. The engine uses the first.
- **Odd model answers:** The engine accepts probabilities that do not add up to 1. It also accepts a
  `value` that is not the most likely label. The spec should say whether this is allowed.
- **Rounding:** The engine rounds some confidence values to six decimal places. The spec should say where
  rounding applies.
- **Empty lists:** `All` over an empty list returns true in the engine. The spec should say so.

Questions like these go in `tck/open-questions.md`. A test that depends on an open question names the
answer it assumes. An engine that uses a different answer skips that test. The list shrinks as the team
updates the spec.

### What Lean proves about the language

These facts are proved once. They then hold for every valid procedure.

| Theorem | What it means | Source |
|---|---|---|
| `ends_within_bound` | After each event, the run stops within a known number of steps. | spec 2.6 |
| `reads_are_defined` | Every step before `End` finds the values it reads. | spec 2.2 |
| `no_double_write` | Outside a loop, a run writes each key at most once. Inside loops, one pass of the innermost loop writes it at most once. | spec 2.3 |
| `bars_fail_closed` | An answer at or below its bar never helps a check pass. | spec 2.5 |
| `batch_invariant` | A completed run gives the same result at every batch size, if the replies are the same. | runtime.md, Batching |
| `kinds_are_enough` | Two answers on the same side of every bar, with the same value, send the run the same way. | spec 2.5, and the checker in Part 1 |

- **Retries:** A client can retry as often as it likes, so a whole run has no fixed limit. `ends_within_bound`
  therefore covers the work after each single event.
- **Failed and paused runs:** `batch_invariant` covers completed runs only. When a pass fails, a larger batch may
  already have run later passes. The record is then longer, and `runtime.md` allows this.
- **Real models:** Lean cannot show that a model gives the same answer alone and in a batch. That stays an
  assumption, and the certificate says so.

### The conformance suite

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/formal-verification-tck-dark.svg">
  <img src="figures/formal-verification-tck-light.svg" alt="On the left, maintainers with Lean run a small procedure through the Lean interpreter to produce case.json, which is committed. On the right, any CI replays the case through an adapter and the engine and compares the outcome, which either agrees or differs.">
</picture>

1. **Choose:** A person or a generator picks a small procedure, its inputs and its answers.
2. **Work out the result:** The Python compiler produces the graph. Lean replays the events on that graph
   and writes the expected result to a JSON file.
3. **Review:** A person compares each new case with the spec rule it tests.
4. **Commit:** The JSON file goes into the repository.
5. **Replay:** CI runs the case on the Python engine. This step needs no Lean.
6. **Compare:** A different result fails the test.

Creating a case needs both Python and Lean. Running a saved case needs only Python.

This is the case for the bug in the example.

```json
{
  "id": "aggregate/not-equal-exactly-at-bar",
  "language_version": "0.9",
  "semantics_version": "0.9.0",
  "rule": "AIP-AGG-001",
  "source": "aggregate/not-equal-exactly-at-bar.aip",
  "events": [
    {"start": {"inputs": {"text": "Why was I charged twice?"}, "batch": 1}},
    {"answer": [
      {"step": "triage", "passes": [], "attempt": 0,
       "give": {"tone": {"value": "calm", "confidence": "0.16",
                         "probabilities": {"angry": "0.42", "calm": "0.58"}}}}
    ]}
  ],
  "expect": {
    "status": "done",
    "trace": ["start", "triage", "summarize", "end"],
    "result": {"summary": {"not_angry": {"value": false}}}
  }
}
```

- **`events`:** What happens during the run, in order. The answers replace a real model, agent or script.
- **`semantics_version`:** The version of the Lean rules that produced the case. The language version is
  too broad for this, because a small addition to the language can ship without changing it.
- **`rule`:** The id of the spec rule being tested. `tck/rules.json` lists the rules covered so far, so the
  team can see which ones have no test.
- **`expect`:** The correct outcome, written by Lean. Its contents depend on how the run stops.

| `status` | What `expect` holds |
|---|---|
| `done` | The result, and the steps that ran. |
| `paused` | The tasks that are waiting, each with its step and loop pass. |
| `failed` | The kind of error, the step and loop pass where it happened, and whether a retry is allowed. |

These rules decide whether an engine's outcome matches.

- **Steps in a loop:** A `trace` entry for a loop step is an object that also holds its loop passes. The
  entry for a finished loop holds the reason it stopped.
- **Numbers:** The file stores numbers as text to keep the decimals exact. A number from the engine
  matches when it is the closest floating-point number to the expected decimal.
- **Ignored parts:** Timings and the wording of error messages are not compared.
- **Batch size:** Each case states its batch size. Failed and paused runs can differ between batch sizes,
  so each one is compared at its own size.

**Fairness:** A correct engine must always pass. A theorem called `suite_is_fair` would prove that the
suite accepts every engine that follows the rules.

**Coverage:** Testing every possible run is impossible. `dynamic-policy` has 400 possible sequences of yes and no
with three policies. With 20 policies it has about 1.15 × 10^18. The generator therefore covers every small case up
to a set size, then at least one case for each rule and each limit. Examples of limits are a bar, a loop limit and
an empty list.

### Connecting the suite to the engine

A small adapter in `tests/test_conformance.py` does this work.

- **Job:** It loads a case, gives the events to the engine and compares the outcomes.
- **Reuse:** `ScriptedResolver` and `Engine.resume` already accept prepared answers.
- **Helpful engine change:** Scripts and models cannot see the full loop position when they are called.
  Adding it would make matching simpler. It changes what a runtime must do, so it needs its own issue.
  The adapter can use the call order until then.
- **Scripts in cases:** A case uses a tiny script that prints a fixed answer. These scripts must run on
  both Linux and Windows.

**When a test fails:** The mistake may be in the engine, in the Lean rules or in the spec. The team fixes
the one that is wrong.

## What is checked, tested and assumed

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/formal-verification-trust-dark.svg">
  <img src="figures/formal-verification-trust-light.svg" alt="Three columns. Checked: the checker covers every run up to the size it states; Lean covers every size at once, shows that one answer of each kind is enough, and shows that every event ends within its bound. Tested: the Python engine follows the Lean rules, a second runtime does too, and the emitted graph matches the compiled one. Assumed: the Lean rules say what the spec means, a promise says what its author meant, a model answers the same alone or in a batch, and scripts, models and agents do good work.">
</picture>

- **Checked:** The checker tried every kind of run, up to a size it states. Lean proves facts for every size, about
  the rules written in Lean.
- **Tested:** The Python engine follows those rules. The conformance suite checks many cases, and a bug can still
  exist outside them.
- **Assumed:** The Lean rules match the English spec. Each promise says what its author meant. A model gives the same
  answer alone and in a batch. The models, agents and scripts do good work.

**Example:** The checker can show that a message labelled `angry` always goes to `escalate`. The model is still
responsible for choosing the right label.

**Wording:** A certificate should say "checked against language version 0.9". It should never say that a procedure is
"correct".

## Evidence from a similar project

Part 2 follows a method that another project already uses. The
[Agent Trajectory Interchange Format](https://docs.harborframework.com/agents/atif.md) (ATIF) is the file format that
[Harbor](https://github.com/harbor-framework/harbor) uses to record what an agent did. Like AIP's spec, it is a written
spec that many separate tools must follow. [`atif-tck`](https://github.com/jamesward/atif-tck) writes its rules in Lean
and checks tools with a shared set of test cases.

The results below come from that project's own reports. They were read for this proposal and were not run again.

| What it checked | What it found |
|---|---|
| Harbor's validator | 14 cases failed, 120 passed and 20 were skipped. |
| Its own version 1 test cases | Four broke a second rule, so they could fail a correct validator. |
| Its Lean checker against its Lean rules | Seven differences for version 1, and two checker bugs for version 2. |
| The official ATIF test files | 17 depended on a question the spec leaves open. |

**The lesson:** Each extra check found mistakes in work that people already trusted.

- **What AIP takes from it:** A list of rules with ids, a list of open questions, one mistake per test, and a proof that
  the suite is fair. Its adapter also reports "the adapter broke" separately from "the test failed". AIP needs this when
  a second engine exists.
- **What to study:** `phase2Step` in `lean/Atif/V2/Rules.lean`. It takes the current state and one event, and returns the
  next state. The `step` function in Part 2 has the same form.
- **What is new work for AIP:** ATIF tests ask whether a file is valid. AIP tests must also ask whether a run gives the
  right result. Most of the Lean code is about ATIF, so little of it can be reused. Both projects use the Apache 2.0
  licence.
- **Its limits:** Its proof of fairness trusts the Lean compiler as well as Lean's small proof checker. Its own checker
  is tested against the Lean rules on many files, and is not proved to match them.

## Where the files go

| Path | Contents | Who needs it |
|---|---|---|
| `src/aip/verify/` | The checker, the ready-made promises and the certificate. The Lean lookup and the step that places the graph in a Lean file come later. | `aip verify` |
| `verify/` in a procedure's folder | `promises.json`, and Lean files for an author's own proofs. | Authors at levels 2 and 3 |
| `tck/` | The JSON cases, their `.aip` files, `rules.json`, `open-questions.md` and `pending.json`. | Anyone with an AIP compiler or engine |
| `tests/test_conformance.py` | The adapter for the Python engine. | The project's CI |
| `formal/` | The Lean rules, the graph reader, the proofs and the case generator. | Maintainers of the Lean rules |

- **Installed package:** The checker is part of it. `formal/` and `tck/` stay out. The package already includes
  `examples/`, so an example's `verify/` folder would ship as a few small text files.
- **Source package:** It includes `tck/`, because the tests need the cases. It leaves out `formal/`.
- **First proof:** The first `aip verify --prove` downloads the Lean rules from the matching AIP release on GitHub,
  so it needs a network connection. Plain `aip verify` never uses the network.
- **Keeping Lean small:** The Lean rules use no Mathlib. Mathlib is a large library of mathematics that takes a long
  time to download and build.

## Build order

Each step is useful alone, so the team can stop after any of them.

1. **The checker.** `aip verify` with the three promises, the report and the exit codes. It needs no Lean.
2. **The compiler tests as JSON.** These need no Lean either.
3. **A Lean trial.** The rules for procedures without loops, and the suite that would have caught the bug above. The
   team then decides whether Lean finds enough to go on.
4. **The rest of the Lean work,** if the trial is worth it: loops, failures and batches, the language theorems, and
   `aip verify --prove`.
5. **The server setting,** if a team asks for it.

`AGENTS.md` keeps plans out of the repository. If the team accepts the proposal, the full list of milestones goes in
a tracking issue, each with the command that proves it is done.

## Costs and risks

**The checker**

- **A new command to maintain:** It drives the engine, so a change to the engine can need a change here. It holds no
  second copy of the rules.
- **It can take too long:** It stops at a set number of runs. The prototype tries about 770 runs a second on a laptop.
  A version that notices when two runs reach the same point, and continues only one of them, would finish many more
  procedures.
- **Labels and numbers:** The prototype makes up texts, lists and yes-or-no answers. `aip verify` must also handle a
  model that picks from labels, where the probabilities of several labels matter at once.

**Lean**

- **More to maintain:** Each change to how a run works also needs a change in Lean. At least one maintainer must know
  Lean and want this job. Without one, the pending list will grow and the suite will lose its value. The checker does
  not depend on this.
- **Lean's own size:** Lean 4.37.1 is a 690 MB download on a Mac with Apple silicon, and takes 3.3 GB on disk.
  Checking the example's proofs then takes a few seconds. An author who uses `--prove` pays for the download once for
  each Lean version. A CI job pays on each run unless it keeps a copy.
- **Lean upgrades:** A new Lean release can break old proofs. The project would pin one version and upgrade on
  purpose.
- **Mistakes in the Lean rules:** A person translates the spec by hand. A mistake there creates wrong test cases.
  Review against the spec and disagreements with the engine help to find it.
- **Time needed:** The effort is unknown. The trial in step 3 gives the first real measure. For a sense of size,
  `atif-tck` has about 7,600 lines of Lean for two versions of its format.

### Other options considered

- **Property-based tests:** A tool such as Hypothesis makes up inputs and looks for one that breaks a rule. This is a
  good option, and the cheapest. Asked about `dynamic-policy`, Hypothesis found the empty list on its first try. It
  would find the engine bug too, once someone writes the bar rule with exact decimals. It has two limits. It tries a
  sample, so a pass means "nothing found yet". And each author has to write the test. The checker does the same job
  for a procedure with no test to write, and it can say when nothing is left to try.
- **Only the checker, and no Lean:** This is a sensible place to stop, and the build order allows it. It leaves the
  engine without a second opinion, and large procedures as "not settled".
- **Lean first:** An earlier version of this proposal did this. Every author would install Lean to get any answer, and
  a failed proof would not show them the mistake.
- **TLA+:** This tool checks designs and suits the pause and batch rules. It would need a second copy of every
  procedure's rules, as Lean does, and it checks up to a fixed size, as the checker does.
- **An engine written in Lean:** This would remove the gap between the proof and the program. It would also replace the
  working Python engine and require Lean for every user.

## Decisions needed

The default applies unless someone objects.

| Question | Default |
|---|---|
| 1. Should the checker ship first, without Lean? | Yes. It finds mistakes and shows them, and authors install nothing. |
| 2. How should the spec define probabilities, bars and empty lists? | Bars compare exact decimals, for both `Probability_Above` and `Confidence_Below`. `!=` means 1 minus the label's probability, and `All` over an empty list is true, both as the engine does today. The other questions in [Open questions in the spec](#open-questions-in-the-spec) are answered before the Lean trial. |
| 3. Should `formal/` and `tck/` live in this repository? | Yes, so a rule and its tests change together. |
| 4. Who will maintain the Lean rules? | No default. The checker does not wait for this, and the Lean trial can start without it. Nothing after the trial starts until someone agrees. |
