# Read-only inventory of every git repo under the user's folders. Writes inventory.csv next to this script.
$H = $env:USERPROFILE
$roots = "$H\OneDrive\Desktop", "$H\OneDrive\Documents", "$H\Documents", "$H\Downloads", $H
$skip = 'node_modules','.venv','venv','env','dist','build','.next','__pycache__','site-packages','.dart_tool','vendor','target','.expo','AppData','OneDrive','.gradle','.cache','.rustup','.conda','.anaconda','.vscode','.vscode-insiders','.cursor','.android','.bun','.chocolatey','.ollama','whisper_env','mitmproxy-venv','.local','.config','Library','Microsoft'
$repos = New-Object System.Collections.Generic.List[string]
function Scan($dir, $depth) {
  if ($depth -gt 6) { return }
  if ($skip -contains (Split-Path $dir -Leaf)) { return }
  if (Test-Path -LiteralPath (Join-Path $dir '.git')) { $repos.Add($dir) }
  Get-ChildItem -LiteralPath $dir -Directory -Force -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -ne '.git' -and -not ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) } |
    ForEach-Object { Scan $_.FullName ($depth + 1) }
}
foreach ($r in $roots[0..3]) { Scan $r 0 }
Get-ChildItem $H -Directory -Force | Where-Object { $skip -notcontains $_.Name -and $_.Name -notin 'Documents','Downloads','.claude' } | ForEach-Object { Scan $_.FullName 1 }
Scan "$H\.claude\cc-meter" 1

$rows = foreach ($r in ($repos | Sort-Object -Unique)) {
  $g = Get-Item -LiteralPath (Join-Path $r '.git') -Force
  $kind = if ($g.PSIsContainer) { 'repo' } else { 'worktree' }
  $remotes = (git -C $r remote 2>$null) -join ' '
  $url = git -C $r remote get-url origin 2>$null
  $branch = git -C $r rev-parse --abbrev-ref HEAD 2>$null
  $dirty = @(git -C $r status --porcelain 2>$null).Count
  $unpushed = if ($remotes) { [int](git -C $r rev-list --count --branches --not --remotes 2>$null) } else { [int](git -C $r rev-list --count --branches 2>$null) }
  [pscustomobject]@{ Path = $r.Replace($H, '~'); Kind = $kind; Branch = $branch; Remote = $url; Dirty = $dirty; Unpushed = $unpushed }
}
$rows | Export-Csv (Join-Path $PSScriptRoot 'inventory.csv') -NoTypeInformation -Encoding utf8
$rows | Format-Table -AutoSize | Out-String -Width 250
