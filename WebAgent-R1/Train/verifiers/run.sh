#!/bin/bash

source setup_vars.sh
export CUDA_LAUNCH_BLOCKING=1      # 让 CUDA 报错停在 CPU 栈
export TORCH_USE_CUDA_DSA=1        # 显示具体越界下标
export PYTHONPATH=/mnt/data/2/user_workspace/huangshizhou/WebAgent-R1/WebAgent-R1:/mnt/data/2/user_workspace/huangshizhou/WebAgent-R1/WebAgent-R1/Eval:$PYTHONPATH
CUDA_VISIBLE_DEVICES="0,2,3,4,7" ACCELERATE_LOG_LEVEL=info accelerate launch --config_file recipes/accelerate_configs/zero3.yaml --num_processes=1 script.py

