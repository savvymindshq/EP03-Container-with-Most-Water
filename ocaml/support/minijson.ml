(* A small JSON reader: the OCaml standard library has none, and the repo uses no packages. *)
type t =
  | Null
  | Bool of bool
  | Num of float
  | Str of string
  | Arr of t list
  | Obj of (string * t) list

exception Parse_error of string

let parse (s : string) : t =
  let len = String.length s in
  let pos = ref 0 in
  let fail msg = raise (Parse_error (Printf.sprintf "%s at %d" msg !pos)) in
  let peek () = if !pos < len then s.[!pos] else '\000' in
  let rec skip () =
    if !pos < len then
      match s.[!pos] with
      | ' ' | '\t' | '\n' | '\r' ->
          incr pos;
          skip ()
      | _ -> ()
  in
  let expect c =
    skip ();
    if peek () <> c then fail (Printf.sprintf "expected '%c'" c);
    incr pos
  in
  let literal word v =
    let l = String.length word in
    if !pos + l <= len && String.sub s !pos l = word then begin
      pos := !pos + l;
      v
    end
    else fail "bad literal"
  in
  let parse_string () =
    expect '"';
    let b = Buffer.create 16 in
    let rec go () =
      if !pos >= len then fail "unterminated string"
      else
        match s.[!pos] with
        | '"' -> incr pos
        | '\\' ->
            (match s.[!pos + 1] with
            | 'n' -> Buffer.add_char b '\n'
            | 't' -> Buffer.add_char b '\t'
            | 'r' -> Buffer.add_char b '\r'
            | 'b' -> Buffer.add_char b '\b'
            | 'f' -> Buffer.add_char b '\012'
            | 'u' ->
                let code = int_of_string ("0x" ^ String.sub s (!pos + 2) 4) in
                Buffer.add_utf_8_uchar b (Uchar.of_int code);
                pos := !pos + 4
            | c -> Buffer.add_char b c);
            pos := !pos + 2;
            go ()
        | c ->
            Buffer.add_char b c;
            incr pos;
            go ()
    in
    go ();
    Buffer.contents b
  in
  let parse_number () =
    let start = !pos in
    while
      !pos < len
      && match s.[!pos] with '0' .. '9' | '-' | '+' | '.' | 'e' | 'E' -> true | _ -> false
    do
      incr pos
    done;
    Num (float_of_string (String.sub s start (!pos - start)))
  in
  let rec value () =
    skip ();
    match peek () with
    | '{' -> obj ()
    | '[' -> arr ()
    | '"' -> Str (parse_string ())
    | 't' -> literal "true" (Bool true)
    | 'f' -> literal "false" (Bool false)
    | 'n' -> literal "null" Null
    | _ -> parse_number ()
  and arr () =
    expect '[';
    skip ();
    if peek () = ']' then begin
      incr pos;
      Arr []
    end
    else begin
      let items = ref [] in
      let continue = ref true in
      while !continue do
        items := value () :: !items;
        skip ();
        if peek () = ',' then incr pos
        else begin
          expect ']';
          continue := false
        end
      done;
      Arr (List.rev !items)
    end
  and obj () =
    expect '{';
    skip ();
    if peek () = '}' then begin
      incr pos;
      Obj []
    end
    else begin
      let items = ref [] in
      let continue = ref true in
      while !continue do
        skip ();
        let k = parse_string () in
        expect ':';
        let v = value () in
        items := (k, v) :: !items;
        skip ();
        if peek () = ',' then incr pos
        else begin
          expect '}';
          continue := false
        end
      done;
      Obj (List.rev !items)
    end
  in
  let v = value () in
  skip ();
  if !pos <> len then fail "trailing characters";
  v

let read_file path = In_channel.with_open_bin path In_channel.input_all
let parse_file path = parse (read_file path)

(* Walk up from the current directory until [rel] exists, so tests find cases/cases.json
   whether they run from the repo root or from dune's build directory. *)
let find_up rel =
  let rec go dir =
    let candidate = Filename.concat dir rel in
    if Sys.file_exists candidate then candidate
    else
      let parent = Filename.dirname dir in
      if parent = dir then failwith ("cannot find " ^ rel) else go parent
  in
  go (Sys.getcwd ())

let member k = function
  | Obj kv -> ( try List.assoc k kv with Not_found -> Null)
  | _ -> Null

let to_list = function Arr l -> l | _ -> []
let to_int = function Num f -> int_of_float f | _ -> failwith "expected a number"
let to_float = function Num f -> f | _ -> failwith "expected a number"
let to_string = function Str s -> s | _ -> failwith "expected a string"
let to_int_array j = Array.of_list (List.map to_int (to_list j))
let is_null = function Null -> true | _ -> false
