(* Monotonic time in nanoseconds; a native OCaml int is 63 bits, enough for years. *)
external now_ns : unit -> (int[@untagged]) = "support_now_ns_byte" "support_now_ns"
  [@@noalloc]
