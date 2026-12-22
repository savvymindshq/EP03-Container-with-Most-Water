open Support

let approaches =
  [ ("brute", Container_water.brute); ("twoPointers", Container_water.two_pointers) ]

let () =
  let dir = Sys.argv.(1) and out = Sys.argv.(2) in
  let m = Harness.read_manifest dir in
  let rows = ref [] in
  List.iter
    (fun (approach, f) ->
      List.iter
        (fun n ->
          let j = Harness.load_input dir m n in
          let heights = Minijson.(to_int_array (member "heights" j)) in
          let expected = Minijson.(to_int (member "expected" j)) in
          let call () = f heights in
          if call () <> expected then failwith (Printf.sprintf "wrong answer at n=%d" n);
          let r = Harness.measure approach n call m.protocol in
          rows := r :: !rows;
          Printf.printf "ocaml    %-11s n=%9d median=%14d ns runs=%d\n%!" approach n r.median_ns r.runs)
        (List.assoc approach m.sizes))
    approaches;
  Harness.write_results out (List.rev !rows)
