import os, re, csv, shutil, subprocess, collections, zipfile
BS = chr(92)
BASE = os.path.dirname(os.path.abspath(__file__))
OP = os.path.dirname(BASE)
REP = BASE + '/report'
SRC = REP + '/src'
INC = REP + '/inc'
for d in (SRC, INC):
    os.makedirs(d, exist_ok=True)
shutil.copytree(OP + '/lab4/report/styles', REP + '/styles', dirs_exist_ok=True)
sp = REP + '/styles/log-style.sty'
sty = open(sp, encoding='utf8').read().replace('extendedchars,', 'extendedchars=false,')
open(sp, 'w', encoding='utf8').write(sty)

def put(p, t):
    with open(p, 'w', encoding='utf8') as f:
        f.write(t)

def esc(s):
    return ''.join(BS + c if c in '&%$#_{}' else c for c in s)

def tr(*cells):
    return ' & '.join(cells) + ' ' + BS + BS + '\n'

env = {}
for line in open(BASE + '/profile.md', encoding='utf8'):
    m = re.match(r'\| (\S+) \| (.*) \|$', line.strip())
    if m and m.group(1) in ('ОС', 'Ядро', 'strace', 'sed'):
        env[m.group(1)] = m.group(2)
prof = list(csv.DictReader(open(BASE + '/profile.csv', encoding='utf8')))
det = list(csv.DictReader(open(BASE + '/profile_detail.csv', encoding='utf8')))
ORDER = ['Запуск и завершение процесса', 'Управление памятью', 'Открытие и закрытие файлов', 'Чтение и запись', 'Метаданные и права файлов', 'Изменение каталога', 'Прочие']
FIX = {
    'futex': 'синхронизация внутри libc (быстрый пользовательский мьютекс)',
    'umask': 'чтение и установка маски создания файлов при создании временного файла',
    'fgetxattr': 'чтение расширенных атрибутов исходного файла (ACL, контекст безопасности)',
    'fsetxattr': 'запись расширенных атрибутов во временный файл',
}
total = sum(int(r['count']) for r in prof)
uniq = len(prof)
ms = sum(float(r['time_ms']) for r in prof)
err = sum(int(r['errors']) for r in prof)
open_err = sum(int(r['errors']) for r in prof if r['syscall'] == 'openat')
other = [(r['syscall'], int(r['errors'])) for r in prof if int(r['errors']) and r['syscall'] != 'openat']
other_txt = ', '.join(r'\texttt{' + esc(n) + '} (%d)' % c for n, c in other)

G = collections.OrderedDict((g, [0, 0.0]) for g in ORDER)
for r in prof:
    G[r['group']][0] += int(r['count'])
    G[r['group']][1] += float(r['time_ms'])
grows = ''.join(tr(esc(g), str(v[0]), '%.1f' % (100.0 * v[0] / total) + BS + '%', '%.3f' % v[1]) for g, v in G.items() if v[0])
stg = collections.Counter()
for r in det:
    stg[r['stage']] += int(r['count'])
srows = ''.join(tr(esc(k[3:]), str(v), '%.1f' % (100.0 * v / total) + BS + '%') for k, v in sorted(stg.items()))
stage_list = sorted(stg.items())
pre, mid, post = stage_list[0][1], stage_list[1][1], stage_list[2][1]

agg = collections.OrderedDict()
for r in det:
    p = r['purpose']
    if p == 'служебный вызов':
        p = FIX.get(r['syscall'], p)
    k = (r['group'], r['syscall'], p)
    agg[k] = agg.get(k, 0) + int(r['count'])
lt = r'\begin{longtable}{p{0.17\textwidth}p{0.62\textwidth}p{0.08\textwidth}}' + '\n'
lt += tr('Вызов', 'Для чего вызывался', 'Раз') + r'\hline' + '\n' + r'\endhead' + '\n'
for g in ORDER:
    items = [(k, v) for k, v in agg.items() if k[0] == g]
    if not items:
        continue
    lt += r'\multicolumn{3}{l}{\textbf{' + esc(g) + '}} ' + BS + BS + '\n' + r'\hline' + '\n'
    for k, v in sorted(items, key=lambda kv: (-kv[1], kv[0][1])):
        lt += tr(r'\texttt{' + esc(k[1]) + '}', esc(k[2]), str(v))
lt += r'\end{longtable}' + '\n'

lines = open(BASE + '/inc/sed.strace', encoding='utf8', errors='replace').read().splitlines()
pats = [r'execve\(', r'openat\(.*libc\.so\.6', r'openat\(.*input\.txt', r'openat\(.*/sed[A-Za-z0-9]{6}', r'read\(\d+, .hello', r'write\(\d+, .hello', r'fchown\(', r'rename\(', r'exit_group\(']
picked = {}
for p in pats:
    for i, l in enumerate(lines):
        if re.search(p, l):
            picked[i] = l if len(l) <= 130 else l[:127] + '...'
            break
put(INC + '/trace_excerpt.txt', '\n'.join(picked[i] for i in sorted(picked)) + '\n')

env_rows = tr('ОС', esc(env.get('ОС', ''))) + tr('Ядро Linux', esc(env.get('Ядро', ''))) + tr('Утилита strace', esc(env.get('strace', ''))) + tr('Программа sed', esc(env.get('sed', '')))

rep = r'''\documentclass[pdf, unicode, 12pt, a4paper, oneside, fleqn]{article}

\newcommand{\labroot}{lab1/report}

\makeatletter
\input{\labroot/styles/log-style.sty}
\makeatother
\usepackage{longtable}

\begin{document}

\input{\labroot/src/titlepage}
\input{\labroot/src/problem}
\input{\labroot/src/src}
\input{\labroot/src/benchmark}
\input{\labroot/src/thinks}
\input{\labroot/src/literature}

\end{document}
'''
put(REP + '/report.tex', rep)

tp = open(OP + '/lab4/report/src/titlepage.tex', encoding='utf8').read()
tp = tp.replace(BS + 'textnumero' + BS + ' 4', BS + 'textnumero' + BS + ' 1')
new_title = 'Диагностика работы программного обеспечения' + BS + BS + '\nПрофиль системных вызовов программы sed' + '\n' + BS + 'end{center}'
tp = re.sub(r'Вариант 5.*?\\end\{center\}', lambda m: new_title, tp, count=1, flags=re.S)
put(SRC + '/titlepage.tex', tp)

problem = r'''\section{Цель работы}
Приобретение практических навыков диагностики работы программного обеспечения.

\section{Задание}
Выбрать стороннее программное обеспечение и составить профиль его системных вызовов средствами диагностики, соответствующими операционной системе; для *nix это \texttt{strace}~\cite{task}. Профиль должен содержать группы найденных системных вызовов и указание функционала программы, для которого они вызывались.

Работа носит сквозной характер. В последующих лабораторных работах необходимо продемонстрировать ключевые системные вызовы, которые в них используются, и то, что их использование соответствует варианту. Итоговый отчёт формируется по завершении всего цикла и включает сводную аналитику применяемых системных вызовов.

\subsection{Принятые уточнения}
Для профилирования выбрана программа \texttt{sed} (GNU sed). Список возможных программ в задании не замкнут («и др.»), а для Linux предписан именно \texttt{strace}. Профиль снят в WSL2 на Linux; средства для Windows (WinDbg, Sysinternals) в этой работе не использовались.
'''
put(SRC + '/problem.tex', problem)

src_tex = r'''\section{Методика эксперимента}
\subsection{Среда}
Эксперимент выполнен в WSL2 на Linux. Параметры среды:

\begin{center}
\begin{tabular}{p{0.25\textwidth}p{0.65\textwidth}}
Параметр & Значение \\
\hline
@ENV@\end{tabular}
\end{center}

\subsection{Выбор программы}
Программа \texttt{sed} --- потоковый редактор текста~\cite{sed}. Режим \texttt{-i} (правка файла на месте) выбран потому, что при нём программа работает с несколькими видами ресурсов: загружает библиотеки, выделяет память, читает входной файл, создаёт временный файл и подменяет исходный файл результатом.

\subsection{Команды}
Входной файл содержит три строки, две из которых входят подстроку \texttt{foo}. Трасса снята командами:
\begin{verbatim}
printf 'hello world\nfoo bar\nfoo baz\n' > input.txt
strace -f -tt -T -o sed.strace sed -i 's/foo/FOO/g' input.txt
cat input.txt
\end{verbatim}
Флаги \texttt{strace}: \texttt{-f} --- трассировать дочерние процессы, \texttt{-tt} --- выводить время каждого вызова, \texttt{-T} --- длительность вызова, \texttt{-o} --- записать журнал в файл~\cite{strace}. После запуска в файле осталась строка \texttt{hello world}, а две другие стали \texttt{FOO bar} и \texttt{FOO baz}: замена выполнена.

Для ручной проверки ту же работу можно выполнить без скрипта. Сводную таблицу даёт \texttt{strace -c}, а фильтры \texttt{-e trace=...} показывают вызовы по группам. Для этого отчёта эти команды отдельно не запускались, все результаты ниже взяты из журнала первой команды:
\begin{verbatim}
strace -c -o sed.summary sed -i 's/foo/FOO/g' input.txt
strace -e trace=file    sed -i 's/foo/FOO/g' input.txt
strace -e trace=process sed -i 's/foo/FOO/g' input.txt
strace -e trace=memory  sed -i 's/foo/FOO/g' input.txt
strace -e trace=desc    sed -i 's/foo/FOO/g' input.txt
\end{verbatim}
\subsection{Обработка трассы}
Журнал разобран программно: для каждой строки выделены имя вызова, аргументы, результат и длительность. Вызовы объединены в группы по назначению. Функционал программы, для которого вызов выполнялся, определён по аргументам: по имени открываемого файла (библиотека, локаль, входной или временный файл) и по дескриптору, который был получен при открытии. Назначение каждого вызова сверялось с руководством по системным вызовам~\cite{syscalls}.
'''
put(SRC + '/src.tex', src_tex.replace('@ENV@', env_rows))

err_sentence = 'С ошибкой завершились %d вызовов: %d из них --- \\texttt{openat}, которым не удалось найти файл локали, остальные --- %s.' % (err, open_err, other_txt)
bench = r'''\section{Профиль системных вызовов}
\subsection{Общая картина}
Всего зафиксировано @TOTAL@ системных вызовов, различных имён --- @UNIQ@. Суммарная длительность по данным \texttt{-T} составила @MS@ мс. @ERR@ Длительности взяты из одного запуска и показывают порядок величин, а не стабильные значения.

\subsection{Группы системных вызовов}
\begin{center}
\begin{tabular}{p{0.45\textwidth}p{0.12\textwidth}p{0.1\textwidth}p{0.14\textwidth}}
Группа & Вызовов & Доля & Время, мс \\
\hline
@GROWS@\end{tabular}
\end{center}

\subsection{Этапы работы программы}
Трасса разделена на три этапа: до открытия входного файла, от его открытия до подмены файла вызовом \texttt{rename} и после него.
\begin{center}
\begin{tabular}{p{0.5\textwidth}p{0.15\textwidth}p{0.12\textwidth}}
Этап & Вызовов & Доля \\
\hline
@SROWS@\end{tabular}
\end{center}

\subsection{Профиль по группам}
В таблице для каждой группы перечислены вызовы, функционал программы, для которого они вызывались, и число вызовов.

@LT@
\subsection{Фрагмент трассы}
Ниже приведены характерные строки журнала \texttt{strace} (по одной на каждое событие): запуск программы, загрузка \texttt{libc}, открытие входного и временного файлов, чтение, запись, перенос владельца, подмена файла и завершение. Полный журнал хранится в файле \texttt{lab1/inc/sed.strace}.

\lstinputlisting[language={},basicstyle=\scriptsize\ttfamily,numbers=none,breaklines=true,caption={Характерные строки трассы},captionpos=b]{\labroot/inc/trace_excerpt.txt}
'''
bench = bench.replace('@TOTAL@', str(total)).replace('@UNIQ@', str(uniq)).replace('@MS@', ('%.1f' % ms).replace('.', ',')).replace('@ERR@', err_sentence).replace('@GROWS@', grows).replace('@SROWS@', srows).replace('@LT@', lt)
put(SRC + '/benchmark.tex', bench)

thinks = r'''\section{Выводы}
В работе составлен профиль системных вызовов программы \texttt{sed}, выполняющей замену подстроки в файле на месте. Трасса снята утилитой \texttt{strace}, вызовы разделены на группы, для каждого указано, для какого функционала программы он выполнялся.

Большая часть вызовов (@PRE@ из @TOTAL@) приходится на запуск: загрузку исполняемого файла и динамических библиотек, поиск файлов локали, выделение памяти и инициализацию \texttt{libc}. Сама обработка файла занимает @MID@ вызовов и состоит из характерной цепочки: открытие входного и временного файлов, чтение, запись результата во временный файл, перенос владельца и атрибутов и подмена исходного файла вызовом \texttt{rename}. Такая схема не оставляет на месте исходного файла частично записанное содержимое.

Ошибки в трассе не означают сбоя программы: файл обработан корректно, а большинство ошибок приходится на перебор путей, по которым файл локали не найден.

Профиль служит основой для следующих лабораторных работ: вызовы открытия, чтения, записи, отображения памяти (\texttt{mmap}) и завершения процесса будут сопоставляться с вызовами тех работ в итоговом отчёте по курсу.
'''
put(SRC + '/thinks.tex', thinks.replace('@PRE@', str(pre)).replace('@MID@', str(mid)).replace('@TOTAL@', str(total)))

lit = r'''\begin{thebibliography}{9}
\bibitem{task}
Лабораторная работа №1. Диагностика работы программного обеспечения. Методические указания по курсу <<Операционные системы>>.

\bibitem{strace}
Linux man-pages. strace(1). Электронный ресурс.\\
{\small\ttfamily\raggedright
https://man7.org/linux/man-pages/man1/strace.1.html\par}
Дата обращения: 24.12.2026.

\bibitem{syscalls}
Linux man-pages. syscalls(2). Электронный ресурс.\\
{\small\ttfamily\raggedright
https://man7.org/linux/man-pages/man2/syscalls.2.html\par}
Дата обращения: 24.12.2026.

\bibitem{sed}
GNU sed. Руководство. Электронный ресурс.\\
{\small\ttfamily\raggedright
https://www.gnu.org/software/sed/manual/sed.html\par}
Дата обращения: 24.12.2026.
\end{thebibliography}
'''
put(SRC + '/literature.tex', lit)

st = '/tmp/st_lab1'
shutil.rmtree(st, ignore_errors=True)
os.makedirs(st)
shutil.copytree(REP + '/styles', st + '/styles')
shutil.copytree(SRC, st + '/src')
shutil.copytree(INC, st + '/inc')
put(st + '/report.tex', rep.replace('{lab1/report}', '{.}'))
newz = '/tmp/lab1_new.zip'
with zipfile.ZipFile(newz, 'w', zipfile.ZIP_DEFLATED) as z:
    for base, dirs, files in os.walk(st):
        for f in files:
            full = os.path.join(base, f)
            z.write(full, os.path.relpath(full, st).replace(os.sep, '/'))
d = '/tmp/chk_lab1'
shutil.rmtree(d, ignore_errors=True)
zipfile.ZipFile(newz).extractall(d)
open(d + '/tempora.sty', 'w').write('\\ProvidesPackage{tempora}\\DeclareOption*{}\\ProcessOptions\\relax\n')
for i in range(2):
    r = subprocess.run(['timeout', '120', 'pdflatex', '-interaction=batchmode', '-halt-on-error', 'report.tex'], cwd=d, stdin=subprocess.DEVNULL, capture_output=True)
log = open(d + '/report.log', encoding='utf8', errors='replace').read()
errs = [l for l in log.splitlines() if l.startswith('!') or 'not found' in l][:4]
ok = r.returncode == 0 and os.path.exists(d + '/report.pdf')
if ok:
    shutil.copyfile(newz, '/mnt/c/Users/Гриша/OneDrive/Desktop/lab1_overleaf.zip')
print('compile ok', ok, errs)
print(total, uniq, round(ms, 3), err, pre, mid, post)
print(open(INC + '/trace_excerpt.txt', encoding='utf8').read())