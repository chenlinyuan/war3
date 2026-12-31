$ErrorActionPreference = "Stop"
$app = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Split-Path -Parent (Split-Path -Parent $app)
$buildTime = Get-Date -Format "yyyy-MM-dd HH:mm"
$buildDate = $buildTime.Substring(0, 10)
$versionFile = Join-Path $app "classic_version.py"
$versionSource = [IO.File]::ReadAllText(
    $versionFile,
    [Text.Encoding]::UTF8
)
$versionMatch = [regex]::Match(
    $versionSource,
    '(?m)^APP_VERSION\s*=\s*"([^"]+)"'
)
if (-not $versionMatch.Success) {
    throw "APP_VERSION was not found in $versionFile"
}
$versionLabel = $versionMatch.Groups[1].Value
$python = Join-Path $root ".venv\Scripts\python.exe"
$installName = "ALAS-Classic-v51"
if (-not (Test-Path -LiteralPath $python)) {
    $python = "python"
}
Push-Location $root
try {
    $versionText = @(
        "APP_VERSION = `"$versionLabel`""
        "BUILD_DATE = `"$buildDate`""
        "BUILD_TIME = `"$buildTime`""
    ) -join "`n"
    [IO.File]::WriteAllText(
        $versionFile,
        $versionText + "`n",
        (New-Object System.Text.UTF8Encoding($false))
    )
    Write-Host (
        "Version: " + $versionLabel + "; Build time: " + $buildTime
    )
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
    $packedLabel = [string][char]0xFF5C + [string][char]0x6253 + [string][char]0x5305 + [string][char]0x65F6 + [string][char]0x95F4
    $expectedDescription = "ALAS Classic " + $versionLabel + $packedLabel + " " + $buildTime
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
    Write-Host ("Updated shortcut: " + $shortcutPath)
    Write-Host ("Shortcut description: " + $expectedDescription)
}
finally {
    Remove-Item Env:\ALAS_CLASSIC_INSTALL_NAME -ErrorAction SilentlyContinue
    Pop-Location
}
