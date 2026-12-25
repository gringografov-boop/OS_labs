# Лабораторные работы по операционным системам

Репозиторий лабораторных работ по курсу «Операционные системы».

Автор: Графов Г. П.  
Группа: М8О-203БВ-25  
Преподаватель: Миронов Е. С.

Каждая лабораторная работа хранится в отдельном каталоге. Репозиторий
пополняется по мере прохождения курса.

## Список работ

| Каталог | Работа                             | Тема                                                                               |
| ------- | ---------------------------------- | ---------------------------------------------------------------------------------- |
| lab2/   | Лабораторная работа №2, вариант 5  | Процессы и обмен данными через каналы                                              |
| lab3/   | Лабораторная работа №3, вариант 12 | Многопоточная обработка матриц: эрозия и наращивание                               |
| lab4/   | Лабораторная работа №4, вариант 5  | Обмен данными между процессами через отображаемые файлы (File mapping)             |
| lab5/   | Лабораторная работа №5, вариант 13 | Динамические библиотеки: подключение при компоновке и загрузка во время исполнения |

Остальные работы будут добавлены по мере выполнения.

## Отчёты

Отчёты оформляются в LaTeX на основе шаблона:
https://github.com/Yadroff/OS_report_template

Главный файл отчёта — `report.tex`. Разделы отчёта находятся
в `src/`, настройки оформления — в `styles/`.

## Сборка и запуск

Все команды выполняются из папки `Operation-Systems`. Для каждой работы используется своя папка сборки.

### ЛР №2 — процессы и каналы

Windows (PowerShell):

```powershell
cmake -S . -B build2 -DLAB=2 -DCMAKE_BUILD_TYPE=Release
cmake --build build2 --config Release --target lab2_parent lab2_child
.\build2\bin\lab2\lab2_parent.exe
```

Linux / WSL:

```bash
cmake -S . -B build2 -DLAB=2 -DCMAKE_BUILD_TYPE=Release
cmake --build build2 --target lab2_parent lab2_child
./build2/bin/lab2/lab2_parent
```

Strace:
```bash
strace -f -o strace_lab2.txt ./build2/bin/lab2/lab2_parent
```

Clear strace:
```bash
strace -f -o trace2.txt -e trace=pipe2,fcntl,clone,dup2,execve,openat,close,read,write,wait4,rt_sigaction,readlink,exit_group ./build2/bin/lab2/lab2_parent
```

### ЛР №3 — многопоточная обработка матриц

Работает только в Linux / WSL. На Windows CMake пропускает эту работу.

```bash
cmake -S . -B build3 -DLAB=3 -DCMAKE_BUILD_TYPE=Release
cmake --build build3 --target lab3 -j
./build3/bin/lab3/lab3 -i lab3/examples/matrix.txt -t 3 -k 1 -w 3 -o lab3/result -v
```

Параметры: `-i` — входная матрица (обязательный), `-t` — число участников, включая главный поток, `-k` — число итераций, `-w` — нечётная сторона окна, `-o` — префикс результатов, `-v` — подробный вывод, `-h` — справка.

Результаты записываются в `lab3/result_erosion.txt` и `lab3/result_dilation.txt`.

```bash
P=./Operation-Systems/build3/bin/lab3/lab3
M=operation-systems/lab3/examples/matrix.txt
O=Operation-Systems/lab3/res
```

| Что проверяем                       | Команда                           | Ожидание                                            |
| ----------------------------------- | --------------------------------- | --------------------------------------------------- |
| Один поток                          | $P -i $M -t 1 -k 1 -w 3 -o $O -v  | THREADS=1, одна пара START и DONE                   |
| Четыре потока                       | $P -i $M -t 4 -k 3 -w 3 -o $O -v  | Четыре пары START и DONE, у каждого свои строки     |
| Потоков больше строк (на 8 строках) | $P -i $M -t 20 -k 2 -w 3 -o $O -v | THREADS=8                                           |
| Окно 5                              | $P -i $M -t 4 -k 1 -w 5 -o $O     | Без ошибок                                          |
| Окно 1                              | $P -i $M -t 4 -k 1 -w 1 -o $O     | Матрица не меняется (радиус 0)                      |
| Нет итераций                        | $P -i $M -t 4 -k 0 -w 3 -o $O -v  | THREADS=1, логов потоков нет, результат равен входу |
| Чётное окно                         | $P -i $M -w 4 -o $O               | ERROR: Window must be odd                           |
| Нет -i                              | $P -t 4 -k 1                      | ERROR: Use -i FILE …                                |
| Нулевой -t                          | $P -i $M -t 0                     | Ошибка разбора числа                                |
| Неизвестный ключ                    | $P -i $M -x                       | ERROR: Unknown option …                             |
| Справка                             | $P -h                             | Текст usage, код 0                                  |
| Лишний аргумент                     | $P -i $M extra                    | Ошибка про позиционные аргументы                    |

Strace:
```bash
strace -f -tt -e trace=clone,clone3,futex,write,exit_group -o trace3.txt $P -i $M -t 4 -k 3 -w 3 -o $O -v
```

### ЛР №4 — отображаемые файлы

Windows (PowerShell):

```powershell
cmake -S . -B build4 -DLAB=4 -DCMAKE_BUILD_TYPE=Release
cmake --build build4 --config Release --target lab4_parent lab4_child
.\build4\bin\lab4\lab4_parent.exe
python lab4/tests/test_lab4.py build4/bin/lab4/lab4_parent.exe
```

Linux / WSL:

```bash
cmake -S . -B build4 -DLAB=4 -DCMAKE_BUILD_TYPE=Release
cmake --build build4 --target lab4_parent lab4_child
./build4/bin/lab4/lab4_parent
python3 lab4/tests/test_lab4.py build4/bin/lab4/lab4_parent
```

### ЛР №5 — динамические библиотеки

Windows (PowerShell):

```powershell
cmake -S . -B build5 -DLAB=5 -DCMAKE_BUILD_TYPE=Release
cmake --build build5 --config Release --target lab5_static lab5_dynamic
.\build5\bin\lab5\lab5_static.exe
.\build5\bin\lab5\lab5_dynamic.exe
python lab5/tests/test_lab5.py build5/bin/lab5
```

Linux / WSL:

```bash
cmake -S . -B build5 -DCMAKE_BUILD_TYPE=Release
cmake --build build5 --target lab5_static lab5_dynamic
./build5/bin/lab5/lab5_static
./build5/bin/lab5/lab5_dynamic
python3 lab5/tests/test_lab5.py build5/bin/lab5
```

| Что запустить                 | Команда                                                                         |
| ----------------------------- | ------------------------------------------------------------------------------- |
| Статическая под strace        | strace -o trace_static.txt build5/bin/lab5/lab5_static                          |
| Динамическая под strace       | strace -o trace_dynamic.txt build5/bin/lab5/lab5_dynamic                        |
| Посмотреть загрузку библиотек | grep -E 'liblab5\\\|munmap' trace_dynamic.txt                                   |
| Выход из программы            | Ctrl+D                                                                          |

Тестовый ввод:
1 0 0.001
2 3 4
0
1 0 0.001
2 3 4
0

Команды в `lab5_static` и `lab5_dynamic`: `1 A deltaX`, `2 A B`; команда `0` работает только в `lab5_dynamic`.