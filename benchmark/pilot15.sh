#!/usr/bin/env bash
# Uncounted pilot 15: the gate with pilot 14's blind spots closed (level new2), one group, no fix-proposal step.
# Rows as pilot 14. Protocol: PILOT-15-20261225.md.
# ./pilot15.sh OUT   (FLEX_AOAI_URL, FLEX_AOAI_KEY; FLEX_PARALLEL trials at a time, default 4)
set -u
export FLEX_WORK_EXEC=1 FLEX_REPLY_TOKENS=6000 FLEX_RETRIES=8
out=${1:-$HOME/pilot15}
mkdir -p "$out"
cd "$(dirname "$0")"
one() {
  seed=$1; model=$2; cond=$3; group=$4; out=$5
  flag="--gate new2 --verdict-log"
  case $cond in *core*) flag="$flag --core";; esac
  [ "$group" = B ] && flag="$flag --propose"
  name="$seed-${model#*|}-$cond-$group"
  [ -e "$out/$name" ] && return
  timeout 2400 python3 -m runtime.voicebot_pilot "$out/$name" "$model" $flag --arm C --seed "$seed" \
    --seconds 1800 --output 200000 2>&1 | tail -1 | sed "s/^{/{\"row\": \"$cond\", \"group\": \"$group\", /" >> "$out/results.jsonl"
}
export -f one
python3 - <<'P' | xargs -P ${FLEX_PARALLEL:-4} -d '\n' -I{} bash -c 'IFS=$'"'"'\t'"'"' read -r s m c g <<< "{}"; one "$s" "$m" "$c" "$g" "'"$out"'"'
import random
jobs = [(seed, model, cond, group) for seed in range(990501, 990513) for model in ("azure|gpt-5.4-mini", "azure|gpt-4.1-mini")
        for cond in ("flex-new", "flex+core-new") for group in "A"]
random.Random(15001).shuffle(jobs)
for job in jobs:
    print(*job, sep="\t")
P
echo "PILOT15-END" >> "$out/results.jsonl"
