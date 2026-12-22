(* A minimal check counter so `dune test` prints a clear summary and fails on any miss. *)
let total = ref 0
let failed = ref 0

let check name ok =
  incr total;
  if not ok then begin
    incr failed;
    Printf.printf "FAIL: %s\n" name
  end

let finish () =
  Printf.printf "%d checks, %d failed\n" !total !failed;
  if !failed > 0 then exit 1
