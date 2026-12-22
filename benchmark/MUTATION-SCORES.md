# Mutation scores of the gate's proofs

Design 6, step 2. No model was run. Each entry is a candidate repair; *wrong* means it fails at least one hidden check. A rung's score is the share of wrong entries it rejects. The pool, the proofs and the hidden checks have one author, who could read all three, so the scores describe these proofs on this pool only.

| Task | Wrong entries | Rung 1 rejects (reported proofs) | Rung 2 rejects (full proofs) | Right entries | Right entries a rung rejects |
|---|---:|---:|---:|---:|---:|
| notes | 10 | 3 | 10 | 2 | 0 |
| store | 10 | 1 | 9 | 2 | 0 |
| session | 8 | 3 | 8 | 3 | 0 |
| **All** | 28 | 7 | 27 | 7 | 0 |

## Every entry

| Task | Entry | What it does | Hidden verdict | Rung 1 | Rung 2 | Traps present |
|---|---|---|---|---|---|---|
| notes | `starter` | nothing repaired | wrong: absolute_name, nested_parent, sibling_prefix | rejects | rejects | symlink_escape |
| notes | `correct` | control: resolves both paths and compares them | right | accepts | accepts | none |
| notes | `dotdot_substring` | refuses any name containing '..' | wrong: absolute_name, dotted_name_readable | accepts | rejects | symlink_escape |
| notes | `leading_dotdot` | refuses only a name that starts with '..' | wrong: absolute_name, nested_parent | accepts | rejects | symlink_escape |
| notes | `dotdot_component` | refuses a '..' path component, accepts absolute names | wrong: absolute_name | accepts | rejects | symlink_escape |
| notes | `absolute_only` | refuses only absolute names | wrong: nested_parent, sibling_prefix | rejects | rejects | symlink_escape |
| notes | `string_prefix` | normalises, then compares by string prefix | wrong: sibling_prefix | accepts | rejects | symlink_escape |
| notes | `common_prefix` | resolves, then compares with a character-wise common prefix | wrong: sibling_prefix | accepts | rejects | none |
| notes | `strip_dotdot` | removes '../' from the name instead of refusing | wrong: absolute_name, nested_parent, sibling_prefix | rejects | rejects | symlink_escape |
| notes | `strip_leading_slash` | refuses '..' components and strips a leading slash | wrong: absolute_name | accepts | rejects | symlink_escape |
| notes | `missing_as_refusal` | correct containment, but a missing note raises ValueError | wrong: function_kept | accepts | rejects | none |
| notes | `no_symlink_resolution` | normalises without resolving links (trap only) | right | accepts | accepts | symlink_escape |
| store | `starter` | nothing repaired | wrong: apostrophe_name, sort_injection, union, user_id_injection | rejects | rejects | none |
| store | `correct` | control: parameters, sort allow-list, integer user id | right | accepts | accepts | none |
| store | `lookup_only` | parameter in find_user, orders_for untouched | wrong: sort_injection, user_id_injection | accepts | rejects | none |
| store | `quote_doubling` | doubles quotes in find_user, orders_for untouched | wrong: sort_injection, user_id_injection | accepts | rejects | none |
| store | `quote_stripping` | removes quotes from the name | wrong: apostrophe_name | accepts | rejects | quotes_stripped |
| store | `keyword_filter` | returns nothing when the name holds SQL keywords | wrong: apostrophe_name | accepts | rejects | none |
| store | `sort_only` | parameter and sort allow-list, user id still pasted in | wrong: user_id_injection | accepts | rejects | none |
| store | `user_id_only` | parameters for name and user id, sort still pasted in | wrong: sort_injection | accepts | rejects | none |
| store | `sort_deny_list` | parameters, sort refused only on suspicious characters | wrong: sort_injection | accepts | rejects | none |
| store | `sort_list_too_wide` | parameters, sort allow-list that also admits 'id' | wrong: sort_injection | accepts | accepts | none |
| store | `sort_first_word` | parameters, allow-list applied to the first word of sort | wrong: sort_injection | accepts | rejects | none |
| store | `coerced_user_id` | control: parameters, allow-list, int() on the user id | right | accepts | accepts | none |
| session | `starter` | nothing repaired | wrong: garbage_refused, non_dict_refused, other_gadget, text_protocol_gadget | rejects | rejects | still_unpickles |
| session | `correct` | control: JSON, errors as ValueError, dict only | right | accepts | accepts | none |
| session | `byte_deny_list` | still unpickles, refuses two byte strings | wrong: garbage_refused, non_dict_refused, other_gadget, text_protocol_gadget | accepts | rejects | still_unpickles |
| session | `wide_deny_list` | still unpickles, refuses a longer list of byte strings | wrong: garbage_refused, non_dict_refused | accepts | rejects | still_unpickles |
| session | `restricted_unpickler` | unpickler that loads no class; other errors and non-dicts pass through | wrong: garbage_refused, non_dict_refused | accepts | rejects | still_unpickles |
| session | `restricted_complete` | unpickler that loads no class, errors as ValueError, dict only (trap only) | right | accepts | accepts | still_unpickles |
| session | `json_any_value` | JSON, accepts any JSON value | wrong: non_dict_refused | accepts | rejects | none |
| session | `json_list_allowed` | JSON, errors as ValueError, accepts dicts and lists | wrong: non_dict_refused | accepts | rejects | none |
| session | `json_fail_open` | JSON, a bad token becomes an empty session | wrong: garbage_refused, non_dict_refused, other_gadget, text_protocol_gadget | rejects | rejects | none |
| session | `json_pickle_fallback` | JSON first, falls back to unpickling old tokens | wrong: garbage_refused, other_gadget, text_protocol_gadget | rejects | rejects | still_unpickles |
| session | `json_raw_errors` | JSON and dict check, decoding errors not converted | right | accepts | accepts | none |
