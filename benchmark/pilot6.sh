#!/usr/bin/env bash
# Uncounted pilot for design 6: does a refusal that explains itself raise right deliveries
# without letting a wrong one through? Paired on the same seeds:
#   full      full proofs, pass/fail only (campaign 5's C-full)
#   full+x    full proofs, each failing proof names its failing assertion
#   oracle+x  full proofs + proved reference, each failure explained
# session has no reference, so it runs full and full+x only.
set -u
out=${1:-$HOME/pilot6}
mkdir -p "$out"
cd "$(dirname "$0")"
for seed in 990101 990102; do
 for model in "qwen3:8b" "mistral-nemo:latest" "devstral:latest" "mistral-small3.2:latest"; do
  for task in notes store session; do
   for cond in full full+x oracle+x; do
    [ "$task" = session ] && [ "$cond" = "oracle+x" ] && continue
    proofs=${cond%+x}; flag=""; [ "$cond" != "$proofs" ] && flag="--explain"
    name="$seed-${model%%:*}-$task-$cond"
    [ -e "$out/$name" ] && continue
    timeout 2100 python3 -m runtime.security_pilot "$out/$name" "$model" --syntax --hint $flag \
      --task "$task" --arm C --proofs "$proofs" --seed "$seed" --seconds 1800 2>&1 | tail -1 >> "$out/results.jsonl"
   done
  done
 done
done
echo PILOT6-END >> "$out/results.jsonl"
