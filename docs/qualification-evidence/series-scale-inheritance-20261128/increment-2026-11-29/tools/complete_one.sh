#!/bin/bash
# usage: complete_one.sh <name> <book>
cd "H:/GithubRepositories/auteur/.worktrees/series-scale-inheritance"
S="C:/Users/Admin/AppData/Local/Temp/claude/e91f3203f308aeba/bd7bca2c-32f1-43e5-ad86-8d497e2b3639/scratchpad/exp"
name=$1; book=$2
out=$(PYTHONPATH=src "H:/GithubRepositories/auteur/.venv/Scripts/python.exe" docs/qualification-evidence/series-scale-inheritance-20261128/tools/sw.py complete-book "$S/forks/$name" "$book" "$S/prep/$name.json" "$S/answers/$name.json" 2>&1)
if [ $? -eq 0 ]; then
  printf "%s\tACCEPTED_OR_READY\t%s\n" "$name" "$(echo "$out" | tr -d '\n' | cut -c1-200)" >> "$S/outcomes.tsv"
else
  msg=$(echo "$out" | grep -E "ValueError|Error" | tail -1 | cut -c1-400)
  printf "%s\tREFUSED\t%s\n" "$name" "$msg" >> "$S/outcomes.tsv"
fi
echo "$name -> $(tail -1 "$S/outcomes.tsv" | cut -c1-240)"
