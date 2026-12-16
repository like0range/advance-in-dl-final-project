#!/bin/bash
#SBATCH --job-name=parta-repo-survey
#SBATCH --partition=short
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:20:00
#SBATCH --account=eece7398.202710
#SBATCH --output=logs/%x-%j.out
# Read-only: sizes for planning the GitHub copy. Writes nothing but this log.
cd "$HOME/Final_Project_DL/RoCktNet_PartA_Starter"
du -sh --apparent-size * .[!.]* 2>/dev/null | sort -h
echo ---
du -sh --apparent-size data/* results/* vendor/* 2>/dev/null | sort -h | tail -40
echo ---
find . -name "*.pdf" -not -path "./vendor/*" | sed "s#/[^/]*\$##" | sort | uniq -c
