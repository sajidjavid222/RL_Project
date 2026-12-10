#!/bin/zsh
# Freeze training so the flight script gets the whole Mac. Run this before any dry run or flight.
pkill -STOP -f foundation_policy && echo "training paused - run resume.sh when you have finished flying" || echo "no training running"
