import os, re, shutil, subprocess, zipfile
zp = '/mnt/c/Users/Гриша/OneDrive/Desktop/lab3_overleaf.zip'
st = '/tmp/fix_lab3'
shutil.rmtree(st, ignore_errors=True)
zipfile.ZipFile(zp).extractall(st)
ren = []
for base, dirs, files in os.walk(st):
    for f in files:
        if f.endswith('.log'):
            os.rename(os.path.join(base, f), os.path.join(base, f + '.txt'))
            ren.append(f)
for base, dirs, files in os.walk(st):
    for f in files:
        if f.endswith('.tex'):
            p = os.path.join(base, f)
            t = open(p, encoding='utf8').read()
            t2 = re.sub(r'(\.log)(?=[}\s,])', r'\1.txt', t)
            if t2 != t:
                open(p, 'w', encoding='utf8').write(t2)
new = '/tmp/lab3_overleaf_new.zip'
with zipfile.ZipFile(new, 'w', zipfile.ZIP_DEFLATED) as z:
    for base, dirs, files in os.walk(st):
        for f in files:
            full = os.path.join(base, f)
            z.write(full, os.path.relpath(full, st).replace(os.sep, '/'))
d = '/tmp/chk_lab3'
shutil.rmtree(d, ignore_errors=True)
zipfile.ZipFile(new).extractall(d)
open(d + '/tempora.sty', 'w').write('\\ProvidesPackage{tempora}\\DeclareOption*{}\\ProcessOptions\\relax\n')
for i in range(2):
    r = subprocess.run(['timeout', '120', 'pdflatex', '-interaction=batchmode', '-halt-on-error', 'report.tex'], cwd=d, stdin=subprocess.DEVNULL, capture_output=True)
log = open(d + '/report.log', encoding='utf8', errors='replace').read()
errs = [l for l in log.splitlines() if l.startswith('!') or 'not found' in l][:4]
ok = r.returncode == 0 and os.path.exists(d + '/report.pdf')
if ok:
    shutil.copyfile(new, zp)
print('renamed', len(ren), 'rc', r.returncode, ok, errs)
print([l.strip() for l in open(st + '/report/benchmark.tex', encoding='utf8') if 'small' in l])