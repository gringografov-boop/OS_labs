#!/bin/bash
cd "$(dirname "$0")/.." || exit 1
date > check_logs/wsl_started.txt
uname -a >> check_logs/wsl_started.txt
g++ --version | head -n 1 >> check_logs/wsl_started.txt
for L in 2 4 5; do
    d=build-chk$L
    (cmake -S . -B $d -DLAB=$L -DCMAKE_BUILD_TYPE=Release && cmake --build $d -j4) > check_logs/lab${L}_wsl_build.txt 2>&1
    case $L in
        2) a=$d/bin/lab2/parent ;;
        4) a=$d/bin/lab4/lab4_parent ;;
        5) a=$d/bin/lab5 ;;
    esac
    python3 lab$L/tests/test_lab$L.py $a > check_logs/lab${L}_wsl_test.txt 2>&1
    echo "exit $?" >> check_logs/lab${L}_wsl_test.txt
done
echo wsl-done > check_logs/wsl_done.txt
