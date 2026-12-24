#!/usr/bin/env bash
# Uncounted pilot 13: the voice-bot task on the third text, eight rows per model and seed.
#   none, core                      arm A, no gate (without / with the Rattle-proved machine)
#   flex-old, flex+core-old         the 14 scripted calls, one-line explanation (pilot 12's gate)
#   flex-rich, flex+core-rich       the same proofs; the explanation shows the call played and the bot's replies
#   flex-new, flex+core-new         adds the glue proofs (held values, log) and, with the core, the
#                                   proof that every reply is the action the proved machine returned
# ./pilot13.sh OUT   (FLEX_AOAI_URL, FLEX_AOAI_KEY; FLEX_PARALLEL trials at a time, default 6)
set -u
export FLEX_WORK_EXEC=1 FLEX_REPLY_TOKENS=6000 FLEX_RETRIES=8
out=${1:-$HOME/pilot13}
mkdir -p "$out"
cd "$(dirname "$0")"
one() {
  seed=$1; model=$2; cond=$3; out=$4
  flag=""; arm=A
  case $cond in *core*) flag="--core";; esac
  case $cond in flex*) arm=C; flag="$flag --gate ${cond##*-}";; esac
  case $cond in *-old) flag="$flag --explain";; esac
  short=${model#*|}; short=${short%%|*}
  name="$seed-$short-$cond"
  [ -e "$out/$name" ] && return
  timeout 2400 python3 -m runtime.voicebot_pilot "$out/$name" "$model" $flag --arm $arm --seed "$seed" \
    --seconds 1800 --output 200000 2>&1 | tail -1 | sed "s/^{/{\"row\": \"$cond\", /" >> "$out/results.jsonl"
}
export -f one
for seed in 990301 990302 990303 990304 990305 990306; do
 for model in "azure|gpt-6.1-sol|plain" "azure|gpt-5.4-mini" "azure|gpt-4.1-mini"; do
  [ "$model" = "azure|gpt-6.1-sol|plain" ] && [ "$seed" -gt 990303 ] && continue
  for cond in none core flex-old flex-rich flex-new flex+core-old flex+core-rich flex+core-new; do
   printf '%s\t%s\t%s\n' "$seed" "$model" "$cond"
  done
 done
done | xargs -P ${FLEX_PARALLEL:-6} -d '\n' -I{} bash -c 'IFS=$'"'"'\t'"'"' read -r s m c <<< "{}"; one "$s" "$m" "$c" "'"$out"'"'
echo "PILOT13-END" >> "$out/results.jsonl"
