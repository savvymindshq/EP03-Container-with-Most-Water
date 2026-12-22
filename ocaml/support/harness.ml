(* The shared timing protocol (bench/inputs/manifest.json), the same in every language:
   warm up for at least 1 s (and at least 2 calls), then time each call alone and report
   the median and the spread. Only the call is timed. *)
type protocol = {
  warmup_min_calls : int;
  warmup_target_calls : int;
  warmup_max_s : float;
  min_runs : int;
  target_s : float;
  slow_min_runs : int;
  slow_total_s : float;
  max_runs : int;
}

type row = {
  approach : string;
  n : int;
  median_ns : int;
  p25_ns : int;
  p75_ns : int;
  min_ns : int;
  max_ns : int;
  runs : int;
  warmup_calls : int;
}

type manifest = {
  sizes : (string * int list) list;
  files : (string * string) list;
  protocol : protocol;
}

let sink = ref 0 (* keeps results alive *)

let measure approach n (call : unit -> int) (p : protocol) : row =
  let warm = ref 0 in
  let start = Clock.now_ns () in
  let warming = ref true in
  while !warming do
    sink := !sink + call ();
    incr warm;
    let s = float_of_int (Clock.now_ns () - start) /. 1e9 in
    if !warm >= p.warmup_min_calls && (!warm >= p.warmup_target_calls || s >= p.warmup_max_s)
    then warming := false
  done;
  let times = Array.make p.max_runs 0 in
  let count = ref 0 and total = ref 0.0 and timing = ref true in
  while !timing do
    let t0 = Clock.now_ns () in
    let r = call () in
    let ns = Clock.now_ns () - t0 in
    sink := !sink + r;
    times.(!count) <- ns;
    incr count;
    total := !total +. (float_of_int ns /. 1e9);
    let c = !count in
    if c >= p.max_runs
       || (c >= p.min_runs && !total >= p.target_s)
       || (c >= p.slow_min_runs && !total >= p.slow_total_s)
    then timing := false
  done;
  let t = Array.sub times 0 !count in
  Array.sort Int.compare t;
  let at q = t.(int_of_float (Float.floor (q *. float_of_int (!count - 1)))) in
  { approach; n; median_ns = at 0.5; p25_ns = at 0.25; p75_ns = at 0.75; min_ns = t.(0);
    max_ns = t.(!count - 1); runs = !count; warmup_calls = !warm }

let read_manifest dir : manifest =
  let open Minijson in
  let j = parse_file (Filename.concat dir "manifest.json") in
  let p = member "protocol" j in
  let pi k = to_int (member k p) and pf k = to_float (member k p) in
  let pairs f = function Obj kv -> List.map (fun (k, v) -> (k, f v)) kv | _ -> [] in
  { sizes = pairs (fun v -> List.map to_int (to_list v)) (member "sizes" j);
    files = pairs to_string (member "files" j);
    protocol =
      { warmup_min_calls = pi "warmup_min_calls"; warmup_target_calls = pi "warmup_target_calls";
        warmup_max_s = pf "warmup_max_s"; min_runs = pi "min_runs"; target_s = pf "target_s";
        slow_min_runs = pi "slow_min_runs"; slow_total_s = pf "slow_total_s";
        max_runs = pi "max_runs" } }

let load_input dir (m : manifest) n =
  Minijson.parse_file (Filename.concat dir (List.assoc (string_of_int n) m.files))

let write_results out rows =
  let b = Buffer.create 4096 in
  Buffer.add_string b
    (Printf.sprintf
       "{\n \"language\": \"ocaml\", \"toolchain\": \"ocaml\", \"version\": \"%s\",\n \"build\": \"dune build --profile release (ocamlopt, native code)\", \"results\": [\n"
       Sys.ocaml_version);
  List.iteri
    (fun i r ->
      Buffer.add_string b
        (Printf.sprintf
           "%s  {\"approach\": \"%s\", \"n\": %d, \"median_ns\": %d, \"p25_ns\": %d, \"p75_ns\": %d, \"min_ns\": %d, \"max_ns\": %d, \"runs\": %d, \"warmup_calls\": %d}"
           (if i = 0 then "" else ",\n")
           r.approach r.n r.median_ns r.p25_ns r.p75_ns r.min_ns r.max_ns r.runs r.warmup_calls))
    rows;
  Buffer.add_string b "\n ]\n}\n";
  Out_channel.with_open_bin out (fun oc -> Out_channel.output_string oc (Buffer.contents b))
