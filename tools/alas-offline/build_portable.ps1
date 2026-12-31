param(
    [string]$DistPath
)

$ErrorActionPreference = "Stop"
$AppDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root = (Resolve-Path (Join-Path $AppDir "..\..")).Path
$BuildTime = Get-Date -Format "yyyy-MM-dd HH:mm"
$BuildDate = $BuildTime.Substring(0, 10)
$VersionFile = Join-Path $AppDir "version.py"
$VersionSource = [IO.File]::ReadAllText(
    $VersionFile,
    [Text.Encoding]::UTF8
)
$VersionMatch = [regex]::Match(
    $VersionSource,
    '(?m)^APP_VERSION\s*=\s*"([^"]+)"'
)
if (-not $VersionMatch.Success) {
    throw "APP_VERSION was not found in $VersionFile"
}
$AppVersion = $VersionMatch.Groups[1].Value
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$Requirements = Join-Path $AppDir "requirements.txt"
if (-not (Test-Path -LiteralPath $Python)) {
    throw (
        "Build environment not found: $Python`n" +
        "Create it with:`n" +
        "  py -3.13 -m venv .venv`n" +
        "  .\.venv\Scripts\python.exe -m pip install -r $Requirements"
    )
}

$Dist = if ($DistPath) {
    [System.IO.Path]::GetFullPath($DistPath)
} else {
    Join-Path $Root "dist"
}
$Build = Join-Path $Root "build\alas-offline"
$Name = "ALAS-Offline"
$BuildCache = Join-Path $Root ".alas-cache\build"
$BuildTemp = Join-Path $BuildCache "temp"
$PyInstallerCache = Join-Path $BuildCache "pyinstaller"
New-Item -ItemType Directory -Path $BuildTemp -Force | Out-Null
New-Item -ItemType Directory -Path $PyInstallerCache -Force | Out-Null
$env:PYINSTALLER_CONFIG_DIR = $PyInstallerCache
$env:TEMP = $BuildTemp
$env:TMP = $BuildTemp
$WingSource = Join-Path $Root "maps\_wing_src"
if (-not (Test-Path -LiteralPath $WingSource -PathType Container)) {
    throw "Required wing asset directory not found: $WingSource"
}
$EncyclopediaFolder = -join @([char]0x767E, [char]0x79D1)
$EncyclopediaSource = Join-Path (Join-Path $Root "docs") $EncyclopediaFolder
$EncyclopediaIndex = Join-Path $EncyclopediaSource "index.html"
if (-not (Test-Path -LiteralPath $EncyclopediaIndex -PathType Leaf)) {
    throw "Required encyclopedia page not found: $EncyclopediaIndex"
}

$VersionText = @(
    "APP_VERSION = `"$AppVersion`""
    "BUILD_DATE = `"$BuildDate`""
    "BUILD_TIME = `"$BuildTime`""
) -join "`n"
[IO.File]::WriteAllText(
    $VersionFile,
    $VersionText + "`n",
    (New-Object System.Text.UTF8Encoding($false))
)
Write-Host (
    "Version: " + $AppVersion + "; Build time: " + $BuildTime
)

$PyArgs = @(
    "-m", "PyInstaller",
    "--noconfirm",
    "--clean",
    "--distpath", $Dist,
    "--workpath", $Build,
    (Join-Path $AppDir "ALAS-Offline.spec")
)

& $Python @PyArgs
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed with exit code $LASTEXITCODE"
}

$Exe = Join-Path $Dist "$Name\$Name.exe"
$WorkerExe = Join-Path $Dist "$Name\$Name-Worker.exe"
$CliExe = Join-Path $Dist "$Name\$Name-CLI.exe"
if (-not (Test-Path -LiteralPath $Exe)) {
    throw "Build finished but executable is missing: $Exe"
}
if (-not (Test-Path -LiteralPath $WorkerExe)) {
    throw "Build finished but worker executable is missing: $WorkerExe"
}
Copy-Item -LiteralPath $WorkerExe -Destination $CliExe -Force
Copy-Item -LiteralPath (Join-Path $AppDir "README.md") `
    -Destination (Join-Path $Dist "$Name\README.md") -Force
$DocsDestination = Join-Path $Dist "$Name\docs"
New-Item -ItemType Directory -Path $DocsDestination -Force | Out-Null
Copy-Item -LiteralPath $EncyclopediaSource `
    -Destination $DocsDestination -Recurse -Force
$PackagedEncyclopediaIndex = Join-Path $DocsDestination (
    $EncyclopediaFolder + "\index.html"
)
if (-not (Test-Path -LiteralPath $PackagedEncyclopediaIndex -PathType Leaf)) {
    throw "Packaged encyclopedia page is missing: $PackagedEncyclopediaIndex"
}

Get-Item -LiteralPath $Exe, $WorkerExe |
    Select-Object FullName, Length, LastWriteTime
