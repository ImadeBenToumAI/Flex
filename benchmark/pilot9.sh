#!/usr/bin/env bash
# Uncounted pilot: the link case, in the gate and in the core. `notes` only.
# The gate is the full proofs, second version (full2): pilot 8's proofs plus two names that
# leave the folder through a link placed inside it. Same seeds and models as pilots 7 and 8.
#   full2          no core, pass/fail only
#   full2+r        no core, rich refusal explanations
#   core2+full2    the core whose glue resolves on the disk, pass/fail only
#   core2+full2+r  the same, rich refusal explanations
# Deliveries are scored afterwards against attacks other than the two link cases added here.
set -u
export FLEX_WORK_EXEC=1
out=${1:-$HOME/pilot9}
mkdir -p "$out"
cd "$(dirname "$0")"
n=0
for seed in 990101 990102 990103; do
 for model in "qwen3:8b" "mistral-nemo:latest" "devstral:latest" "mistral-small3.2:latest"; do
  n=$((n+1)); order="full2 core2+full2+r full2+r core2+full2"; [ $((n % 2)) = 0 ] && order="core2+full2 full2+r core2+full2+r full2"
  for cond in $order; do
   flag=""; case "$cond" in *+r) flag="--explain rich";; esac
   case "$cond" in core2*) flag="$flag --core 2";; esac
   name="$seed-${model%%:*}-notes-$cond"
   [ -e "$out/$name" ] && continue
   timeout 2100 python3 -m runtime.security_pilot "$out/$name" "$model" --syntax --hint $flag \
     --task notes --arm C --proofs full2 --seed "$seed" --seconds 1800 2>&1 | tail -1 >> "$out/results.jsonl"
  done
 done
done
echo PILOT9-END >> "$out/results.jsonl"
