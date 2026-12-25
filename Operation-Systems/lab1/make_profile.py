import os, re, csv, shutil, platform, subprocess, collections
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
INC = os.path.join(BASE, 'inc')
WORK = '/tmp/lab1_run'
shutil.rmtree(WORK, ignore_errors=True)
os.makedirs(WORK)
os.makedirs(DATA, exist_ok=True)
os.makedirs(INC, exist_ok=True)
src = WORK + '/input.txt'
before = 'hello world\nfoo bar\nfoo baz\n'
with open(src, 'w') as f:
    f.write(before)
subprocess.run(['strace', '-f', '-tt', '-T', '-o', WORK + '/sed.strace', 'sed', '-i', 's/foo/FOO/g', src], check=True)
after = open(src).read()
shutil.copy(src, DATA + '/input_before_after_note.txt')
with open(DATA + '/input.txt', 'w') as f:
    f.write(before)
with open(DATA + '/result.txt', 'w') as f:
    f.write(after)
os.remove(DATA + '/input_before_after_note.txt')
shutil.copy(WORK + '/sed.strace', INC + '/sed.strace')

def first_line(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return (r.stdout or r.stderr).splitlines()[0]

osname = ''
for l in open('/etc/os-release'):
    if l.startswith('PRETTY_NAME='):
        osname = l.split('=', 1)[1].strip().strip('"')
env = [('ОС', osname), ('Ядро', platform.release()), ('strace', first_line(['strace', '-V'])), ('sed', first_line(['sed', '--version']))]

LINE = re.compile(r'^(?:(\d+)\s+)?(\d\d:\d\d:\d\d\.\d+)\s+(\w+)\((.*)\)\s+=\s+(-?0x[0-9a-f]+|-?\d+|\?)\s*(.*?)\s*(?:<(\d+\.\d+)>)?$')
events = []
for line in open(INC + '/sed.strace', errors='replace'):
    m = LINE.match(line.rstrip('\n'))
    if not m:
        continue
    pid, ts, name, args, ret, rest, dur = m.groups()
    events.append({'name': name, 'args': args, 'ret': ret, 'rest': rest, 'dur': float(dur or 0), 'err': ret == '-1'})

ORDER = ['Запуск и завершение процесса', 'Управление памятью', 'Открытие и закрытие файлов', 'Чтение и запись', 'Метаданные и права файлов', 'Изменение каталога', 'Прочие']
DESC = {
    'Запуск и завершение процесса': 'создание образа процесса, инициализация потока и libc, завершение',
    'Управление памятью': 'куча, отображение библиотек и анонимная память, защита страниц',
    'Открытие и закрытие файлов': 'доступ к входному файлу, библиотекам, локали и временному файлу',
    'Чтение и запись': 'чтение входных данных и запись результата',
    'Метаданные и права файлов': 'сведения о файлах и перенос прав на временный файл',
    'Изменение каталога': 'подмена исходного файла результатом',
    'Прочие': 'служебные вызовы',
}
MEMBERS = {
    'Запуск и завершение процесса': 'execve arch_prctl set_tid_address set_robust_list rseq prlimit64 getrandom exit_group',
    'Управление памятью': 'brk mmap munmap mprotect madvise',
    'Открытие и закрытие файлов': 'openat open close access faccessat faccessat2',
    'Чтение и запись': 'read write pread64 pwrite64 lseek ftruncate',
    'Метаданные и права файлов': 'newfstatat fstat stat lstat statfs fstatfs readlink getcwd fchmod fchown fchmodat fchownat getxattr lgetxattr fgetxattr listxattr',
    'Изменение каталога': 'rename renameat renameat2 unlink unlinkat mkdir',
}
GROUP = {}
for g, names in MEMBERS.items():
    for n in names.split():
        GROUP[n] = g
STATIC = {
    'execve': 'запуск программы sed: загрузка исполняемого файла в новый образ процесса',
    'arch_prctl': 'настройка регистров потока (TLS) для libc',
    'set_tid_address': 'регистрация адреса идентификатора потока',
    'set_robust_list': 'регистрация списка надёжных мьютексов потока',
    'rseq': 'регистрация restartable sequences для libc',
    'prlimit64': 'чтение лимитов ресурсов (размер стека)',
    'getrandom': 'получение случайных байт для инициализации libc',
    'exit_group': 'завершение процесса',
    'brk': 'управление размером кучи процесса',
    'munmap': 'освобождение области памяти',
    'mprotect': 'смена защиты страниц памяти (код, данные, RELRO)',
    'madvise': 'подсказка ядру об использовании памяти',
    'access': 'проверка доступа к файлу',
    'readlink': 'разрешение символической ссылки в пути',
    'getcwd': 'получение текущего каталога',
    'statfs': 'получение сведений о файловой системе',
    'fstatfs': 'получение сведений о файловой системе по дескриптору',
    'ioctl': 'запрос параметров устройства (проверка терминала)',
    'fcntl': 'управление флагами дескриптора',
    'rename': 'подмена исходного файла временным файлом с результатом',
    'renameat': 'подмена исходного файла временным файлом с результатом',
    'renameat2': 'подмена исходного файла временным файлом с результатом',
    'fchmod': 'перенос прав доступа исходного файла на временный',
    'fchown': 'перенос владельца исходного файла на временный',
    'unlink': 'удаление файла',
    'unlinkat': 'удаление файла',
}
fdmap = {0: 'стандартный ввод', 1: 'стандартный вывод', 2: 'поток ошибок'}

def classify_open(a):
    if 'ld.so.cache' in a:
        return 'кэш компоновщика', 'чтение кэша динамического компоновщика (поиск библиотек)'
    m = re.search(r'([\w.+-]+\.so[\w.]*)', a)
    if m:
        return 'библиотека', 'загрузка разделяемой библиотеки ' + m.group(1)
    if 'locale' in a or 'gconv' in a:
        return 'локаль', 'настройка локали и кодировки'
    if '/proc/' in a:
        return 'системный файл', 'чтение сведений ОС из /proc'
    if '/sys/' in a:
        return 'системный файл', 'проверка параметров ядра (SELinux)'
    if 'input.txt' in a:
        return 'входной файл', 'открытие обрабатываемого файла'
    if re.search(r'/sed[A-Za-z0-9]{6}', a):
        return 'временный файл', 'создание временного файла для результата'
    return 'прочий файл', 'открытие файла'

def fd_of(a):
    m = re.match(r'\s*(\d+)', a)
    return int(m.group(1)) if m else None

def purpose(e):
    n, a = e['name'], e['args']
    if n in ('openat', 'open'):
        kind, p = classify_open(a)
        if not e['err']:
            fdmap[int(e['ret'])] = kind
        return p + (' (не найден)' if e['err'] else '')
    fd = fd_of(a)
    kind = fdmap.get(fd, 'файл') if fd is not None else 'файл'
    if n == 'read':
        return 'чтение: ' + kind
    if n == 'pread64':
        return 'чтение с заданного смещения: ' + kind
    if n == 'write':
        return 'запись: ' + kind
    if n == 'lseek':
        return 'позиционирование в файле: ' + kind
    if n == 'ftruncate':
        return 'изменение размера файла: ' + kind
    if n == 'close':
        fdmap.pop(fd, None)
        return 'закрытие дескриптора: ' + kind
    if n in ('fstat', 'newfstatat'):
        if n == 'fstat' or re.match(r'\s*\d+,\s*\x22\x22', a):
            return 'метаданные дескриптора: ' + kind
        return 'метаданные файла по пути'
    if n == 'mmap':
        parts = [x.strip() for x in a.split(',')]
        if len(parts) > 4 and parts[4] == '-1':
            return 'выделение анонимной памяти'
        k = 'файл'
        if len(parts) > 4 and parts[4].isdigit():
            k = fdmap.get(int(parts[4]), 'файл')
        return 'отображение файла в память: ' + k
    if n in ('fchmod', 'fchown'):
        return STATIC[n]
    return STATIC.get(n, 'служебный вызов')

pur = [purpose(e) for e in events]
i_in = next((i for i, e in enumerate(events) if e['name'] == 'openat' and 'input.txt' in e['args']), 0)
i_ren = max([i for i, e in enumerate(events) if e['name'].startswith('rename')] or [len(events) - 1])
def stage(i):
    if i < i_in:
        return '1. Запуск и подготовка'
    if i <= i_ren:
        return '2. Обработка файла'
    return '3. Завершение'

agg = collections.OrderedDict()
detail = collections.OrderedDict()
stages = collections.Counter()
for i, e in enumerate(events):
    g = GROUP.get(e['name'], 'Прочие')
    a = agg.setdefault((g, e['name']), [0, 0, 0.0])
    a[0] += 1
    a[1] += 1 if e['err'] else 0
    a[2] += e['dur'] * 1000
    st = stage(i)
    stages[st] += 1
    d = detail.setdefault((g, e['name'], pur[i], st), [0])
    d[0] += 1
total = len(events)
total_ms = sum(v[2] for v in agg.values())
errors = sum(v[1] for v in agg.values())

with open(BASE + '/profile.csv', 'w', newline='', encoding='utf-8') as f:
    wr = csv.writer(f)
    wr.writerow(['group', 'syscall', 'count', 'errors', 'time_ms'])
    for (g, n), v in sorted(agg.items(), key=lambda kv: (ORDER.index(kv[0][0]), -kv[1][0])):
        wr.writerow([g, n, v[0], v[1], round(v[2], 3)])
with open(BASE + '/profile_detail.csv', 'w', newline='', encoding='utf-8') as f:
    wr = csv.writer(f)
    wr.writerow(['stage', 'group', 'syscall', 'purpose', 'count'])
    for (g, n, p, st), v in sorted(detail.items(), key=lambda kv: (kv[0][3], ORDER.index(kv[0][0]))):
        wr.writerow([st, g, n, p, v[0]])

def table(head, rows):
    r = ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    for x in rows:
        r.append('| ' + ' | '.join(str(c) for c in x) + ' |')
    return '\n'.join(r)

out = []
w = out.append
w('# Лабораторная работа №1. Профиль системных вызовов программы sed')
w('')
w('## Условия эксперимента')
w('')
w('Программа: GNU sed, потоковый редактор текста. Действие: замена подстроки foo на FOO в файле на месте (режим sed -i). Диагностика: strace с флагами -f (дочерние процессы), -tt (время), -T (длительность вызова).')
w('')
w('Команда:')
w('')
w('```')
w('strace -f -tt -T -o sed.strace sed -i s/foo/FOO/g input.txt')
w('```')
w('')
w(table(['Параметр', 'Значение'], env))
w('')
w('Входной файл до запуска:')
w('')
w('```')
w(before.rstrip('\n'))
w('```')
w('')
w('Файл после запуска:')
w('')
w('```')
w(after.rstrip('\n'))
w('```')
w('')
w('## Сводка')
w('')
w('Всего зафиксировано %d системных вызовов, различных вызовов %d, суммарное время в ядре по данным -T %.3f мс, вызовов с ошибкой %d.' % (total, len(set(e['name'] for e in events)), total_ms, errors))
w('')
rows = []
for g in ORDER:
    items = [(n, v) for (gg, n), v in agg.items() if gg == g]
    if not items:
        continue
    cnt = sum(v[0] for n, v in items)
    tm = sum(v[2] for n, v in items)
    names = ', '.join(n for n, v in sorted(items, key=lambda x: -x[1][0]))
    rows.append((g, cnt, '%.1f%%' % (100.0 * cnt / total), '%.3f' % tm, names, DESC[g]))
w('## Группы системных вызовов')
w('')
w(table(['Группа', 'Вызовов', 'Доля', 'Время, мс', 'Вызовы', 'Функционал ПО'], rows))
w('')
w('## Этапы работы программы')
w('')
w(table(['Этап', 'Вызовов'], sorted(stages.items())))
w('')
w('## Подробный профиль по группам')
for g in ORDER:
    items = [(k, v) for k, v in detail.items() if k[0] == g]
    if not items:
        continue
    w('')
    w('### ' + g)
    w('')
    w(table(['Вызов', 'Для чего вызывался', 'Этап', 'Раз'], [(k[1], k[2], k[3], v[0]) for k, v in sorted(items, key=lambda kv: (kv[0][3], -kv[1][0]))]))
w('')
w('## Файлы')
w('')
w('inc/sed.strace - исходная трасса; profile.csv - сводка по вызовам; profile_detail.csv - вызовы с назначением и этапом; make_profile.py - скрипт, повторяющий эксперимент.')
open(BASE + '/profile.md', 'w', encoding='utf-8').write('\n'.join(out) + '\n')

print('total', total, 'unique', len(set(e['name'] for e in events)), 'ms %.3f' % total_ms, 'errors', errors)
print(after.rstrip())
for r in rows:
    print(r[0], r[1], r[2], r[3])
print(dict(stages))
for (g, n), v in sorted(agg.items(), key=lambda kv: -kv[1][0])[:25]:
    print(n, v[0], v[1], round(v[2], 3))