[CmdletBinding()]
param(
    [switch]$Test,
    [string]$Assets,
    [string]$Destination
)
$ErrorActionPreference = 'Stop'
$framework = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
$csc = Join-Path $framework 'csc.exe'
if (!(Test-Path -LiteralPath $csc -PathType Leaf)) {
    throw 'A Windows x64 installation of .NET Framework 4.8 is required.'
}
$build = Join-Path $PSScriptRoot 'build'
if (!$Assets) { $Assets = Join-Path $build 'assets' }
$src = Join-Path $PSScriptRoot 'src'
$Assets = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Assets)
[IO.Directory]::CreateDirectory($build) | Out-Null
if (!$Destination) {
    $name = if ($Test) { 'VerifyActions.exe' } else { 'MikasaFollow.exe' }
    $Destination = Join-Path $build $name
}
$Destination = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destination)
if (Test-Path -LiteralPath $Destination) {
    if (!$Test -or $Destination -ne (Join-Path $build 'VerifyActions.exe')) {
        throw "Output exists. Choose another -Destination: $Destination"
    }
}
$options = @(
    '/nologo', '/optimize+', '/codepage:65001', '/warn:4', '/warnaserror+',
    '/platform:x64', "/out:$Destination", '/reference:System.dll',
    '/reference:System.Core.dll', '/reference:System.Drawing.dll',
    '/reference:System.Windows.Forms.dll', "/reference:$framework\WPF\WindowsBase.dll",
    "/reference:$framework\WPF\UIAutomationClient.dll",
    "/reference:$framework\WPF\UIAutomationTypes.dll"
)
if ($Test) {
    $options += @('/target:exe','/main:Scarf.VerifyActions',"$PSScriptRoot\tests\VerifyActions.cs")
    $artwork = Test-Path -LiteralPath $Assets -PathType Container
    if (!$artwork -and !$PSBoundParameters.ContainsKey('Assets')) {
        # Only the scheduler runs in test mode. Match the v7 header and grid sizes.
        Add-Type -AssemblyName System.Drawing
        $Assets = Join-Path $build 'fixtures'
        [IO.Directory]::CreateDirectory($Assets) | Out-Null
        function New-EmptyTestSheet([string]$Name,[int]$Width,[int]$Height) {
            $sheet = [Drawing.Bitmap]::new($Width,$Height)
            try { $sheet.Save((Join-Path $Assets $Name),[Drawing.Imaging.ImageFormat]::Png) }
            finally { $sheet.Dispose() }
        }
        New-EmptyTestSheet 'actions.png' 1536 18512
        New-EmptyTestSheet 'clouds.png' 256 11520
        New-EmptyTestSheet 'reactions.png' 1536 14144
        [IO.File]::WriteAllBytes((Join-Path $Assets 'recognition.bin'),[byte[]]::new(528 * 9601))
        [IO.File]::WriteAllBytes((Join-Path $Assets 'action-counts.bin'),[byte[]](7,144,4,176,52,112))
        Write-Host 'Testing the scheduler with blank images.'
    }
} else {
    $options += @('/target:winexe',"/win32icon:$Assets\scarf.ico")
    if (!(Test-Path -LiteralPath "$Assets\scarf.ico" -PathType Leaf)) {
        throw 'Run python animation/render.py first or supply -Assets with the compiled artwork.'
    }
}
$names = @('actions.png','clouds.png','action-counts.bin','reactions.png','recognition.bin')
if (!$Test -or $artwork) { $names += @('poses.png','coverage.png','pose_cloth.png','tray.ico') }
foreach ($name in $names) {
    $file = Join-Path $Assets $name
    if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing asset: $file" }
    $alias = if ($name -eq 'pose_cloth.png') { 'jacket.png' } else { $name }
    $options += "/resource:$file,$alias"
}
foreach ($name in 'Backdrop.cs','PetWindow.cs','Sprites.cs','Actions.cs','Follow.cs','Reactions.cs') {
    $options += (Join-Path $src $name)
}
& $csc @options
if ($LASTEXITCODE -ne 0) { throw "Compiler exit code $LASTEXITCODE" }
if ($Test) {
    if ($artwork) { & $Destination --render } else { & $Destination }
    if ($LASTEXITCODE -ne 0) { throw "Test failure $LASTEXITCODE" }
} else {
    $file = [IO.File]::OpenRead($Destination)
    try {
        $sha = [Security.Cryptography.SHA256]::Create()
        try {
            [pscustomobject]@{
                Algorithm = 'SHA256'
                Hash = [BitConverter]::ToString($sha.ComputeHash($file)).Replace('-', '')
                Path = $Destination
            }
        } finally { $sha.Dispose() }
    } finally { $file.Dispose() }
}
