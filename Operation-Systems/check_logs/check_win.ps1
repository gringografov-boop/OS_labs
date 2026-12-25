$os = Split-Path $PSScriptRoot
Set-Location $os
$log = "$os\check_logs"
$env:PYTHONIOENCODING = 'utf-8'
$names = @{ 2 = 'lab2_parent.exe'; 4 = 'lab4_parent.exe'; 5 = 'lab5_static.exe' }
foreach ($L in 2, 4, 5) {
    $d = "build-chk-win$L"
    cmake -S . -B $d "-DLAB=$L" *> "$log\lab${L}_win_build.txt"
    cmake --build $d --config Release *>> "$log\lab${L}_win_build.txt"
    "build exit: $LASTEXITCODE" | Out-File -Append "$log\lab${L}_win_build.txt"
    $exe = Get-ChildItem "$d\bin" -Recurse -Filter $names[$L] -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($exe) {
        $a = $exe.FullName
        if ($L -eq 5) { $a = $exe.DirectoryName }
        python "lab$L\tests\test_lab$L.py" $a *> "$log\lab${L}_win_test.txt"
        "exit $LASTEXITCODE" | Out-File -Append "$log\lab${L}_win_test.txt"
    } else {
        'exe not found' | Out-File "$log\lab${L}_win_test.txt"
    }
}
wsl --cd $os -e bash -c 'python3 lab2/tests/test_lab2.py build-chk2/bin/lab2/lab2_parent > check_logs/lab2_wsl_test.txt 2>&1; echo exit $? >> check_logs/lab2_wsl_test.txt'
Get-Date | Out-File "$log\win_done2.txt"
