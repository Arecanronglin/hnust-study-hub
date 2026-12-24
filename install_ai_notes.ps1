$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
$venvPy = Join-Path $root '.venv\Scripts\python.exe'
$dataDir = Join-Path $root 'data'
if (-not (Test-Path $dataDir)) { New-Item -ItemType Directory -Path $dataDir -Force | Out-Null }
$log = Join-Path $dataDir 'setup-ai.log'

function Write-Step([string]$msg) { Write-Host "`n== $msg" -ForegroundColor Cyan }
function Write-Ok([string]$msg) { Write-Host "  [OK] $msg" -ForegroundColor Green }
function Write-Warn2([string]$msg) { Write-Host "  [!] $msg" -ForegroundColor Yellow }

if (-not (Test-Path $venvPy)) {
  Write-Host ''
  Write-Host '  还没装基础环境。请先双击 启动.bat 完成一次基础安装，再运行本脚本。' -ForegroundColor Yellow
  exit 1
}
& $venvPy -c "import fastapi, uvicorn, httpx, lxml, Crypto, qrcode, PIL, playwright" 2>$null
if ($LASTEXITCODE -ne 0) {
  Write-Host ''
  Write-Host '  基础环境不完整：请先双击 启动.bat 完成基础安装，再运行本脚本。' -ForegroundColor Yellow
  exit 1
}

Write-Step '安装 AI 笔记本地转写依赖（faster-whisper / av / zhconv，约 100–200MB，1–3 分钟）...'
$pipArgs = @('-m', 'pip', 'install', '--disable-pip-version-check', '--no-input', '--prefer-binary', '--timeout', '60', '--retries', '2', '-r', 'requirements-ai-notes.txt', '--log', $log)
$ok = $false
foreach ($m in @('https://pypi.tuna.tsinghua.edu.cn/simple', 'https://mirrors.aliyun.com/pypi/simple/', '')) {
  if ($m) {
    Write-Host "  尝试镜像：$m"
    & $venvPy @pipArgs -i $m
  } else {
    Write-Host '  尝试官方源：https://pypi.org/simple'
    & $venvPy @pipArgs
  }
  if ($LASTEXITCODE -eq 0) { $ok = $true; break }
  Write-Warn2 '这个源没成功，自动换下一个…'
}
if (-not $ok) {
  Write-Host ''
  Write-Host '  安装失败。把 data\setup-ai.log 最后 20 行发给作者；也可以稍后重试本脚本。' -ForegroundColor Red
  exit 1
}
& $venvPy -c "import faster_whisper, av, zhconv" 2>$null
if ($LASTEXITCODE -ne 0) {
  Write-Host '  依赖安装了但导入失败，请把 data\setup-ai.log 发给作者。' -ForegroundColor Red
  exit 1
}
Write-Ok 'AI 笔记本地转写依赖安装完成'

Write-Host ''
Write-Host '  首次「上传并转写」时会自动下载语音模型（默认 base 约 141MB）。' -ForegroundColor Cyan
Write-Host '  如果下载慢/失败：可把 faster-whisper 的 small 模型目录放到' -ForegroundColor DarkGray
Write-Host '  D:\HNUSTStudyHub\models\small（目录里要有 model.bin），再重启学习台；' -ForegroundColor DarkGray
Write-Host '  也可以在 AI 笔记页直接粘贴文稿，只让 AI 整理笔记。' -ForegroundColor DarkGray
