#!/usr/bin/env bash
# Uncounted pilot: Rattle in its own role. The repository ships the Rattle-proved decision
# (flexcore) and the module already imports it; the model wires it in instead of writing the
# decision again. Same gate (full proofs), same seeds and models as pilot 7, notes and store.
#   core+full    full proofs, pass/fail only
#   core+full+r  full proofs, rich refusal explanations
# This is a different task from pilot 7's, not another gate: compare with care.
# The work folder of the container may run a program here (FLEX_WORK_EXEC), nowhere else.
set -u
export FLEX_WORK_EXEC=1
out=${1:-$HOME/pilot8}
mkdir -p "$out"
cd "$(dirname "$0")"
n=0
for seed in 990101 990102 990103; do
 for model in "qwen3:8b" "mistral-nemo:latest" "devstral:latest" "mistral-small3.2:latest"; do
  for task in notes store; do
   n=$((n+1)); order="core+full core+full+r"; [ $((n % 2)) = 0 ] && order="core+full+r core+full"
   for cond in $order; do
    flag=""; [ "$cond" = "core+full+r" ] && flag="--explain rich"
    name="$seed-${model%%:*}-$task-$cond"
    [ -e "$out/$name" ] && continue
    timeout 2100 python3 -m runtime.security_pilot "$out/$name" "$model" --syntax --hint --core $flag \
      --task "$task" --arm C --proofs full --seed "$seed" --seconds 1800 2>&1 | tail -1 >> "$out/results.jsonl"
   done
  done
 done
done
echo PILOT8-END >> "$out/results.jsonl"
