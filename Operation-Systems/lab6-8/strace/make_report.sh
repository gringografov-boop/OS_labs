#!/bin/bash
cd "$(dirname "$0")/../.." || exit 1
mkdir -p lab6-8/report/inc
grep -E 'clone\(|SIGKILL|exited|ECONNREFUSED|ERR\|unavailable' lab6-8/strace/trace_kill9.txt | awk '{print substr($0,1,150)}' | head -n 40 > lab6-8/report/inc/trace_kill9_excerpt.txt
if ! command -v pdflatex > /dev/null 2>&1; then
    echo "pdflatex not found" > lab6-8/strace/latex.log
    exit 0
fi
mkdir -p /tmp/lab678_build
for i in 1 2; do
    pdflatex -interaction=nonstopmode -halt-on-error -output-directory=/tmp/lab678_build lab6-8/report/report.tex > /tmp/lab678_latex.log 2>&1
    rc=$?
done
if [ $rc -eq 0 ]; then
    cp /tmp/lab678_build/report.pdf lab6-8/report.pdf
    rm -f lab6-8/strace/latex.log
else
    tail -n 60 /tmp/lab678_latex.log > lab6-8/strace/latex.log
fi
