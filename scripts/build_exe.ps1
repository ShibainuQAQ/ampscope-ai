<#
.SYNOPSIS
    构建 AmpScope AI Windows 可执行文件。
.DESCRIPTION
    1. 构建 frontend 生产静态资源
    2. 将 frontend/dist 复制到 backend/app/static
    3. 使用 backend/build_exe.spec 将启动器与资源打包为单个 .exe
#>

$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
$FrontendDir = Join-Path $RootDir "frontend"
$BackendDir = Join-Path $RootDir "backend"
$AppDir = Join-Path $BackendDir "app"
$StaticTargetDir = Join-Path $AppDir "static"
$FrontendDist = Join-Path $FrontendDir "dist"
$PythonExe = Join-Path $BackendDir ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $PythonExe -PathType Leaf)) {
    throw "请先创建 backend/.venv，并安装后端依赖和 PyInstaller。"
}

Write-Host "[1/3] Building frontend..."
Push-Location $FrontendDir
try {
    npm.cmd run build
    if ($LASTEXITCODE -ne 0) {
        throw "前端构建失败，退出码 $LASTEXITCODE。"
    }
}
finally {
    Pop-Location
}

Write-Host "[2/3] Syncing frontend/dist -> backend/app/static..."
if (-not (Test-Path -LiteralPath (Join-Path $FrontendDist "index.html") -PathType Leaf)) {
    throw "前端构建产物缺少 index.html。"
}
if (Test-Path -LiteralPath $StaticTargetDir) {
    $StaticDirectory = Get-Item -LiteralPath $StaticTargetDir -Force
    $ExpectedPath = [System.IO.Path]::GetFullPath((Join-Path $RootDir "backend\app\static"))
    $ParentDirectories = Get-Item -LiteralPath @($BackendDir, $AppDir) -Force
    $ReparsePoints = @($StaticDirectory) + @($ParentDirectories) | Where-Object {
        $_.Attributes -band [System.IO.FileAttributes]::ReparsePoint
    }
    if ($StaticDirectory.FullName -ne $ExpectedPath -or -not $StaticDirectory.PSIsContainer -or $ReparsePoints) {
        throw "静态资源目录路径异常：$StaticTargetDir"
    }
    Remove-Item -LiteralPath $StaticDirectory.FullName -Recurse -Force
}
Copy-Item -LiteralPath $FrontendDist -Destination $StaticTargetDir -Recurse

Write-Host "[3/3] Packaging executable with PyInstaller..."
Push-Location $BackendDir
try {
    & $PythonExe -m PyInstaller --noconfirm build_exe.spec
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller 打包失败，退出码 $LASTEXITCODE。"
    }
}
finally {
    Pop-Location
}

# Publish only a complete, verified build to the tracked launcher.
$BuiltExe = Join-Path $BackendDir 'dist\ampscope-ai.exe'
$Launcher = Join-Path $RootDir 'ampscope-ai.exe'
$Stage = Join-Path $RootDir ('.ampscope-' + [guid]::NewGuid() + '.tmp')
try {
    Copy-Item -LiteralPath $BuiltExe -Destination $Stage
    if ((Get-FileHash $Stage).Hash -ne (Get-FileHash $BuiltExe).Hash) {
        throw 'Executable copy failed verification.'
    }
    if (Test-Path -LiteralPath $Launcher) {
        [IO.File]::Replace($Stage, $Launcher, (Join-Path $BackendDir 'dist\previous-launcher.exe'))
    } else {
        [IO.File]::Move($Stage, $Launcher)
    }
    Write-Host "Ready: $Launcher"
} finally {
    if (Test-Path -LiteralPath $Stage) { Remove-Item -LiteralPath $Stage }
}
