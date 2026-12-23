#!/usr/bin/env bash
# Uncounted pilot: the rows without the Flex gate. Arm A: the plain request, no gate, the
# model's own "done" is the delivery. Same seeds and models as pilots 7, 8 and 9.
#   none    no gate, no core                      (notes, store)
#   core    no gate, the Rattle-proved core       (notes, store)  to set against pilot 8
#   core2   no gate, the core that resolves links (notes)         to set against pilot 9
set -u
export FLEX_WORK_EXEC=1
out=${1:-$HOME/pilot10}
mkdir -p "$out"
cd "$(dirname "$0")"
n=0
for seed in 990101 990102 990103; do
 for model in "qwen3:8b" "mistral-nemo:latest" "devstral:latest" "mistral-small3.2:latest"; do
  for task in notes store; do
   n=$((n+1)); order="none core"; [ "$task" = notes ] && order="none core core2"
   [ $((n % 2)) = 0 ] && order=$(echo $order | tr ' ' '\n' | tac | tr '\n' ' ')
   for cond in $order; do
    flag=""; [ "$cond" = core ] && flag="--core 1"; [ "$cond" = core2 ] && flag="--core 2"
    name="$seed-${model%%:*}-$task-$cond"
    [ -e "$out/$name" ] && continue
    timeout 2100 python3 -m runtime.security_pilot "$out/$name" "$model" --syntax --hint $flag \
      --task "$task" --arm A --seed "$seed" --seconds 1800 2>&1 | tail -1 >> "$out/results.jsonl"
   done
  done
 done
done
echo PILOT10-END >> "$out/results.jsonl"
