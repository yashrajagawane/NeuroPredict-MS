param([string]$Path = '.env.local')
$ErrorActionPreference = 'Stop'
foreach ($line in Get-Content -LiteralPath $Path) {
 if ($line -match '^([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
  [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2].Trim(), 'Process')
 }
}
