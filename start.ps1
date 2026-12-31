param([switch]$SetupOnly)
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
$url = 'http://127.0.0.1:8792/'
$health = 'http://127.0.0.1:8792/api/health'
$dataDir = Join-Path $root 'data'
if (-not (Test-Path $dataDir)) { New-Item -ItemType Directory -Path $dataDir -Force | Out-Null }
$setupLog = Join-Path $dataDir 'setup.log'
$venvPy = Join-Path $root '.venv\Scripts\python.exe'

function Write-Step([string]$msg) { Write-Host "`n== $msg" -ForegroundColor Cyan }
function Write-Ok([string]$msg) { Write-Host "  [OK] $msg" -ForegroundColor Green }
function Write-Warn2([string]$msg) { Write-Host "  [!] $msg" -ForegroundColor Yellow }

function Test-Running {
  try {
    $r = Invoke-WebRequest -UseBasicParsing -Uri $health -TimeoutSec 2
    return ($r.StatusCode -eq 200)
  } catch {
    return $false
  }
}

function Get-PythonFromLauncher {
  $py = Get-Command py -ErrorAction SilentlyContinue
  if (-not $py) { return $null }
  foreach ($ver in @('3.12', '3.11', '3.13', '3.14', '3.10', '3')) {
    $out = & py "-$ver" -c "import sys; print(sys.executable)" 2>$null
    if ($LASTEXITCODE -eq 0 -and $out) {
      $cand = (($out | Select-Object -First 1) + '').Trim()
      if ($cand -and (Test-Path $cand)) { return $cand }
    }
  }
  return $null
}

function Find-Python {
  $p = Get-PythonFromLauncher
  if ($p) { return $p }
  foreach ($ver in @('312', '311', '313', '314', '310')) {
    $cands = @(
      (Join-Path $env:LOCALAPPDATA "Programs\Python\Python$ver\python.exe"),
      (Join-Path $env:ProgramFiles "Python$ver\python.exe")
    )
    foreach ($c in $cands) {
      if ($c -and (Test-Path $c)) { return $c }
    }
  }
  foreach ($name in @('python', 'python3.12', 'python3.11', 'python3.13')) {
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source -and $cmd.Source -notmatch 'WindowsApps') {
      $out = & $cmd.Source -c "import sys; print(sys.executable)" 2>$null
      if ($LASTEXITCODE -eq 0 -and $out) {
        $cand = (($out | Select-Object -First 1) + '').Trim()
        if ($cand -and (Test-Path $cand)) { return $cand }
      }
    }
  }
  return $null
}

function Get-PyVersion([string]$exe) {
  if (-not $exe) { return '' }
  $out = & $exe -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
  if ($LASTEXITCODE -eq 0 -and $out) { return (($out | Select-Object -First 1) + '').Trim() }
  return ''
}

function Test-PyVersionOk([string]$ver) {
  if (-not $ver) { return $false }
  $parts = $ver.Split('.')
  if ($parts.Length -lt 2) { return $false }
  try { return ([int]$parts[0] -eq 3 -and [int]$parts[1] -ge 11 -and [int]$parts[1] -le 13) } catch { return $false }
}

# 0) 压缩包内直接双击的常见坑：路径在 Temp 里
if ($root -match '(?i)\\AppData\\Local\\Temp\\') {
  Write-Host ''
  Write-Host '  请不要在 zip 压缩包里直接双击！' -ForegroundColor Yellow
  Write-Host '  先把压缩包全部解压到一个普通文件夹（例如 D:\HNUST-Study-Hub），再双击里面的 启动.bat。' -ForegroundColor Yellow
  Write-Host ''
  exit 1
}

if (-not $SetupOnly -and (Test-Running)) {
  Write-Host '湖科大学习台已经在运行，正在打开浏览器...' -ForegroundColor Green
  Start-Process $url
  Start-Sleep -Seconds 1
  exit 0
}

# 1) 找到 Python 3.11+；没有则尝试 winget 自动安装 Python 3.12
$pythonExe = Find-Python
$pyVer = Get-PyVersion $pythonExe
$verOk = Test-PyVersionOk $pyVer

if (-not $verOk) {
  if ($pythonExe) {
    Write-Warn2 "检测到 Python $pyVer，但推荐 3.11–3.13（3.12 最稳）。"
  } else {
    Write-Warn2 '没有找到 Python 3.11–3.13（推荐 3.12）。'
  }
  $wg = Get-Command winget -ErrorAction SilentlyContinue
  if ($wg) {
    Write-Step '正在尝试自动安装 Python 3.12（winget，约 1–2 分钟；如弹权限窗口请点“是”）...'
    & winget install -e --id Python.Python.3.12 --source winget --accept-package-agreements --accept-source-agreements
    Start-Sleep -Seconds 2
    $pythonExe = Find-Python
    $pyVer = Get-PyVersion $pythonExe
    $verOk = Test-PyVersionOk $pyVer
  }
}

if (-not $verOk) {
  Write-Host ''
  Write-Host '  还没装好 Python，学习台启动不了。请按下面任一方式安装 Python 3.12：' -ForegroundColor Yellow
  Write-Host '  方式 A：双击打开 https://www.python.org/downloads/windows/ 下载 Python 3.12 安装' -ForegroundColor Yellow
  Write-Host '          安装界面第一页要勾选 "Add python.exe to PATH"，然后点 Install Now。' -ForegroundColor Yellow
  Write-Host '  方式 B：在命令提示符运行：winget install -e --id Python.Python.3.12' -ForegroundColor Yellow
  Write-Host '  装好后再双击 启动.bat 即可（不需要重启电脑）。' -ForegroundColor Yellow
  Write-Host ''
  try { Start-Process 'https://www.python.org/downloads/windows/' } catch { }
  exit 1
}
Write-Ok "Python $pyVer ：$pythonExe"

# 2) 准备 .venv（损坏/半成品会自动重建）
if (Test-Path $venvPy) {
  & $venvPy -c "import sys" 2>$null
  if ($LASTEXITCODE -ne 0) {
    Write-Warn2 '现有 .venv 无法运行，正在删除并重建...'
    Remove-Item (Join-Path $root '.venv') -Recurse -Force -ErrorAction SilentlyContinue
  }
}
if (-not (Test-Path $venvPy)) {
  Write-Step "创建虚拟环境 .venv（使用 Python $pyVer）..."
  & $pythonExe -m venv (Join-Path $root '.venv')
  if (-not (Test-Path $venvPy)) {
    Write-Host '  创建虚拟环境失败。请重新安装官方版 Python 3.12（安装时勾选 Add to PATH 和 pip），再双击 启动.bat。' -ForegroundColor Red
    exit 1
  }
}

# 3) 检查/安装基础依赖（不含 AI 笔记的较重依赖）
$importCode = "import fastapi, uvicorn, httpx, socksio, lxml, Crypto, qrcode, PIL, playwright"
& $venvPy -c $importCode 2>$null
$needInstall = ($LASTEXITCODE -ne 0)
if ($needInstall) {
  Write-Step '安装基础运行依赖（首次约 1–2 分钟；自动尝试国内镜像）...'
  $pipArgs = @('-m', 'pip', 'install', '--disable-pip-version-check', '--no-input', '--prefer-binary', '--timeout', '30', '--retries', '2', '-r', 'requirements.txt', '--log', $setupLog)
  $ok = $false
  $mirrors = @('https://pypi.tuna.tsinghua.edu.cn/simple', 'https://mirrors.aliyun.com/pypi/simple/', '')
  foreach ($m in $mirrors) {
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
    Write-Host '  基础依赖安装失败。常见原因：网络/代理/杀毒拦截。' -ForegroundColor Red
    Write-Host '  可以：1) 关掉代理/VPN 后重试；2) 换个网络；3) 把 data\setup.log 最后 20 行发给作者。' -ForegroundColor Yellow
    Write-Host '  手动重试命令（在项目文件夹打开 PowerShell）：' -ForegroundColor Yellow
    Write-Host '    .venv\Scripts\python.exe -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple' -ForegroundColor Yellow
    exit 1
  }
  & $venvPy -c $importCode 2>$null
  if ($LASTEXITCODE -ne 0) {
    Write-Host '  依赖安装了但导入失败，请把 data\setup.log 发给作者。' -ForegroundColor Red
    exit 1
  }
  Write-Ok '基础依赖安装完成'
} else {
  Write-Ok '基础依赖已就绪'
}

# 4) 可选依赖提示
& $venvPy -c "import faster_whisper" 2>$null
if ($LASTEXITCODE -ne 0) {
  Write-Host ''
  Write-Warn2 'AI 笔记的本地语音转写未安装（可选，不影响启动与其他功能）。'
  Write-Host '      需要的话双击「安装AI笔记依赖.bat」；不装也可直接粘贴文稿让 AI 整理。' -ForegroundColor DarkGray
}

if ($SetupOnly) {
  Write-Host ''
  Write-Ok '环境检查/安装完成（-SetupOnly）。双击 启动.bat 即可打开学习台。'
  exit 0
}

# 5) 启动服务
Write-Host ''
Write-Host '  湖科大学习台正在启动...' -ForegroundColor Cyan
Write-Host '  浏览器会自动打开 http://127.0.0.1:8792'
Write-Host '  使用期间请不要关闭这个窗口（关闭即停止服务）。'
Write-Host ''

& $venvPy (Join-Path $root 'server.py')
if ($LASTEXITCODE -ne 0) {
  Write-Host '服务异常退出，请把上面的报错信息（以及 data\setup.log）截图发给作者。' -ForegroundColor Red
  exit 1
}
