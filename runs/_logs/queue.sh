#!/bin/bash
# Full-context requests (~1.8M tokens each) must not exceed the 5M concurrent-input limit: one full run at a time.
cd "$(dirname "$0")/../.."
# SUBQ_API_KEY must already be exported in the calling shell
L=runs/_logs
uv run changelie run pytest 9.0.3 9.1.0 --mode diff-only --name p2_eval_diff_r1 > $L/p2_eval_diff_r1.log 2>&1 &
sleep 60
uv run changelie run pytest 9.0.3 9.1.0 --mode diff-only --name p2_eval_diff_r2 > $L/p2_eval_diff_r2.log 2>&1 &
while pgrep -f "name p2_eval_full_r1" >/dev/null; do sleep 20; done
for spec in "9.1.1 9.2.0 p2_live_full" "9.0.3 9.1.0 p2_eval_full_r2" "9.0.2 9.0.3 p2_ctrl_full"; do
  set -- $spec
  uv run changelie run pytest $1 $2 --mode full --name $3 > $L/$3.log 2>&1
done
wait
