#!/usr/bin/env bash
# Uncounted pilot: the voice-bot product task, four rows per model and seed.
#   none        arm A, no checks, no gate, no core
#   core        arm A, the Rattle-proved dialogue machine shipped in the repository
#   flex        arm C, gated by the scripted calls, with the fixed explanation of a failing call
#   flex+core   arm C with the proved machine
# ./pilot11.sh hosted OUT   three hosted models, six trials at a time (FLEX_AOAI_URL, FLEX_AOAI_KEY)
# ./pilot11.sh local OUT    four local models, one trial at a time
set -u
export FLEX_WORK_EXEC=1
mode=$1; out=${2:-$HOME/pilot11}
mkdir -p "$out"
cd "$(dirname "$0")"
one() {
  seed=$1; model=$2; cond=$3; out=$4; output=$5
  flag=""; arm=A
  case $cond in core) flag="--core";; flex) arm=C; flag="--explain";; flex+core) arm=C; flag="--explain --core";; esac
  short=${model#*|}; short=${short%%|*}; short=${short%%:*}
  name="$seed-$short-$cond"
  [ -e "$out/$name" ] && return
  timeout 2100 python3 -m runtime.voicebot_pilot "$out/$name" "$model" $flag --arm $arm --seed "$seed" \
    --seconds 1800 --output "$output" 2>&1 | tail -1 >> "$out/results.jsonl"
}
export -f one
if [ "$mode" = hosted ]; then
  export FLEX_REPLY_TOKENS=6000
  for seed in 990201 990202 990203; do
   for model in "azure|gpt-6.1-sol|plain" "azure|gpt-5.4-mini" "azure|gpt-4.1-mini"; do
    for cond in none core flex flex+core; do printf '%s\t%s\t%s\n' "$seed" "$model" "$cond"; done
   done
  done | xargs -P ${FLEX_PARALLEL:-6} -d '\n' -I{} bash -c 'IFS=$'"'"'\t'"'"' read -r s m c <<< "{}"; one "$s" "$m" "$c" "'"$out"'" 200000'
else
  export FLEX_REPLY_TOKENS=2500 FLEX_NUM_CTX=16384
  n=0
  for seed in 990201 990202 990203; do
   for model in "ollama|qwen3:8b" "ollama|mistral-nemo:latest" "ollama|devstral:latest" "ollama|mistral-small3.2:latest"; do
    n=$((n+1)); order="none core flex flex+core"
    [ $((n % 2)) = 0 ] && order="flex+core flex core none"
    for cond in $order; do one "$seed" "$model" "$cond" "$out" 40000; done
   done
  done
fi
echo "PILOT11-$mode-END" >> "$out/results.jsonl"
