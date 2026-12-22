open Support
open Support.Minijson

let approaches = [ ("brute", Container_water.brute); ("two_pointers", Container_water.two_pointers) ]

let cases =
  Support.Minijson.(
    parse_file (find_up "cases/cases.json") |> member "cases" |> to_list)

let shared_cases () =
  List.iter
    (fun c ->
      let name = to_string (member "name" c) in
      let heights = to_int_array (member "heights" c) in
      let expected = to_int (member "expected" c) in
      List.iter
        (fun (approach, f) -> Check.check (approach ^ "/" ^ name) (f heights = expected))
        approaches)
    cases

(* Every list of up to 7 walls with heights 0 to 4: 97,656 lists. *)
let every_small_list () =
  let lists = ref 0 in
  for n = 0 to 7 do
    let h = Array.make n 0 in
    let total = int_of_float (5.0 ** float_of_int n) in
    for code = 0 to total - 1 do
      let c = ref code in
      for k = 0 to n - 1 do
        h.(k) <- !c mod 5;
        c := !c / 5
      done;
      Check.check "brute = two pointers" (Container_water.brute h = Container_water.two_pointers h);
      incr lists
    done
  done;
  Check.check "97,656 lists" (!lists = 97_656)

let random_lists_agree () =
  Random.init 20261130;
  for _ = 1 to 10_000 do
    let h = Array.init (Random.int 201) (fun _ -> Random.int 10_001) in
    Check.check "random lists agree" (Container_water.brute h = Container_water.two_pointers h)
  done

let () =
  shared_cases ();
  every_small_list ();
  random_lists_agree ();
  Check.finish ()
