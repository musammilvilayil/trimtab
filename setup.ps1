# Installs everything TrimTab needs on this Windows computer. Double-click setup.bat to run it.
#
#   setup.bat            install everything, then start the app
#   setup.bat -NoStart   install only
#
# Finished steps are skipped, so it can be run again after an interruption or an update.
# The app gets its own Python and changes nothing else on the computer. Two folders are used, still with its earlier name:
#   %USERPROFILE%\.venvs\explainable-tabpfn   Python packages (XTAB_ENV chooses another folder)
#   %USERPROFILE%\.explainable-tabpfn         TabPFN, your tables and results (XTAB_DATA chooses another folder)
param([switch]$NoStart)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$data = if ($env:XTAB_DATA) { $env:XTAB_DATA } else { Join-Path $env:USERPROFILE '.explainable-tabpfn' }
$venv = if ($env:XTAB_ENV) { $env:XTAB_ENV } else { Join-Path $env:USERPROFILE '.venvs\explainable-tabpfn' }
$venvPython = Join-Path $venv 'Scripts\python.exe'
$downloads = Join-Path $data 'downloads'
$frontend = Join-Path $root 'frontend'

# Fixed versions, checked against their SHA-256 hash. These are the ones the app was tested with.
$pythonVersion = '3.12.10'
$pythonHash = '0EB85C2DFCCCCF1B17352DE4C397F69194035B7D37149EACC16F1147D93DE3B8'
$nodeVersion = '26.15.1'
$nodeHash = 'D2547F11D5F9B9D227C73AE32CE7C47EA9ACFDF1FE77421268909C5E0C37DE1E'

function Write-Step($text) { Write-Host "`n$text" -ForegroundColor Cyan }
function Write-Done($text) { Write-Host "  OK  $text" -ForegroundColor Green }

function Get-Download($name, $url, $file, $hash, $signer) {
    # Downloads a file, continues after an interruption, and accepts it only with the right hash or signature.
    $target = Join-Path $downloads $file
    $part = "$target.part"
    foreach ($try in 1..6) {
        if (-not (Test-Path -LiteralPath $target)) {
            Write-Host "  Downloading $name ..."
            & "$env:WINDIR\System32\curl.exe" -f -L -C - --connect-timeout 30 --progress-bar -o $part $url
            if ($LASTEXITCODE -ne 0) {
                if ($LASTEXITCODE -in 22, 33 -and (Test-Path -LiteralPath $part)) { Remove-Item -LiteralPath $part }
                Write-Host "  The download stopped (curl code $LASTEXITCODE). Trying again ..."
                Start-Sleep -Seconds 3
                continue
            }
            Move-Item -LiteralPath $part -Destination $target
        }
        if ($hash) { $good = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash -eq $hash }
        else {
            $signature = Get-AuthenticodeSignature -LiteralPath $target
            $good = $signature.Status -eq 'Valid' -and $signature.SignerCertificate.Subject -match "(^|, )O=`"?$([regex]::Escape($signer))"
        }
        if ($good) { return $target }
        Remove-Item -LiteralPath $target
        Write-Host "  The file was damaged or is not the expected one. Trying again ..."
    }
    throw "$name could not be downloaded. Check the internet connection and run setup.bat again."
}

function Expand-Package($archive, $folder, $inside) {
    # Unpacks beside the final place first, so an interrupted run never leaves half a program behind.
    $temporary = "$folder.unpacking"
    if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary -Recurse -Force }
    New-Item -ItemType Directory -Path $temporary | Out-Null
    & "$env:WINDIR\System32\tar.exe" -xf $archive -C $temporary
    if ($LASTEXITCODE -ne 0) { throw "$archive could not be unpacked. Is the disk full?" }
    Move-Item -LiteralPath (Join-Path $temporary $inside) -Destination $folder
    Remove-Item -LiteralPath $temporary -Recurse -Force
    Remove-Item -LiteralPath $archive
}

function Test-Program($file, $arguments) {
    # True if the program runs and reports success. Its output and error messages are not shown.
    $ErrorActionPreference = 'SilentlyContinue'
    & $file @arguments *> $null
    return $LASTEXITCODE -eq 0
}

function Find-Node {
    # The folder of a Node.js that is new enough: the installed one, or a copy for this app alone.
    $installed = Get-Command node.exe -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($installed) {
        $folder = Split-Path $installed.Source
        $version = & $installed.Source -p 'process.versions.node'
        if ([version]$version -ge [version]'22.22.0' -and (Test-Path -LiteralPath "$folder\npm.cmd")) { return $folder }
    }
    $own = Join-Path $data "node-$nodeVersion"
    if (-not (Test-Path -LiteralPath "$own\node.exe")) {
        $name = "node-v$nodeVersion-win-x64"
        $archive = Get-Download "Node.js $nodeVersion (40 MB)" "https://nodejs.org/dist/v$nodeVersion/$name.zip" "$name.zip" $nodeHash
        Expand-Package $archive $own $name
    }
    return $own
}

try {
    Write-Host 'TrimTab setup' -ForegroundColor White
    Write-Host 'This needs an internet connection the first time. Depending on its speed it takes 5 to 30 minutes.'
    if (-not [Environment]::Is64BitOperatingSystem) { throw 'The app needs a 64-bit Windows.' }
    if (-not (Test-Path "$env:WINDIR\System32\curl.exe")) { throw 'The app needs Windows 10 version 1803 or newer.' }
    New-Item -ItemType Directory -Force -Path $downloads | Out-Null
    # Windows marks files from a downloaded ZIP and asks about each one. The person started this setup, so clear that here.
    Get-ChildItem -LiteralPath $root -File | Unblock-File

    $ready = Join-Path $venv 'ready.txt'
    if (-not (Test-Path -LiteralPath $ready)) {
        $drive = New-Object IO.DriveInfo ([IO.Path]::GetPathRoot([IO.Path]::GetFullPath($venv)))
        $free = [math]::Round($drive.AvailableFreeSpace / 1GB, 1)
        if ($free -lt 3) { throw "Drive $($drive.Name) has $free GB free. The setup needs about 3 GB." }
    }

    Write-Step '1 of 4  Python'
    $works = (Test-Path -LiteralPath $venvPython) -and (Test-Program $venvPython @('-c', 'import sys; sys.exit(sys.version_info < (3, 12))'))
    if (-not $works) {
        $python = Join-Path $data "python-$pythonVersion"
        if (-not (Test-Path -LiteralPath "$python\python.exe")) {
            $archive = Get-Download "Python $pythonVersion (14 MB)" "https://api.nuget.org/v3-flatcontainer/python/$pythonVersion/python.$pythonVersion.nupkg" "python-$pythonVersion.zip" $pythonHash
            Expand-Package $archive $python 'tools'
        }
        & "$python\python.exe" -m venv --clear $venv
        if ($LASTEXITCODE -ne 0) { throw 'The Python environment could not be created.' }
    }
    Write-Done 'Python'

    Write-Step '2 of 4  Python packages'
    # PyTorch needs Microsoft's C++ runtime. Most computers have it already.
    $missing = 'vcruntime140.dll', 'vcruntime140_1.dll', 'msvcp140.dll' | Where-Object { -not (Test-Path "$env:WINDIR\System32\$_") }
    if ($missing) {
        $installer = Get-Download 'Microsoft Visual C++ runtime (25 MB)' 'https://aka.ms/vs/17/release/vc_redist.x64.exe' 'vc_redist.x64.exe' $null 'Microsoft Corporation'
        Write-Host '  Windows now asks for permission to install the Microsoft Visual C++ runtime. Choose Yes.'
        $process = Start-Process -FilePath $installer -ArgumentList '/install /passive /norestart' -PassThru -Wait
        if ($process.ExitCode -notin 0, 1638, 3010) { throw "The Microsoft Visual C++ runtime was not installed (code $($process.ExitCode)). PyTorch needs it." }
    }
    $requirements = Join-Path $root 'backend\requirements.txt'
    $wanted = (Get-FileHash -LiteralPath $requirements).Hash
    if (-not (Test-Path -LiteralPath $ready) -or (Get-Content -LiteralPath $ready -TotalCount 1) -ne $wanted) {
        Write-Host '  This is the largest part. PyTorch alone is more than 100 MB.'
        & $venvPython -m pip install --disable-pip-version-check -r $requirements
        if ($LASTEXITCODE -ne 0) { throw 'The Python packages could not be installed. Check the internet connection and run setup.bat again.' }
        Set-Content -LiteralPath $ready -Value $wanted -Encoding ASCII
    }
    Write-Done 'Packages'

    Write-Step '3 of 4  Pages'
    $page = Join-Path $frontend 'dist\index.html'
    $sources = @(Get-ChildItem -LiteralPath "$frontend\src", "$frontend\public" -Recurse -File) + @(Get-ChildItem -LiteralPath $frontend -File)
    $changed = ($sources | Measure-Object -Property LastWriteTime -Maximum).Maximum
    if (-not (Test-Path -LiteralPath $page) -or (Get-Item -LiteralPath $page).LastWriteTime -lt $changed) {
        $env:PATH = "$(Find-Node);$env:PATH"
        Push-Location -LiteralPath $frontend
        try {
            & npm.cmd install --no-audit --no-fund
            if ($LASTEXITCODE -ne 0) { throw 'The parts of the pages could not be installed. Check the internet connection and run setup.bat again.' }
            & npm.cmd run build
            if ($LASTEXITCODE -ne 0) { throw 'The pages could not be built. The reason is above.' }
        }
        finally { Pop-Location }
    }
    Write-Done 'Pages'

    Write-Step '4 of 4  TabPFN'
    Write-Host '  Downloading the model if it is not here yet (28 MB), then making a first prediction ...'
    $check = @'
import numpy as np
from app import main, model
X = np.random.default_rng(0).normal(size=(80, 3))
y = (X[:, 0] > 0).astype(int)
answers = model.fit(X, y, np.zeros(3, bool), 0, 1)(X).argmax(axis=1)
assert (answers == y).mean() > 0.9
'@
    $env:HF_HUB_VERBOSITY = 'error'  # no advice about accounts at the download service
    Push-Location -LiteralPath (Join-Path $root 'backend')
    try { & $venvPython -c $check } finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { throw 'TabPFN does not work yet. The reason is above. Check the internet connection and run setup.bat again.' }
    Write-Done 'TabPFN works. From now on, START.bat starts the app, also without internet.'
    exit 0
}
catch {
    Write-Host "`n$($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
