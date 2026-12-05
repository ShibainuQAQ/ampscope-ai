<#
.SYNOPSIS
    AmpScope AI 一键打包桌面端 .exe 骨架脚本（TODO：待补充 PyInstaller spec 与图标资源）。
.DESCRIPTION
    1. 构建 frontend 生产静态资源
    2. 将 frontend/dist 复制到 backend/app/static
    3. 使用 PyInstaller 打包 backend/app/main.py（需提前在虚拟环境中执行 pip install pyinstaller）
#>

$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
$FrontendDir = Join-Path $RootDir "frontend"
$BackendDir = Join-Path $RootDir "backend"
$StaticTargetDir = Join-Path $BackendDir "app\static"

Write-Host "[1/3] Building frontend..."
Push-Location $FrontendDir
try {
    npm run build
}
finally {
    Pop-Location
}

Write-Host "[2/3] Syncing frontend/dist -> backend/app/static..."
if (Test-Path $StaticTargetDir) {
    Remove-Item -Recurse -Force $StaticTargetDir
}
Copy-Item -Recurse -Force (Join-Path $FrontendDir "dist") $StaticTargetDir

Write-Host "[3/3] Packaging executable with PyInstaller (TODO)..."
# 提示：请先执行 .\.venv\Scripts\python -m pip install pyinstaller
# TODO: 创建正式入口启动器（自动拉起 uvicorn 并打开浏览器）后替换为对应入口脚本
Push-Location $BackendDir
try {
    .\.venv\Scripts\python -m PyInstaller `
        --noconfirm `
        --onefile `
        --name "ampscope-ai" `
        --add-data "app/static;app/static" `
        app/main.py
}
finally {
    Pop-Location
}
