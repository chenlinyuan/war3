$ErrorActionPreference = "Stop"
$app = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Split-Path -Parent (Split-Path -Parent $app)
$python = Join-Path $root ".venv\Scripts\python.exe"
$installName = "ALAS-Classic-v2"
if (-not (Test-Path -LiteralPath $python)) {
    $python = "python"
}
Push-Location $root
try {
    $env:ALAS_CLASSIC_INSTALL_NAME = $installName
    & $python -m PyInstaller --noconfirm --clean `
        (Join-Path $app "ALAS-Classic.spec")

    $target = Join-Path $root "dist\$installName\ALAS-Classic.exe"
    if (-not (Test-Path -LiteralPath $target)) {
        throw "classic executable was not built: $target"
    }
    $desktop = [Environment]::GetFolderPath("Desktop")
    $shortcutPath = Join-Path $desktop "ALAS-Classic.exe - 快捷方式.lnk"
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($shortcutPath)
    $shortcut.TargetPath = $target
    $shortcut.WorkingDirectory = Split-Path -Parent $target
    $shortcut.Save()
    $check = $shell.CreateShortcut($shortcutPath)
    if ($check.TargetPath -ne $target) {
        throw "shortcut target update failed: $($check.TargetPath)"
    }
    [Runtime.InteropServices.Marshal]::ReleaseComObject($check) | Out-Null
    [Runtime.InteropServices.Marshal]::ReleaseComObject($shortcut) | Out-Null
    [Runtime.InteropServices.Marshal]::ReleaseComObject($shell) | Out-Null
}
finally {
    Remove-Item Env:\ALAS_CLASSIC_INSTALL_NAME -ErrorAction SilentlyContinue
    Pop-Location
}
