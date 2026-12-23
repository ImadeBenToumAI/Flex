#!/usr/bin/env bash
# Uncounted pilot: does a rich refusal explanation raise right deliveries without letting a
# wrong one through?   full = full proofs, pass/fail only;  full+r = full proofs, each failing
# proof gives the failing statement, its inputs, what the code did and what was required.
# The order of the two conditions alternates from one cell to the next: in pilot 6 the
# condition run first for a model and task differed from the later ones before any feedback.
# The reference level is not an arm: accepted deliveries are replayed through it afterwards.
set -u
out=${1:-$HOME/pilot7}
mkdir -p "$out"
cd "$(dirname "$0")"
n=0
for seed in 990101 990102 990103; do
 for model in "qwen3:8b" "mistral-nemo:latest" "devstral:latest" "mistral-small3.2:latest"; do
  for task in notes store session; do
   n=$((n+1)); order="full full+r"; [ $((n % 2)) = 0 ] && order="full+r full"
   for cond in $order; do
    flag=""; [ "$cond" = "full+r" ] && flag="--explain rich"
    name="$seed-${model%%:*}-$task-$cond"
    [ -e "$out/$name" ] && continue
    timeout 2100 python3 -m runtime.security_pilot "$out/$name" "$model" --syntax --hint $flag \
      --task "$task" --arm C --proofs full --seed "$seed" --seconds 1800 2>&1 | tail -1 >> "$out/results.jsonl"
   done
  done
 done
done
echo PILOT7-END >> "$out/results.jsonl"
