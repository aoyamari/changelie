#!/bin/bash
cd "$(dirname "$0")/../.."
# SUBQ_API_KEY must already be exported in the calling shell
L=runs/_logs
uv run changelie run pytest 9.0.3 9.1.0 --mode full --name p2_eval_full_r1 > $L/p2_eval_full_r1.log 2>&1 &
sleep 100
uv run changelie run pytest 9.1.1 9.2.0 --mode full --name p2_live_full > $L/p2_live_full.log 2>&1 &
sleep 100
uv run changelie run pytest 9.0.2 9.0.3 --mode full --name p2_ctrl_full > $L/p2_ctrl_full.log 2>&1 &
sleep 100
uv run changelie run pytest 9.0.3 9.1.0 --mode full --name p2_eval_full_r2 > $L/p2_eval_full_r2.log 2>&1 &
wait
