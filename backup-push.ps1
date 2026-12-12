# Pushes unpushed branches and a snapshot of uncommitted work to backup/pre-move-20261122/* branches.
# Never touches the working tree, the real index, or local branches: the snapshot is built in a temp index.
param([switch]$DryRun, [string[]]$SkipRemote = @('wp2lab', 'expense-tracker', 'portfolio-room'))
$H = $env:USERPROFILE
$prefix = 'backup/pre-move-20261122'
$rows = Import-Csv (Join-Path $PSScriptRoot 'inventory.csv') |
  Where-Object { $name = ($_.Remote -replace '\.git$', '').Split('/')[-1]; $SkipRemote -notcontains $name } |
  Where-Object { $_.Remote -match 'github\.com/dhruv4740/' -and $_.Path -notlike '~\.gemini*' -and $_.Path -notlike '~\.codex*' -and ([int]$_.Dirty -gt 0 -or [int]$_.Unpushed -gt 0) }
$secretName = '(^|[\\/])(\.env(\..*)?|.*\.pem|.*\.key|.*\.p12|.*\.pfx|.*\.keystore|.*\.jks|id_rsa.*|id_ed25519.*|credentials.*\.json|service[-_]?account.*\.json|.*secret.*|\.npmrc|\.netrc)$'
$secretContent = 'AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|github_pat_|sk-[A-Za-z0-9_-]{20,}|sk_live_|xox[bap]-|-----BEGIN [A-Z ]*PRIVATE KEY|AIza[0-9A-Za-z_-]{35}'
$doneCommonDirs = @{}
$log = foreach ($row in $rows) {
  $repo = $row.Path -replace '^~', $H
  $label = (Split-Path $repo -Leaf) -replace '[^A-Za-z0-9._-]', '-'
  $common = git -C $repo rev-parse --path-format=absolute --git-common-dir
  # detached HEAD with commits not on any branch or remote
  if ((git -C $repo rev-parse --abbrev-ref HEAD) -eq 'HEAD') {
    $n = [int](git -C $repo rev-list --count HEAD --not --remotes --branches)
    if ($n -gt 0) {
      $dest = "$prefix/head-$label"
      if ($DryRun) { "$($row.Path) | detached HEAD ($n commits on no branch) -> $dest" }
      else { git -C $repo push -q origin "HEAD:refs/heads/$dest" 2>&1 | Out-Null; "$($row.Path) | detached HEAD -> $dest | exit $LASTEXITCODE" }
    }
  }
  # 1) local branches with commits not on any remote (once per underlying repo)
  if (-not $doneCommonDirs.ContainsKey($common)) {
    $doneCommonDirs[$common] = $true
    foreach ($b in (git -C $repo for-each-ref --format='%(refname:short)' refs/heads)) {
      $n = [int](git -C $repo rev-list --count $b --not --remotes)
      if ($n -gt 0) {
        $dest = "$prefix/branch-$b"
        if ($DryRun) { "$($row.Path) | branch $b ($n unpushed) -> $dest" }
        else { git -C $repo push -q origin "refs/heads/${b}:refs/heads/$dest" 2>&1 | Out-Null; "$($row.Path) | branch $b -> $dest | exit $LASTEXITCODE" }
      }
    }
  }
  # 2) snapshot of uncommitted work, built in a temporary index
  if ([int]$row.Dirty -gt 0) {
    $tmpIdx = Join-Path $env:TEMP ("bkidx-" + [guid]::NewGuid())
    $env:GIT_INDEX_FILE = $tmpIdx
    try {
      git -C $repo read-tree HEAD
      git -C $repo add -A 2>$null | Out-Null
      $changed = @((git -C $repo -c core.quotepath=off diff --cached --name-only -z --diff-filter=AM HEAD) -split "`0" | Where-Object { $_ })
      $excluded = @(); $bytes = 0
      foreach ($f in $changed) {
        $full = Join-Path $repo $f
        $bad = $f -match $secretName
        $isFile = $false; try { $isFile = [IO.File]::Exists($full) } catch {}
        if (-not $bad -and -not $isFile) { $bad = $true }  # unreadable name: leave it out rather than guess
        if (-not $bad) {
          $len = (Get-Item -LiteralPath $full -Force).Length
          if ($len -gt 50MB) { $bad = $true }
          elseif ($len -lt 2MB -and (Select-String -LiteralPath $full -Pattern $secretContent -Quiet -ErrorAction SilentlyContinue)) { $bad = $true }
          else { $bytes += $len }
        }
        if ($bad) { $excluded += $f; git -C $repo rm --cached -q --ignore-unmatch -- "$f" 2>$null | Out-Null }
      }
      $tree = git -C $repo write-tree
      $headTree = git -C $repo rev-parse "HEAD^{tree}"
      $dest = "$prefix/wip-$label"
      $ex = if ($excluded) { ' | EXCLUDED: ' + ($excluded -join ', ') } else { '' }
      if ($tree -eq $headTree) { "$($row.Path) | no committable changes$ex" }
      elseif ($DryRun) { "$($row.Path) | snapshot $($changed.Count) files, $([math]::Round($bytes/1MB,1)) MB -> $dest$ex" }
      else {
        $c = git -C $repo commit-tree $tree -p HEAD -m "backup: uncommitted work before moving to C:\dev (2026-11-22)"
        git -C $repo push -q origin "${c}:refs/heads/$dest" 2>&1 | Out-Null
        "$($row.Path) | snapshot -> $dest | exit $LASTEXITCODE$ex"
      }
    } finally { Remove-Item Env:GIT_INDEX_FILE; Remove-Item -LiteralPath $tmpIdx -Force -ErrorAction SilentlyContinue }
  }
}
$log
