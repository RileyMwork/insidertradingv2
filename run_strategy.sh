#!/bin/bash

PROJECT_DIR="/home/riguy117/insidertradingv2"

cd "$PROJECT_DIR" || exit 1

source .venv/bin/activate

python src/insider_trading/main.py