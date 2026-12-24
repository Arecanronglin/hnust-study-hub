$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
$url = 'http://127.0.0.1:8792/'
$health = 'http://127.0.0.1:8792/api/health'

function Test-Running {
  try {
    $r = Invoke-WebRequest -UseBasicParsing -Uri $health -TimeoutSec 2
    return ($r.StatusCode -eq 200)
  } catch {
    return $false
  }
}

if (Test-Running) {
  Write-Host '湖科大学习台已经在运行，正在打开浏览器...' -ForegroundColor Green
  Start-Process $url
  Start-Sleep -Seconds 1
  exit 0
}

if (-not (Test-Path '.venv\Scripts\python.exe')) {
  Write-Host '[首次运行] 正在创建 Python 环境...' -ForegroundColor Yellow
  if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 -m venv .venv
  } else {
    & python -m venv .venv
  }
  if (-not (Test-Path '.venv\Scripts\python.exe')) {
    Write-Host '创建虚拟环境失败：请先安装 Python 3.11 或更高版本，再重试。' -ForegroundColor Red
    exit 1
  }
  & '.venv\Scripts\python.exe' -m pip install -r requirements.txt
  if ($LASTEXITCODE -ne 0) {
    Write-Host '依赖安装失败，请检查网络后重试。' -ForegroundColor Red
    exit 1
  }
}

Write-Host ''
Write-Host '  湖科大学习台正在启动...' -ForegroundColor Cyan
Write-Host '  浏览器会自动打开 http://127.0.0.1:8792'
Write-Host '  使用期间请不要关闭这个窗口（关闭即停止服务）。'
Write-Host ''

& '.venv\Scripts\python.exe' server.py
if ($LASTEXITCODE -ne 0) {
  Write-Host '服务异常退出，请把上面的报错信息发给助手。' -ForegroundColor Red
  exit 1
}
