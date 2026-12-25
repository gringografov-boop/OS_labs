# Лабораторные работы 6-8, вариант 29

Топология 3 (бинарное дерево поиска), набор команд 2 (локальный словарь), проверка доступности 2 (`ping id`). Сервер сообщений: ZeroMQ (REQ/REP). Работа с процессами идёт через слой `common/code/os` (`os::CreateProc`, `os::KillProc`, `os::ProcId`, `os::ExecutablePath`).

Зависимости: libzmq и cppzmq (`apt install libzmq3-dev cppzmq-dev`).

    cmake -S . -B build6 -DLAB=6
    cmake --build build6
    python3 lab6-8/tests/test_lab6_8.py   # LAB678_BIN=build6/bin/lab6-8

Запуск: `build6/bin/lab6-8/lab678_control`. Команды: `create id [parent]`, `remove id`, `exec id name [value]`, `ping id`, `exit`.

Папка `strace/` содержит скрипты и результаты запуска примеров под strace (Linux/WSL): `bash lab6-8/strace/run_all.sh`.
