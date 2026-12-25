import os, shutil, subprocess, zipfile
root = '/mnt/c/Users/Гриша/OneDrive/Desktop/OS_Labs/Operation-Systems/'
zp = '/mnt/c/Users/Гриша/OneDrive/Desktop/lab5_overleaf.zip'
old = open(root + 'check_logs/o5.txt', encoding='utf-8-sig').read().strip()
new = open(root + 'check_logs/n5.txt', encoding='utf-8-sig').read().strip()
st = '/tmp/fix_lab5'
shutil.rmtree(st, ignore_errors=True)
zipfile.ZipFile(zp).extractall(st)
p = st + '/report/thinks.tex'
t = open(p, encoding='utf8').read()
print('zip thinks has old text:', old in t)
open(p, 'w', encoding='utf8').write(t.replace(old, new))
newz = '/tmp/lab5_new.zip'
with zipfile.ZipFile(newz, 'w', zipfile.ZIP_DEFLATED) as z:
    for base, dirs, files in os.walk(st):
        for f in files:
            full = os.path.join(base, f)
            z.write(full, os.path.relpath(full, st).replace(os.sep, '/'))
d = '/tmp/chk_lab5'
shutil.rmtree(d, ignore_errors=True)
zipfile.ZipFile(newz).extractall(d)
open(d + '/tempora.sty', 'w').write('\\ProvidesPackage{tempora}\\DeclareOption*{}\\ProcessOptions\\relax\n')
for i in range(2):
    r = subprocess.run(['timeout', '120', 'pdflatex', '-interaction=batchmode', '-halt-on-error', 'report.tex'], cwd=d, stdin=subprocess.DEVNULL, capture_output=True)
ok = r.returncode == 0 and os.path.exists(d + '/report.pdf')
if ok:
    shutil.copyfile(newz, zp)
print('lab5 zip compile ok:', ok)