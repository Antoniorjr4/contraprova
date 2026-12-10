import Lean.Data.Json

namespace Contraprova

structure Row where
  left : Int
  right : Int
  anchor : Option Int
  fallsLeft : Bool
  fallsRight : Bool
  deriving Repr, DecidableEq

def fits (read : Row → Int) (r : Row) : Bool :=
  match r.anchor with
  | none => true
  | some expected => read r == expected

def split (r : Row) : Bool := r.left != r.right

def uncovered (left right : Bool) (r : Row) : Bool :=
  r.anchor.isNone && ((left && r.fallsLeft) || (right && r.fallsRight))

inductive Verdict where
  | hold | ask | retain | publishLeft | publishRight
  deriving DecidableEq, Repr

-- 'supported' is supplied by the two-distinct-anchor check; the theorems
-- below hold even if it is supplied incorrectly. Inputs are one fixed batch.
def gate (rows : List Row) (supported activeL activeR : Bool) : Verdict :=
  let l := activeL && rows.all (fits Row.left)
  let r := activeR && rows.all (fits Row.right)
  if !supported || (!l && !r) then .hold
  else if (l && r && rows.any split) || rows.any (uncovered l r) then .ask
  else if l then .publishLeft else .publishRight

theorem left_matches (rs : List Row) (s x y : Bool) (h : gate rs s x y = .publishLeft) :
    rs.all (fits Row.left) = true := by
  unfold gate at h
  cases s <;> cases x <;> cases y <;> cases a : rs.all (fits Row.left) <;>
    cases b : rs.all (fits Row.right) <;> simp_all <;> split at h <;> simp_all

theorem right_matches (rs : List Row) (s x y : Bool) (h : gate rs s x y = .publishRight) :
    rs.all (fits Row.right) = true := by
  unfold gate at h
  cases s <;> cases x <;> cases y <;> cases a : rs.all (fits Row.left) <;>
    cases b : rs.all (fits Row.right) <;> simp_all <;> split at h <;> simp_all

theorem disagreement_blocks (rs : List Row)
    (l : rs.all (fits Row.left) = true) (r : rs.all (fits Row.right) = true)
    (different : rs.any split = true) : gate rs true true true = .ask := by
  simp [gate,l,r,different]

theorem uncovered_blocks (rs : List Row) (x y : Bool)
    (one : (x && rs.all (fits Row.left) || y && rs.all (fits Row.right)) = true)
    (missing : rs.any (uncovered (x && rs.all (fits Row.left)) (y && rs.all (fits Row.right))) = true) :
    gate rs true x y = .ask := by
  unfold gate
  cases x <;> cases y <;> cases a : rs.all (fits Row.left) <;> cases b : rs.all (fits Row.right) <;> simp_all

-- A false semantic consensus is possible even with two distinct anchored rows.
example : gate [⟨4,4,some 4,false,false⟩, ⟨3,3,some 3,false,false⟩, ⟨5,5,none,false,false⟩]
    true true true = .publishLeft := by decide

-- Mandatory audit: a publication leaves only with the branch's identification verdict.
-- 'clearedL'/'clearedR' are the audit's answers for this batch, supplied by the host.
def audited (rows : List Row) (supported activeL activeR clearedL clearedR : Bool) : Verdict :=
  match gate rows supported activeL activeR with
  | .publishLeft => if clearedL then .publishLeft else .retain
  | .publishRight => if clearedR then .publishRight else .retain
  | v => v

theorem audited_left (rs : List Row) (s x y cl cr : Bool) (h : audited rs s x y cl cr = .publishLeft) :
    cl = true ∧ rs.all (fits Row.left) = true := by
  unfold audited at h
  cases g : gate rs s x y <;> simp only [g] at h <;> cases cl <;> cases cr <;>
    simp at h <;> exact ⟨rfl, left_matches rs s x y g⟩

theorem audited_right (rs : List Row) (s x y cl cr : Bool) (h : audited rs s x y cl cr = .publishRight) :
    cr = true ∧ rs.all (fits Row.right) = true := by
  unfold audited at h
  cases g : gate rs s x y <;> simp only [g] at h <;> cases cl <;> cases cr <;>
    simp at h <;> exact ⟨rfl, right_matches rs s x y g⟩

-- The same false consensus is held when the audit does not clear the branch.
example : audited [⟨4,4,some 4,false,false⟩, ⟨3,3,some 3,false,false⟩, ⟨5,5,none,false,false⟩]
    true true true false false = .retain := by decide

end Contraprova

structure Trial where
  rows : List (Int × Int × Option Int × Bool × Bool)
  activeL : Bool
  activeR : Bool
  clearedL : Bool
  clearedR : Bool
  actual : String
  deriving Lean.FromJson

def main (args : List String) : IO UInt32 := do
  if args.isEmpty then return 0
  let [file] := args | return 2
  let .ok raw := Lean.Json.parse (← IO.FS.readFile file) | return 2
  let .ok trials := Lean.fromJson? (α := List Trial) raw | return 2
  if trials.isEmpty then return 2
  for t in trials do
    let rows := t.rows.map fun (x,y,a,l,r) => Contraprova.Row.mk x y a l r
    let supported := (rows.filter (fun row => row.anchor.isSome)).length ≥ 2
    let pred := match Contraprova.audited rows supported t.activeL t.activeR t.clearedL t.clearedR with
      | .hold => "hold" | .ask => "ask" | .retain => "retain" | .publishLeft => "left" | .publishRight => "right"
    if pred != t.actual then
      IO.eprintln s!"Divergência: Lean {pred}, ARX {t.actual}."
      return 1
  IO.println s!"Lean e ARX concordaram em {trials.length} lotes."
  return 0
