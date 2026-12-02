#!/bin/bash
# Codex's slotted comb at 6,000 panels, 12 GHz, Dense / Compressed / Compressed / Dense on BASE (043e9c8), desktop CPU budget 3.
P=../../claude-2026-12-02/improvement-study/prof.py
for a in dense:1 compressed:1 compressed:2 dense:2; do python $P --noprofile --root $BASE --geo results/comb6000.geo --freq 12 --factorization ${a%%:*} --out results/comb6000_${a%%:*}_${a##*:} 2>&1 | tail -1; done
