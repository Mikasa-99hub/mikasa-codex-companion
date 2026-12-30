function Get-ConfigReply($Process, [int]$RequestId) {
    $timer = [Diagnostics.Stopwatch]::StartNew()
    while ($timer.ElapsedMilliseconds -lt 20000) {
        $line = $Process.StandardOutput.ReadLineAsync()
        $remaining = [Math]::Max(1, 20000 - [int]$timer.ElapsedMilliseconds)
        if (!$line.Wait($remaining) -or $null -eq $line.Result) {
            throw 'The Codex configuration service did not respond.'
        }
        $reply = $line.Result | ConvertFrom-Json
        if ($reply.PSObject.Properties['id'] -and $reply.id -eq $RequestId) {
            if ($reply.PSObject.Properties['error']) { throw 'Codex rejected the appearance setting.' }
            return $reply.result
        }
    }
    throw 'Timed out updating Codex appearance.'
}

function Set-CodexPetAppearance([string]$Directory, [string]$PetId) {
    $desktop = Get-AppxPackage -Name OpenAI.Codex -ErrorAction SilentlyContinue | Select-Object -First 1
    $exe = if ($desktop) { Join-Path $desktop.InstallLocation 'app\resources\codex.exe' }
    if (!$exe -or ![IO.File]::Exists($exe)) {
        $command = Get-Command codex.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if (!$command) { throw 'Codex Desktop or codex.exe was not found.' }
        $exe = $command.Source
    }

    $child = New-Object Diagnostics.Process
    $child.StartInfo.FileName = $exe
    $child.StartInfo.Arguments = 'app-server'
    $child.StartInfo.WorkingDirectory = $Directory
    $child.StartInfo.UseShellExecute = $false
    $child.StartInfo.CreateNoWindow = $true
    $child.StartInfo.RedirectStandardInput = $true
    $child.StartInfo.RedirectStandardOutput = $true
    $child.StartInfo.RedirectStandardError = $true
    $child.StartInfo.StandardOutputEncoding = [Text.Encoding]::UTF8
    $child.StartInfo.EnvironmentVariables['CODEX_HOME'] = $Directory
    try {
        if (!$child.Start()) { throw 'Could not launch the Codex configuration service.' }
        $child.BeginErrorReadLine()
        $initialize = @{
            id = 1; method = 'initialize'
            params = @{clientInfo = @{name = 'mikasa-install'; title = 'Mikasa Setup'; version = '7.2.1'}}
        } | ConvertTo-Json -Depth 5 -Compress
        $child.StandardInput.WriteLine($initialize)
        $child.StandardInput.Flush()
        $ready = Get-ConfigReply $child 1
        if (![string]::Equals([IO.Path]::GetFullPath($ready.codexHome),$Directory,[StringComparison]::OrdinalIgnoreCase)) {
            throw 'Codex configuration directory could not be verified.'
        }
        $child.StandardInput.WriteLine('{"method":"initialized"}')
        $set = @{
            id = 2; method = 'config/batchWrite'
            params = @{
                reloadUserConfig = $true
                edits = @(
                    @{keyPath = 'desktop.selected-avatar-id'; value = "custom:$PetId"; mergeStrategy = 'upsert'}
                    @{keyPath = 'desktop.avatar-overlay-pet-visible'; value = $true; mergeStrategy = 'upsert'}
                )
            }
        } | ConvertTo-Json -Depth 6 -Compress
        $child.StandardInput.WriteLine($set)
        $child.StandardInput.Flush()
        $result = Get-ConfigReply $child 2
        if ($result.status -ne 'ok' -or
            ![string]::Equals($result.filePath,(Join-Path $Directory 'config.toml'),[StringComparison]::OrdinalIgnoreCase)) {
            throw 'Codex did not confirm the saved setting.'
        }
    } finally {
        try {
            if (!$child.HasExited) {
                $child.StandardInput.Close()
                if (!$child.WaitForExit(2500)) { $child.Kill() }
            }
        } catch [InvalidOperationException] {
            # The process never started.
        } finally { $child.Dispose() }
    }
}
