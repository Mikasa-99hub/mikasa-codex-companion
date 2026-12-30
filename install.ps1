[CmdletBinding()]
param(
    [string]$CodexHome = $env:CODEX_HOME,
    [string]$CacheDirectory,
    [switch]$NoStart,
    [switch]$NoActivate,
    [switch]$BuildOnly,
    [switch]$Rebuild,
    [switch]$Offline
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$version = '7.2.1'
$petId = 'mikasa-junior-high-uniform'
if (![Environment]::Is64BitProcess -or $env:OS -ne 'Windows_NT' -or
    [Environment]::GetEnvironmentVariable('PROCESSOR_ARCHITECTURE') -ne 'AMD64') {
    throw '请使用 Windows 10/11 x64 和 64 位 PowerShell。'
}
if ([string]::IsNullOrWhiteSpace($CodexHome)) { $CodexHome = Join-Path $env:USERPROFILE '.codex' }
$CodexHome = [IO.Path]::GetFullPath($CodexHome)
if ($CodexHome -ne [IO.Path]::GetPathRoot($CodexHome)) { $CodexHome = $CodexHome.TrimEnd('\', '/') }
$petPath = Join-Path $CodexHome "pets\$petId"
$helperPath = Join-Path $CodexHome "companions\$petId"
$helperExe = Join-Path $helperPath 'MikasaFollow.exe'
. "$PSScriptRoot\installer\activate.ps1"
$channel = if ($Offline) { 'personal' } else { 'public' }
$manifest = Get-Content -LiteralPath "$PSScriptRoot\pet\pet.json" -Encoding UTF8 -Raw | ConvertFrom-Json
if ($manifest.id -cne $petId -or $manifest.spritesheetPath -cne 'spritesheet-salute.png' -or $manifest.spriteVersionNumber -ne 3) {
    throw '安装包与宠物配置版本不匹配。请重新下载整个 ZIP 并解压。'
}

function Get-Digest([string]$File) {
    $stream = [IO.File]::OpenRead($File)
    try {
        $sha = [Security.Cryptography.SHA256]::Create()
        try { [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '').ToLowerInvariant() }
        finally { $sha.Dispose() }
    } finally { $stream.Dispose() }
}

function Get-PinnedFile($Entry, [string]$Folder) {
    $name = [string]$Entry.file
    $address = [Uri]$Entry.url
    if ($name -notmatch '^[A-Za-z0-9_][A-Za-z0-9_.-]+$' -or $Entry.sha256 -notmatch '^[a-f0-9]{64}$' -or
        $address.Scheme -ne 'https' -or $address.Host -notin @('www.python.org','files.pythonhosted.org','raw.githubusercontent.com','fonts.gstatic.com')) {
        throw "下载清单无效 $name"
    }
    $file = Join-Path $Folder $name
    foreach ($directory in @($CacheDirectory, (Join-Path $PSScriptRoot 'dependencies'))) {
        if (!$directory) { continue }
        $cached = Join-Path $directory $name
        if (![IO.File]::Exists($cached)) { continue }
        if ((Get-Digest $cached) -ne $Entry.sha256) { throw "安装包或缓存校验失败 $name" }
        return $cached
    }
    $blobAddress = $null
    if ($Entry.PSObject.Properties['blob']) {
        $blobAddress = [Uri]$Entry.blob
        if ($blobAddress.Scheme -ne 'https' -or $blobAddress.Host -ne 'api.github.com' -or
            $blobAddress.AbsolutePath -notmatch '^/repos/tkn1540654460-oss/mikasa_junior_high_chatgpt_pet/git/blobs/[0-9a-f]{40}$') {
            throw '备用图集地址无效。'
        }
    }
    Write-Host "  $name"
    for ($i=1; $i -le 4; $i++) {
        try {
            $request = @{ UserAgent='Mikasa-Codex-Companion/7.2.1'; TimeoutSec=45; UseBasicParsing=$true }
            if ($blobAddress -and ($i % 2 -eq 0)) {
                $blob = Invoke-RestMethod @request -Uri $blobAddress -Headers @{ Accept='application/vnd.github+json' }
                [IO.File]::WriteAllBytes($file, [Convert]::FromBase64String($blob.content))
            } else {
                Invoke-WebRequest @request -Uri $address -OutFile $file
            }
        } catch {
            if ($i -eq 4) { throw "下载失败 $name · $($_.Exception.GetBaseException().Message) 请检查网络后重试。" }
            Start-Sleep -Seconds $i
            continue
        }
        if ((Get-Digest $file) -ne $Entry.sha256) { throw "SHA-256 校验失败 $name" }
        return $file
    }
}

function Run-Native([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "$([IO.Path]::GetFileName($Program)) 退出码 $LASTEXITCODE" }
}

function Build-Companion([string]$Work) {
    $compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
    $fx = (Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full' -Name Release -ErrorAction SilentlyContinue)
    if (!$fx -or $fx.Release -lt 528040 -or ![IO.File]::Exists($compiler)) {
        throw '需要 Windows x64 的 .NET Framework 4.8 或更高版本。'
    }
    $files = Get-Content -LiteralPath "$PSScriptRoot\installer\downloads.json" -Raw -Encoding UTF8 | ConvertFrom-Json
    $runtime = Join-Path $Work 'runtime'
    $inputs = Join-Path $Work 'inputs'
    $deps = Join-Path $runtime 'Lib\site-packages'
    [IO.Directory]::CreateDirectory($inputs) | Out-Null
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    Write-Host '[1/4] 准备临时编译环境，校验依赖文件'
    $pythonZip = Get-PinnedFile $files.python $Work
    [IO.Compression.ZipFile]::ExtractToDirectory($pythonZip, $runtime)
    [IO.Directory]::CreateDirectory($deps) | Out-Null
    foreach ($pkg in @($files.numpy,$files.pillow,$files.opencv)) {
        $wheel = Get-PinnedFile $pkg $Work
        [IO.Compression.ZipFile]::ExtractToDirectory($wheel, $deps)
    }
    $python = Join-Path $runtime 'python.exe'
    [IO.File]::WriteAllLines((Join-Path $runtime 'python312._pth'),
        [string[]]@('python312.zip','.','Lib\site-packages','..\animation'),[Text.Encoding]::ASCII)
    foreach ($item in 'animation','src','pet','build.ps1') {
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $item) -Destination $Work -Recurse
    }
    Write-Host '[2/4] 读取原作者的固定版本图集，生成四种思念表情和围巾图标'
    $notice = Get-PinnedFile $files.notice $Work
    $art = Get-PinnedFile $files.art $Work
    [IO.File]::Copy($art, (Join-Path $inputs 'uniform-spritesheet.webp'))
    $font = $env:MIKASA_FONT
    if (!$font) { $font = Join-Path $env:WINDIR 'Fonts\msyhbd.ttc' }
    if (![IO.File]::Exists($font)) { $font = Get-PinnedFile $files.font $Work }
    Run-Native $python @('-X','utf8','-B',"$PSScriptRoot\installer\draw_inputs.py",$inputs)
    Write-Host '[3/4] 本机生成 192 帧校服动画和交互图集，通常需要几分钟'
    $originalFont = $env:MIKASA_FONT
    try {
        $env:MIKASA_FONT = $font
        Run-Native $python @('-X','utf8','-B',"$Work\animation\render.py")
    } finally { $env:MIKASA_FONT = $originalFont }
    Write-Host '[4/4] 编译鼠标跟随程序，验证宠物与交互资源'
    $ps = Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
    Run-Native $ps @('-NoLogo','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass',
                     '-File',"$Work\build.ps1",'-Assets',"$Work\build\assets")
    $product = Join-Path $Work 'build'
    foreach ($file in 'NOTICE.md','LICENSE') {
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination $product
    }
    Copy-Item -LiteralPath $notice -Destination $product
    return $product
}

function Confirm-Product([string]$Product) {
    $base = Join-Path $Product "pets\$petId"
    $petFile = Join-Path $base 'pet.json'
    if ((Get-Digest $petFile) -ne (Get-Digest "$PSScriptRoot\pet\pet.json")) {
        throw '宠物配置校验失败。'
    }
    $sprite = Join-Path $base $manifest.spritesheetPath
    $stream = [IO.File]::OpenRead($sprite)
    try {
        $head = [byte[]]::new(52)
        if ($stream.Read($head,0,$head.Length) -ne 52 -or $stream.Length -lt 1000000 -or
            [BitConverter]::ToString($head,0,8) -ne '89-50-4E-47-0D-0A-1A-0A' -or
            [BitConverter]::ToString($head,16,8) -ne '00-00-06-00-00-00-0D-D0' -or
            [BitConverter]::ToString($head,37,8) -ne '61-63-54-4C-00-00-00-C0') {
            throw '动态图集检查失败，预期 1536 × 3536、192 帧 APNG。'
        }
    } finally { $stream.Dispose() }
    foreach ($file in 'MikasaFollow.exe','LICENSE','NOTICE.md','UPSTREAM-NOTICE.md') {
        if (![IO.File]::Exists((Join-Path $Product $file))) { throw "安装包缺少 $file" }
    }
    $helper = Join-Path $Product 'MikasaFollow.exe'
    if ([IO.FileInfo]::new($helper).Length -lt 1000000) { throw '交互程序不完整。' }
}

function Check-Installed {
    $state = Join-Path $helperPath 'install.json'
    if (![IO.File]::Exists($state)) { return $false }
    try {
        $info = Get-Content -LiteralPath $state -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($info.version -ne $version -or $info.channel -ne $channel) { return $false }
        return ((Get-Digest "$petPath\pet.json") -eq (Get-Digest "$PSScriptRoot\pet\pet.json") -and
                (Get-Digest "$petPath\$($manifest.spritesheetPath)") -eq $info.atlas -and
                (Get-Digest $helperExe) -eq $info.helper)
    } catch { return $false }
}

function Remove-InstallStage([string]$Path, [string]$Parent) {
    if (![IO.Directory]::Exists($Path)) { return }
    $absolute = [IO.Path]::GetFullPath($Path)
    if (![string]::Equals([IO.Path]::GetDirectoryName($absolute),$Parent.TrimEnd('\','/'),[StringComparison]::OrdinalIgnoreCase) -or
        [IO.Path]::GetFileName($absolute) -notmatch '^(Mikasa-|\.mikasa-install-)[a-f0-9]{32}$' -or
        ([IO.File]::GetAttributes($absolute) -band [IO.FileAttributes]::ReparsePoint)) {
        Write-Warning "已保留安装临时目录 $absolute"
        return
    }
    Remove-Item -LiteralPath $absolute -Recurse -Force -ErrorAction SilentlyContinue
}

function Install-Product([string]$Product) {
    $petSource = Join-Path $Product "pets\$petId"
    $digest = [ordered]@{
        version=$version
        channel=$channel
        atlas=(Get-Digest (Join-Path $petSource $manifest.spritesheetPath))
        helper=(Get-Digest (Join-Path $Product 'MikasaFollow.exe'))
    }
    $id = [guid]::NewGuid().ToString('N')
    $backup = Join-Path $CodexHome ('backups\mikasa-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + $id.Substring(0,8))
    $stage = Join-Path $CodexHome ('.mikasa-install-' + $id)
    $paths = @(
        [pscustomobject]@{ Live=$petPath; New="$stage\pet"; Backup="$backup\pet"; Old=$false; Installed=$false },
        [pscustomobject]@{ Live=$helperPath; New="$stage\helper"; Backup="$backup\helper"; Old=$false; Installed=$false }
    )
    foreach ($item in $paths) {
        if (Test-Path -LiteralPath $item.Live) {
            $f = Get-Item -LiteralPath $item.Live -Force
            if (!$f.PSIsContainer -or ($f.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                throw "请先检查安装目标 $($item.Live)"
            }
        }
    }
    try {
        foreach ($item in $paths) { [IO.Directory]::CreateDirectory($item.New) | Out-Null }
        foreach ($file in 'pet.json',$manifest.spritesheetPath) {
            [IO.File]::Copy((Join-Path $petSource $file),(Join-Path $paths[0].New $file))
        }
        foreach ($file in 'MikasaFollow.exe','LICENSE','NOTICE.md','UPSTREAM-NOTICE.md') {
            [IO.File]::Copy((Join-Path $Product $file),(Join-Path $paths[1].New $file))
        }
        $digest | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $paths[1].New 'install.json') -Encoding UTF8
        if ((Get-Digest (Join-Path $paths[0].New $manifest.spritesheetPath)) -ne $digest.atlas -or
            (Get-Digest (Join-Path $paths[1].New 'MikasaFollow.exe')) -ne $digest.helper) {
            throw '安装临时文件与构建结果不一致。'
        }
        foreach ($item in $paths) {
            if ([IO.Directory]::Exists($item.Live)) {
                [IO.Directory]::CreateDirectory($backup) | Out-Null
                [IO.Directory]::Move($item.Live, $item.Backup)
                $item.Old = $true
            }
            [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($item.Live)) | Out-Null
            [IO.Directory]::Move($item.New, $item.Live)
            $item.Installed = $true
        }
        if (!(Check-Installed)) { throw '安装后的文件校验失败。' }
    } catch {
        $problem = $_
        foreach ($item in $paths[1],$paths[0]) {
            try {
                if ($item.Installed) { [IO.Directory]::Move($item.Live,$item.New) }
                if ($item.Old) { [IO.Directory]::Move($item.Backup,$item.Live) }
            } catch { Write-Warning "请从 $backup 恢复旧文件，目标 $($item.Live)" }
        }
        throw $problem
    } finally {
        Remove-InstallStage $stage $CodexHome
    }
    if ([IO.Directory]::Exists($backup)) { Write-Host "旧版已备份到 $backup" }
}

function Finish-Install {
    Write-Host "已安装 $($manifest.displayName) v$version" -ForegroundColor Green
    Write-Host "宠物目录 $petPath"
    Write-Host "互动程序 $helperExe"
    if (!$NoActivate) {
        try {
            Set-CodexPetAppearance $CodexHome $petId
            Write-Host '已在 Codex 设置中选中三笠并启用宠物可见。悬浮窗关闭时可按 Win + Alt + P 打开 Mini。若仍是旧角色，重新打开 Codex 即可。'
        } catch {
            Write-Warning "宠物已安装，Codex 未自动切换。请在设置 → 外观 → 宠物选择「三笠 · Q版校服」。$($_.Exception.Message)"
        }
    }
    if (!$NoStart) {
        $instance = $null
        if ([Threading.Mutex]::TryOpenExisting('Local\MikasaUniform.CursorFollow.1',[ref]$instance)) {
            $instance.Dispose()
            Write-Host '托盘已有三笠互动程序。更新时可先从托盘退出，再运行此安装器。'
        } else {
            Start-Process -FilePath $helperExe -WorkingDirectory $helperPath -WindowStyle Hidden
            Write-Host '已请求启动托盘互动。右键围巾图标可点播左右击掌。'
        }
    }
}

$mutex = [Threading.Mutex]::new($false,'Local\MikasaUniform.Setup')
$locked = $false
$work = $null
$tempRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath())
$previousTls = [Net.ServicePointManager]::SecurityProtocol
try {
    try { $locked = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $locked = $true }
    if (!$locked) { throw '另一项三笠安装正在运行，请稍等。' }
    if (!$Rebuild -and !$BuildOnly -and (Check-Installed)) {
        Finish-Install
        return
    }
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    if ($Offline) {
        $product = Join-Path $PSScriptRoot 'offline'
        $checks = Get-Content -LiteralPath "$PSScriptRoot\offline-sha256.json" -Encoding UTF8 -Raw | ConvertFrom-Json
        foreach ($item in $checks.PSObject.Properties) {
            if ((Get-Digest (Join-Path $product $item.Name)) -ne $item.Value) { throw "离线文件损坏 $($item.Name)" }
        }
    } else {
        $work = Join-Path $tempRoot ('Mikasa-' + [guid]::NewGuid().ToString('N'))
        [IO.Directory]::CreateDirectory($work) | Out-Null
        $product = Build-Companion $work
    }
    Confirm-Product $product
    if ($BuildOnly) {
        Write-Host "构建与检查通过，已保留输出 $product"
        $work = $null
        return
    }
    Install-Product $product
    Finish-Install
} finally {
    if ($work) { Remove-InstallStage $work $tempRoot }
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
    [Net.ServicePointManager]::SecurityProtocol = $previousTls
}
