import os, shutil, subprocess, zipfile
R = '/mnt/c/Users/Гриша/OneDrive/Desktop/OS_Labs/Operation-Systems/'
D = '/mnt/c/Users/Гриша/OneDrive/Desktop/'
def rd(p):
    return open(p, encoding='utf8').read()
def wr(p, t):
    open(p, 'w', encoding='utf8').write(t)
for n in (2, 4):
    st = '/tmp/st_lab%d' % n
    shutil.rmtree(st, ignore_errors=True)
    os.makedirs(st)
    shutil.copytree(R + 'lab%d/report/styles' % n, st + '/styles')
    sty = st + '/styles/log-style.sty'
    wr(sty, rd(sty).replace('extendedchars,', 'extendedchars=false,'))
    shutil.copytree(R + 'lab%d/code' % n, st + '/code')
    rep = rd(R + 'lab%d/report/report.tex' % n)
    if n == 2:
        shutil.copytree(R + 'lab2/report/src', st + '/report')
        rep = rep.replace('lab2/report/', 'report/')
        tdir = st + '/report'
    else:
        shutil.copytree(R + 'lab4/report/src', st + '/src')
        shutil.copytree(R + 'lab4/report/inc', st + '/inc')
        rep = rep.replace('{lab4/report}', '{.}').replace('{lab4/code}', '{code}').replace('{common/code}', '{code}')
        tdir = st + '/src'
    wr(st + '/report.tex', rep)
    for f in os.listdir(tdir):
        if f.endswith('.tex'):
            p = tdir + '/' + f
            wr(p, rd(p).replace('lab%d/code/' % n, 'code/').replace('lab%d/report/' % n, 'report/'))
    newz = '/tmp/lab%d_new.zip' % n
    with zipfile.ZipFile(newz, 'w', zipfile.ZIP_DEFLATED) as z:
        for base, dirs, files in os.walk(st):
            for f in files:
                full = os.path.join(base, f)
                z.write(full, os.path.relpath(full, st).replace(os.sep, '/'))
    d = '/tmp/chk_lab%d' % n
    shutil.rmtree(d, ignore_errors=True)
    zipfile.ZipFile(newz).extractall(d)
    open(d + '/tempora.sty', 'w').write('\\ProvidesPackage{tempora}\\DeclareOption*{}\\ProcessOptions\\relax\n')
    for i in range(2):
        r = subprocess.run(['timeout', '120', 'pdflatex', '-interaction=batchmode', '-halt-on-error', 'report.tex'], cwd=d, stdin=subprocess.DEVNULL, capture_output=True)
    log = open(d + '/report.log', encoding='utf8', errors='replace').read()
    errs = [l for l in log.splitlines() if l.startswith('!') or 'not found' in l][:4]
    ok = r.returncode == 0 and os.path.exists(d + '/report.pdf')
    if ok:
        shutil.copyfile(newz, D + 'lab%d_overleaf.zip' % n)
    print('lab', n, 'ok', ok, errs, flush=True)