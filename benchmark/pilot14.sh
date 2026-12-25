#!/usr/bin/env bash
# Uncounted pilot 14: after a refusal, diagnosis alone (group A) against diagnosis plus a stated fix
# (group B), on pilot 13's two `new` rows. Protocol: PILOT-14-20261225.md.
# ./pilot14.sh OUT   (FLEX_AOAI_URL, FLEX_AOAI_KEY; FLEX_PARALLEL trials at a time, default 4)
set -u
export FLEX_WORK_EXEC=1 FLEX_REPLY_TOKENS=6000 FLEX_RETRIES=8
out=${1:-$HOME/pilot14}
mkdir -p "$out"
cd "$(dirname "$0")"
one() {
  seed=$1; model=$2; cond=$3; group=$4; out=$5
  flag="--gate new --verdict-log"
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
jobs = [(seed, model, cond, group) for seed in range(990401, 990407) for model in ("azure|gpt-5.4-mini", "azure|gpt-4.1-mini")
        for cond in ("flex-new", "flex+core-new") for group in "AB"]
random.Random(14001).shuffle(jobs)
for job in jobs:
    print(*job, sep="\t")
P
echo "PILOT14-END" >> "$out/results.jsonl"
