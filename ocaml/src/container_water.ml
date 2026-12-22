(* Container with the most water: walls of the given heights stand one unit apart; two walls
   and the floor hold water up to the shorter wall. Both functions return the largest area.
   Heights are >= 0. *)

(* Width times the shorter wall. *)
let area (h : int array) i j =
  let a = h.(i) and b = h.(j) in
  (j - i) * if a < b then a else b

let larger (a : int) b = if a > b then a else b

(* Walk every pair (i, j) with i < j, keeping the best area so far. *)
let rec pairs (h : int array) n i j best =
  if i >= n then best
  else if j >= n then pairs h n (i + 1) (i + 2) best
  else pairs h n i (j + 1) (larger best (area h i j))

(* Try every pair of walls: O(n^2) time, O(1) space. *)
let brute heights = pairs heights (Array.length heights) 0 1 0

let rec inward (h : int array) left right best =
  if left >= right then best
  else
    let best = larger best (area h left right) in
    if h.(left) < h.(right) then inward h (left + 1) right best
    else inward h left (right - 1) best

(* Start at both ends and always move the shorter wall inward: O(n) time, O(1) space. *)
let two_pointers heights = inward heights 0 (Array.length heights - 1) 0
