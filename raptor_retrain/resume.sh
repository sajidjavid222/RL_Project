#!/bin/zsh
pkill -CONT -f foundation_policy && echo "training resumed" || echo "no training running"
