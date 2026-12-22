/-!
# The check-and-fix loop, for every cap, every bar and every answer

The procedures of `examples/formal-verification`, copied into Lean by hand. `aip verify --prove`, as
docs/formal-verification.md proposes it, would write this part from the compiled graph.

A probability is a whole number of hundredths, so 80 means 0.80. The theorems use only `<` and `≤`, so
finer steps would change nothing.
-/

namespace SendReply

/-- What the run knows at the end of a try. Replies are numbered: 1 is the draft, and each fix adds one. -/
structure State where
  reply  : Nat   -- the reply there is now
  judged : Nat   -- the last reply the model judged; 0 when it has judged none
  answer : Nat   -- how sure the model was that the judged reply is good

/-- `Loop revise Until check.ok With Probability_Above bar, At_Most tries, Else_Exit`.
`model n` is the model's answer about reply `n`. It can be any function at all. -/
def revise (bar : Nat) (model : Nat → Nat) : (tries : Nat) → State → State
  | 0, s => s                                             -- no tries left: Else_Exit
  | tries + 1, s =>
    if bar < model s.reply then
      { s with judged := s.reply, answer := model s.reply }   -- good enough: the loop ends here
    else
      revise bar model tries
        { reply := s.reply + 1, judged := s.reply, answer := model s.reply }   -- `fix` wrote a new reply

inductive Outcome where
  | sent (reply judged answer : Nat)
  | askedAPerson

/-- A run of the loop, from the draft. -/
def loop (bar tries : Nat) (model : Nat → Nat) : State :=
  revise bar model tries { reply := 1, judged := 0, answer := 0 }

/-- `first-fix`: send when the last answer is true, which is 50 or more. -/
def firstFix (bar tries : Nat) (model : Nat → Nat) : Outcome :=
  let s := loop bar tries model
  if 50 ≤ s.answer then .sent s.reply s.judged s.answer else .askedAPerson

/-- `after` and `twenty-tries`: send when the last answer clears the loop's own bar. -/
def after (bar tries : Nat) (model : Nat → Nat) : Outcome :=
  let s := loop bar tries model
  if bar < s.answer then .sent s.reply s.judged s.answer else .askedAPerson

/-- The promise: a reply is sent only if the model judged that exact reply, and was sure enough. -/
def Kept (bar : Nat) : Outcome → Prop
  | .sent reply judged answer => judged = reply ∧ bar < answer
  | .askedAPerson => True

/-- The reason it works: when the last answer clears the bar, `fix` has not run since. -/
theorem revise_judged_the_reply (bar : Nat) (model : Nat → Nat) (tries : Nat) (s : State)
    (h : bar < s.answer → s.judged = s.reply) :
    bar < (revise bar model tries s).answer →
      (revise bar model tries s).judged = (revise bar model tries s).reply := by
  induction tries generalizing s with
  | zero => exact h
  | succ tries ih =>
    unfold revise
    split
    · intro _; rfl
    · next notSure => exact ih _ (fun sure => absurd sure notSure)

/-- **The promise holds** for every bar, every cap and every answer the model can give. -/
theorem after_keeps_the_promise (bar tries : Nat) (model : Nat → Nat) :
    Kept bar (after bar tries model) := by
  unfold after
  dsimp only
  split
  · next sure =>
    exact ⟨revise_judged_the_reply bar model tries _ (fun h => absurd h (Nat.not_lt_zero _)) sure, sure⟩
  · trivial

/-- `twenty-tries`, the version the checker cannot finish: a bar of 80 and a cap of 20. -/
theorem twenty_tries_keeps_the_promise (model : Nat → Nat) : Kept 80 (after 80 20 model) :=
  after_keeps_the_promise 80 20 model

/-- **`first-fix` does not keep it.** This is the run the checker printed: a cap of 3, and a model that is
25% sure of replies 1 and 2, and 50% sure of reply 3. -/
theorem first_fix_breaks_the_promise : ¬ ∀ model, Kept 80 (firstFix 80 3 model) := by
  intro h
  have sentUnjudged := (h (fun n => if n = 3 then 50 else 25)).1
  exact absurd sentUnjudged (by decide)

/-! ## Why the checker may try only a few answers -/

/-- Two answers are the same kind when the procedure cannot tell them apart: the same side of the bar, and
both true or both false. -/
def SameKind (bar a b : Nat) : Prop := (bar < a ↔ bar < b) ∧ (50 ≤ a ↔ 50 ≤ b)

/-- What the run did, without the exact probability. -/
def Outcome.did : Outcome → Option (Nat × Nat)
  | .sent reply judged _ => some (reply, judged)
  | .askedAPerson => none

theorem revise_same_kind (bar : Nat) (m₁ m₂ : Nat → Nat) (same : ∀ n, SameKind bar (m₁ n) (m₂ n))
    (tries : Nat) (s₁ s₂ : State)
    (h : s₁.reply = s₂.reply ∧ s₁.judged = s₂.judged ∧ SameKind bar s₁.answer s₂.answer) :
    (revise bar m₁ tries s₁).reply = (revise bar m₂ tries s₂).reply ∧
      (revise bar m₁ tries s₁).judged = (revise bar m₂ tries s₂).judged ∧
      SameKind bar (revise bar m₁ tries s₁).answer (revise bar m₂ tries s₂).answer := by
  induction tries generalizing s₁ s₂ with
  | zero => exact h
  | succ tries ih =>
    obtain ⟨reply, _, _⟩ := h
    have k := same s₂.reply
    unfold revise
    rw [reply]
    by_cases sure : bar < m₁ s₂.reply
    · rw [ite_eq_left sure, ite_eq_left (k.1.mp sure)]
      exact ⟨rfl, rfl, k⟩
    · rw [ite_eq_right sure, ite_eq_right (fun c => sure (k.1.mpr c))]
      exact ih _ _ ⟨rfl, rfl, k⟩

/-- **One answer of each kind is enough.** Answers of the same kind lead to the same outcome, in both
versions, so a checker that tries one answer of each kind has tried them all. -/
theorem kinds_are_enough (bar tries : Nat) (m₁ m₂ : Nat → Nat) (same : ∀ n, SameKind bar (m₁ n) (m₂ n)) :
    (after bar tries m₁).did = (after bar tries m₂).did ∧
      (firstFix bar tries m₁).did = (firstFix bar tries m₂).did := by
  obtain ⟨reply, judged, sure, yes⟩ :=
    revise_same_kind bar m₁ m₂ same tries ⟨1, 0, 0⟩ ⟨1, 0, 0⟩ ⟨rfl, rfl, Iff.rfl, Iff.rfl⟩
  constructor
  · simp only [after, loop, sure]
    split <;> next h => simp [Outcome.did, reply, judged, h]
  · simp only [firstFix, loop, yes]
    split <;> next h => simp [Outcome.did, reply, judged, h]

end SendReply
