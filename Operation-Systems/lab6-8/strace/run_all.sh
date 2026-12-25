#!/bin/bash
cd "$(dirname "$0")/../.." || exit 1
S=lab6-8/strace
cmake -S . -B build6 -DLAB=6 -DCMAKE_BUILD_TYPE=Release > $S/build.log 2>&1
cmake --build build6 -j4 >> $S/build.log 2>&1
echo "build exit: $?" >> $S/build.log
export LAB678_BIN="$PWD/build6/bin/lab6-8"
python3 lab6-8/tests/test_lab6_8.py > $S/test_result.txt 2>&1
echo "test exit: $?" >> $S/test_result.txt
python3 $S/run_examples.py > $S/run_examples.log 2>&1
echo "examples exit: $?" >> $S/run_examples.log
