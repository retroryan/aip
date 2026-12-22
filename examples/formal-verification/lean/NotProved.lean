import SendReply

/-! What a failed proof looks like. This is the proof of `after_keeps_the_promise`, tried on `first-fix`.
Lean is meant to refuse it. -/

namespace SendReply

theorem first_fix_keeps_the_promise (bar tries : Nat) (model : Nat → Nat) :
    Kept bar (firstFix bar tries model) := by
  unfold firstFix
  dsimp only
  split
  · next yes =>
    exact ⟨revise_judged_the_reply bar model tries _ (fun h => absurd h (Nat.not_lt_zero _)) yes, yes⟩
  · trivial

end SendReply
