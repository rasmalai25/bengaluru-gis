param(
    [Parameter(Mandatory = $true)]
    [string]$Report
)

$ErrorActionPreference = 'Stop'
$py = ".\.venv\Scripts\python.exe"
$commands = @(
    @{ Label = '.\.venv\Scripts\python.exe -m pytest -q'; Arguments = @('-m', 'pytest', '-q') },
    @{ Label = '.\.venv\Scripts\python.exe -m ruff check src tests scripts'; Arguments = @('-m', 'ruff', 'check', 'src', 'tests', 'scripts') },
    @{ Label = '.\.venv\Scripts\python.exe -m ruff format --check src tests scripts'; Arguments = @('-m', 'ruff', 'format', '--check', 'src', 'tests', 'scripts') }
)
$transcript = [System.Collections.Generic.List[string]]::new()
$failed = $false
foreach ($command in $commands) {
    $transcript.Add($command.Label)
    $arguments = $command.Arguments
    $lines = @(& $py @arguments 2>&1)
    $status = $LASTEXITCODE
    foreach ($line in $lines) {
        $transcript.Add([string]$line)
    }
    $transcript.Add("Exit code: $status")
    $transcript.Add("")
    if ($status -ne 0) {
        $failed = $true
    }
}
$path = [System.IO.Path]::GetFullPath($Report)
[System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($path)) | Out-Null
[System.IO.File]::WriteAllLines($path, $transcript, [System.Text.UTF8Encoding]::new($false))
$transcript | Write-Output
if ($failed) {
    exit 1
}
