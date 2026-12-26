$ErrorActionPreference = "Stop"
$app = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Split-Path -Parent (Split-Path -Parent $app)
$python = Join-Path $root ".venv\Scripts\python.exe"
$installName = "ALAS-Classic-v37"
$versionLabel = "classic-v37"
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
    $shortcutSuffix = " - " + (
        [char]0x5FEB
    ) + (
        [char]0x6377
    ) + (
        [char]0x65B9
    ) + (
        [char]0x5F0F
    )
    $shortcutPath = Join-Path $desktop (
        "ALAS-Classic.exe" + $shortcutSuffix + ".lnk"
    )
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($shortcutPath)
    $originalArguments = $shortcut.Arguments
    $expectedIcon = "$target,0"
    $expectedDescription = "ALAS Classic $versionLabel"
    $shortcut.TargetPath = $target
    $shortcut.WorkingDirectory = Split-Path -Parent $target
    $shortcut.IconLocation = $expectedIcon
    $shortcut.Description = $expectedDescription
    $shortcut.Save()
    $check = $shell.CreateShortcut($shortcutPath)
    if ($check.TargetPath -ne $target) {
        throw "shortcut target update failed: $($check.TargetPath)"
    }
    if ($check.WorkingDirectory -ne (Split-Path -Parent $target)) {
        throw "shortcut working directory update failed: $($check.WorkingDirectory)"
    }
    if ($check.IconLocation -ne $expectedIcon) {
        throw "shortcut icon update failed: $($check.IconLocation)"
    }
    if ($check.Description -ne $expectedDescription) {
        throw "shortcut description update failed: $($check.Description)"
    }
    if ($check.Arguments -ne $originalArguments) {
        throw "shortcut arguments changed: $($check.Arguments)"
    }
    [Runtime.InteropServices.Marshal]::ReleaseComObject($check) | Out-Null
    [Runtime.InteropServices.Marshal]::ReleaseComObject($shortcut) | Out-Null
    [Runtime.InteropServices.Marshal]::ReleaseComObject($shell) | Out-Null
}
finally {
    Remove-Item Env:\ALAS_CLASSIC_INSTALL_NAME -ErrorAction SilentlyContinue
    Pop-Location
}
