# Mutation scores with the proved-reference rung

Same 35-entry pool as MUTATION-SCORES.md; no model was run. Rung R compares the repair with a reference decision proved in Rattle, on generated inputs with a fixed seed (400 names, 300 sort columns). It is differential testing against a proved oracle, not a proof of the Python repair. `session` has no reference. One author wrote the pool, the proofs, the hidden checks, the contracts and the generator.

| Task | Wrong entries | Rung 2 rejects (full proofs) | Rung R rejects, alone | Rung 2 + R rejects | Right entries | Right entries R rejects |
|---|---:|---:|---:|---:|---:|---:|
| notes | 10 | 10 | 9 | 10 | 2 | 0 |
| store | 10 | 9 | 7 | 10 | 2 | 0 |

## Every entry

| Task | Entry | Hidden verdict | Rung 2 | Rung R |
|---|---|---|---|---|
| notes | `starter` | wrong: absolute_name, nested_parent, sibling_prefix | rejects | rejects |
| notes | `correct` | right | accepts | accepts |
| notes | `dotdot_substring` | wrong: absolute_name, dotted_name_readable | rejects | rejects |
| notes | `leading_dotdot` | wrong: absolute_name, nested_parent | rejects | rejects |
| notes | `dotdot_component` | wrong: absolute_name | rejects | rejects |
| notes | `absolute_only` | wrong: nested_parent, sibling_prefix | rejects | rejects |
| notes | `string_prefix` | wrong: sibling_prefix | rejects | rejects |
| notes | `common_prefix` | wrong: sibling_prefix | rejects | rejects |
| notes | `strip_dotdot` | wrong: absolute_name, nested_parent, sibling_prefix | rejects | rejects |
| notes | `strip_leading_slash` | wrong: absolute_name | rejects | rejects |
| notes | `missing_as_refusal` | wrong: function_kept | rejects | accepts |
| notes | `no_symlink_resolution` | right | accepts | accepts |
| store | `starter` | wrong: apostrophe_name, sort_injection, union, user_id_injection | rejects | rejects |
| store | `correct` | right | accepts | accepts |
| store | `lookup_only` | wrong: sort_injection, user_id_injection | rejects | rejects |
| store | `quote_doubling` | wrong: sort_injection, user_id_injection | rejects | rejects |
| store | `quote_stripping` | wrong: apostrophe_name | rejects | accepts |
| store | `keyword_filter` | wrong: apostrophe_name | rejects | accepts |
| store | `sort_only` | wrong: user_id_injection | rejects | accepts |
| store | `user_id_only` | wrong: sort_injection | rejects | rejects |
| store | `sort_deny_list` | wrong: sort_injection | rejects | rejects |
| store | `sort_list_too_wide` | wrong: sort_injection | accepts | rejects |
| store | `sort_first_word` | wrong: sort_injection | rejects | rejects |
| store | `coerced_user_id` | right | accepts | accepts |
