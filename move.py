"""Move projects into C:\\dev and fix everything that points at the old paths.

  python move.py            dry run: prints the plan, changes nothing
  python move.py --execute  do it (close Claude, editors, dev servers first)
  python move.py --undo     reverse a finished or half-finished --execute

Steps in --execute: preflight -> backup -> pause trader task -> move folders -> git fixes
-> rewrite paths in project notes -> rewrite Claude/tool config -> rename ~/.claude/projects dirs
-> fix scheduled task + shortcuts -> report. Every changed file is copied to BACKUP first; every
move is written to the journal right after it happens, so --undo can reverse a partial run."""
import json, os, re, shutil, subprocess, sys, time

H = os.path.expandvars(r"%USERPROFILE%")
D, O, A, DL = H + r"\OneDrive\Desktop", H + r"\OneDrive\Documents", H + r"\Documents\antigravity", H + r"\Downloads"
R = D + r"\random sites"
DEV = r"C:\dev"
CD = os.path.expandvars(r"%LOCALAPPDATA%\Claude-Data\claude_pzs8sxrjxfjjc")
BACKUP = H + r"\pre-move-backup-20261122"
JOURNAL = os.path.join(BACKUP, "journal.json")
TRADER_TASK = "AntigravityTraderAuto"

WP2_EXPERIMENTS = ["adventurous-pythagoras", "agitated-volta", "beautiful-noether", "blissful-faraday", "blissful-meitner",
                   "blissful-salk", "brave-noether", "delightful-pythagoras", "epic-pascal", "happy-hopper",
                   "optimistic-goodall", "psgen", "quirky-maxwell", "sharp-bardeen"]
PF_WORKTREES = ["pf-askfix", "pf-home-d", "pf-redirect", "pf-release", "pf-security", "pf-truescale"]

MOVES = [  # (source, destination relative to C:\dev). Order matters: parents before things moved into them.
    # collab
    (D + r"\DarkSentinel", r"collab\DarkSentinel"),
    (O + r"\rsr_website", r"collab\rsr_website"),
    (H + r"\kharghar-hacks", r"collab\kharghar-hacks"),
    (DL + r"\beyond_hosted\beyond_hosted", r"collab\beyond_hosted"),
    (O + r"\GitHub\Vision_website", r"collab\Vision_website"),
    (DL + r"\final_hexfence (2)\final_hexfence\hexfence_merged", r"collab\hexfence"),
    (H + r"\Crane_sim_leveldesign", r"collab\crane-sim"),
    (O + r"\crane sim", r"collab\crane-sim\blender"),
    # internship
    (D + r"\internship", r"internship\job-hunt"),
    (D + r"\outreach", r"internship\blink_email_automation"),
    (D + r"\linkbuilding", r"internship\linkbuilding"),
    (D + r"\reddit chrome extension", r"internship\reddit-growth-copilot"),
    (O + r"\reddit_account_creation", r"internship\reddit_account_creation"),
    (O + r"\reddit-personal-dashboard", r"internship\reddit-personal-dashboard"),
    # college
    (A + r"\silly-heisenberg", r"college\wp2lab"),
    (A + r"\noble-davinci", r"college\somaiyasat-dashboard"),
    *[(A + "\\" + n, "college\\wp2lab-experiments\\" + n) for n in WP2_EXPERIMENTS],
    (H + r"\mongodb-local", r"college\mongodb-local"),
    (D + r"\tomatoapp", r"college\tomatoapp"),
    (D + r"\wp2", r"college\wp2"),
    (R + r"\wp2expt", r"college\wp2expt"),
    (D + r"\mlminiproj", r"college\mlminiproj"),
    (O + r"\dsa", r"college\dsa"),
    (O + r"\C programs", r"college\c-programs"),
    (O + r"\cpp programs", r"college\cpp-programs"),
    (O + r"\cpp experiments", r"college\cpp-experiments"),
    (O + r"\personal c programs", r"college\personal-c-programs"),
    (O + r"\PIC experiments", r"college\pic-experiments"),
    (O + r"\EEEE", r"college\eeee"),
    (O + r"\LTspice", r"college\ltspice"),
    (O + r"\webdev", r"college\webdev"),
    (H + r"\Academic Archive", r"college\academic-archive"),
    (D + r"\New folder", r"college\labs-misc"),
    (H + r"\Linux_Experiment", r"college\linux-experiment"),
    (D + r"\Final_Submission_IA2", r"college\final-submission-ia2"),
    # projects
    (R + r"\portfolio", r"projects\portfolio-room"),
    *[(H + "\\" + n, "projects\\portfolio-room-worktrees\\" + n) for n in PF_WORKTREES],
    (H + r"\pf-prod", r"projects\pf-prod"),
    (D + r"\new-focuslock", r"projects\focuslock"),
    (H + r"\blackscreen", r"projects\blackout"),
    (D + r"\password_manager", r"projects\password-manager"),
    (D + r"\gaze-voice", r"projects\gaze-voice"),
    (D + r"\gaze-tests", r"projects\gaze-voice\qa\reports"),
    (D + r"\phone-test", r"projects\gaze-voice\qa\phone"),
    (H + r"\expense-tracker", r"projects\expense-tracker"),
    (H + r"\expense-tracker-backups", r"projects\expense-tracker-backups"),
    (D + r"\comparison", r"projects\basketprice"),
    # extras
    (H + r"\portfolio", r"extras\portfolio"),
    (H + r"\visionfinalwebsite", r"extras\visionfinalwebsite"),
    (R + r"\vision-website", r"extras\vision-website"),
    (R + r"\rasfinalwebsite", r"extras\raswebsite"),
    (H + r"\kerabeaute-desktop-homepage", r"extras\kerabeaute-desktop-homepage"),
    (R + r"\valentines", r"extras\valentines"),
    (H + r"\rove-period-tracker", r"extras\period-tracker"),
    (H + r"\reliability-intelligence-platform", r"extras\reliability-intelligence-platform"),
    *[(R + "\\" + n, "extras\\" + n) for n in ["artemis", "new-website", "portfolio2", "uipexpt", "test", "aiusecasewebsite", "hackathons"]],
    (D + r"\investment-test", r"extras\investment-test"),
    (D + r"\cryptochain", r"extras\cryptochain"),
    (D + r"\aqi", r"extras\aqi"),
    (O + r"\vayu-drishti-v2fe", r"extras\vayu-drishti-v2fe"),
    (D + r"\railone", r"extras\railone"),
    (O + r"\myjioapp", r"extras\myjioapp"),
    (D + r"\PC-Tuneup", r"extras\pc-tuneup"),
    (O + r"\Arduino", r"extras\arduino"),
    (H + r"\tanttu", r"extras\tanttu"),
    # scratch
    (R + r"\my-portfolio", r"scratch\my-portfolio"),
    (R + r"\vision new website", r"scratch\vision new website"),
    (R + r"\vision website", r"scratch\vision website"),
    (O + r"\GitHub", r"scratch\GitHub-outer"),
    *[(H + "\\" + n, "scratch\\" + n) for n in ["tmpscripts", "silly-backup", "whisper_work", "tmp-homed",
                                              "pf-edit", "pf-lh", "pf-scratch", "pf-shots", "pf-resume-build", "pf-dist-base"]],
    (H + r"\src", r"scratch\home-src"),
    (H + r"\public", r"scratch\home-public"),
    (O + r"\New project", r"scratch\New project"),
    (D + r"\hermes", r"scratch\hermes"),
    # vault
    (H + r"\env-vault", r"_vault\env-vault"),
]
MOVES = [(s, os.path.join(DEV, d)) for s, d in MOVES]
REMOVE_IF_EMPTY = [DL + r"\beyond_hosted", DL + r"\final_hexfence (2)\final_hexfence", DL + r"\final_hexfence (2)"]
EXCLUDE_LINES = {os.path.join(DEV, r"projects\gaze-voice"): "qa/", os.path.join(DEV, r"collab\crane-sim"): "blender/"}
GIT_RESET = [os.path.join(DEV, r"extras\visionfinalwebsite")]  # 84 staged deletions, files all present: unstage only

# files outside the projects that hold old paths
def external_files():
    fs = [H + r"\.claude.json", H + r"\.claude\settings.json", H + r"\.claude\settings.local.json",
          H + r"\.arduinoIDE\arduino-cli.yaml", H + r"\.arduinoIDE\recent-sketches.json", H + r"\.arduinoIDE\recentworkspace.json",
          O + r"\ArduinoData\preferences.txt"]
    fs += [os.path.join(CD, f) for f in os.listdir(CD) if f.endswith(".json")]
    for root in (CD + r"\claude-code-sessions", H + r"\.claude\scheduled-tasks"):
        for dp, _, files in os.walk(root):
            fs += [os.path.join(dp, f) for f in files if f.endswith((".json", ".md"))]
    return [f for f in fs if os.path.isfile(f)]

NOTE_EXT = (".md", ".bat", ".cmd", ".ps1", ".vbs", ".sh")  # no .txt: those are logs/records, rewriting would falsify them
NOTE_JSON_DIRS = (".vscode", ".claude", ".cursor")
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".wrangler", "venv", ".venv", "__pycache__", ".gradle", "Pods",
             ".next", ".expo", "Library", "target", "worktrees"}

# ---------------------------------------------------------------- path rewriting
PAIRS = sorted(MOVES, key=lambda p: -len(p[0]))
TAIL = r"(?![A-Za-z0-9_\-]|\.[A-Za-z0-9])"
def _rx(sep_in):
    alts = []
    for old, _ in PAIRS:
        alts.append(sep_in.join(re.escape(c) for c in old.split("\\")))
    return re.compile("(" + "|".join(alts) + ")" + TAIL, re.IGNORECASE)
STYLES = [("\\\\", r"\\\\"), ("\\", r"\\"), ("/", "/")]  # (separator in output, separator regex)
RX = [(out, _rx(rx)) for out, rx in STYLES]
LOOKUP = {}
for old, new in PAIRS:
    for out, _ in STYLES:
        LOOKUP[old.replace("\\", out).lower()] = new.replace("\\", out)

def rewrite(text):
    n = 0
    def sub(m):
        nonlocal n
        n += 1
        return LOOKUP[m.group(1).lower()]
    for _, rx in RX:  # double-backslash first so "\\" is not half-matched as "\"
        text = rx.sub(sub, text)
    return text, n

def enc(p):
    return re.sub(r"[^A-Za-z0-9]", "-", p)

# ---------------------------------------------------------------- helpers
def log(*a):
    print(*a, flush=True)

def journal_load():
    return json.load(open(JOURNAL, encoding="utf-8")) if os.path.exists(JOURNAL) else {"moves": [], "files": [], "renames": [], "task": None}

def journal_save(j):
    os.makedirs(BACKUP, exist_ok=True)
    json.dump(j, open(JOURNAL, "w", encoding="utf-8"), indent=1)

def backup_file(path, j):
    dst = os.path.join(BACKUP, "files", re.sub(r"[:\\/]", "_", path))
    if not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(path, dst)
        j["files"].append([path, dst]); journal_save(j)

def read_text(p):
    raw = open(p, "rb").read()
    if b"\0" in raw[:2000]:
        return None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None

def ps(cmd):
    return subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True)

def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True)

def note_files(top):
    for dp, dirs, files in os.walk(top):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        rel_depth = dp[len(top):].count(os.sep)
        for f in files:
            p = os.path.join(dp, f)
            in_cfg = os.path.basename(dp) in NOTE_JSON_DIRS and f.endswith(".json")
            if (f.lower().endswith(NOTE_EXT) and rel_depth <= 4) or in_cfg:
                try:
                    if os.path.getsize(p) < 2_000_000:
                        yield p
                except OSError:
                    pass

def worktree_paths(repo):
    out = git("-C", repo, "worktree", "list", "--porcelain").stdout
    return [l[9:].replace("/", "\\") for l in out.splitlines() if l.startswith("worktree ")][1:]

def map_path(p):
    for old, new in PAIRS:
        if p.lower() == old.lower() or p.lower().startswith(old.lower() + "\\"):
            return new + p[len(old):]
    return p

BLOCKERS = {"claude", "code", "cursor", "antigravity", "antigravity ide", "githubdesktop", "node", "java", "mongod",
            "python", "pythonw", "wscript", "gradle", "adb", "studio64", "devenv", "blender", "unity"}

def running_blockers():
    out = ps("Get-Process | Select-Object Id,ProcessName | ConvertTo-Json -Compress").stdout
    procs = json.loads(out) if out.strip() else []
    me = {os.getpid(), os.getppid()}
    return sorted({f"{p['ProcessName']} ({p['Id']})" for p in procs if p["ProcessName"].lower() in BLOCKERS and p["Id"] not in me})

# ---------------------------------------------------------------- plan / execute
def plan_and_maybe_run(execute):
    problems = []
    log("=== 1. Preflight")
    seen_src = set()
    for s, d in MOVES:
        inside_prev = any(s.lower().startswith(ps_.lower() + "\\") for ps_ in seen_src)
        if not os.path.isdir(s) and not inside_prev:
            problems.append(f"missing source: {s}")
        if os.path.exists(d):
            problems.append(f"destination already exists: {d}")
        seen_src.add(s)
    if not os.path.splitdrive(DEV)[0].lower() == os.path.splitdrive(H)[0].lower():
        problems.append("C:\\dev is on a different drive from the sources (moves would be copies)")
    blockers = running_blockers()
    if blockers:
        (problems if execute else []).append("close these first: " + ", ".join(blockers))
        log("  running programs that could hold files open:", ", ".join(blockers))
    for p in problems:
        log("  PROBLEM:", p)
    if not problems:
        log("  ok: all sources found, no destination exists")
    if execute and problems:
        log("Stopping: fix the problems above and run again. Nothing was changed.")
        sys.exit(1)

    # record worktrees before anything moves
    wt = {}
    for s, _ in MOVES:
        if os.path.isdir(os.path.join(s, ".git")):
            paths = worktree_paths(s)
            if paths:
                wt[s] = paths
    j = journal_load() if execute else None

    log("\n=== 2. Backup ->", BACKUP)
    ext = external_files()
    log(f"  {len(ext)} config/session files, Windows task XML, shortcuts (each file is copied right before it changes)")
    if execute:
        os.makedirs(BACKUP, exist_ok=True)
        ps(f"Export-ScheduledTask -TaskName {TRADER_TASK} | Out-File -Encoding utf8 '{BACKUP}\\{TRADER_TASK}.xml'")

    log("\n=== 3. Pause Windows task", TRADER_TASK)
    state = ps(f"(Get-ScheduledTask -TaskName {TRADER_TASK}).State").stdout.strip()
    log("  current state:", state or "not found")
    if execute and state == "Ready":
        ps(f"Disable-ScheduledTask -TaskName {TRADER_TASK} | Out-Null"); j["task"] = "was-ready"; journal_save(j)

    log(f"\n=== 4. Move {len(MOVES)} folders")
    for s, d in MOVES:
        log(f"  {s}\n      -> {d}")
        if execute:
            os.makedirs(os.path.dirname(d), exist_ok=True)
            try:
                os.rename(s, d)
            except OSError as e:
                log(f"\n  FAILED: {e}\n  Something has a file open in that folder. Close it and run --execute again "
                    f"(finished moves are skipped), or run --undo to put everything back.")
                sys.exit(2)
            j["moves"].append([s, d]); journal_save(j)
    for e in REMOVE_IF_EMPTY:
        log(f"  remove if empty: {e}")
        if execute and os.path.isdir(e) and not os.listdir(e):
            os.rmdir(e)

    log("\n=== 5. Git fixes")
    for main, paths in wt.items():
        newmain = map_path(main); newpaths = [map_path(p) for p in paths]
        log(f"  worktree repair {newmain}  ({len(paths)} worktrees: " + ", ".join(os.path.basename(p) for p in newpaths) + ")")
        if execute:
            r = git("-C", newmain, "worktree", "repair", *newpaths)
            if r.returncode:
                log("    WARNING:", r.stderr.strip())
    for repo, line in EXCLUDE_LINES.items():
        log(f"  add '{line}' to {repo}\\.git\\info\\exclude")
        if execute:
            ex = os.path.join(repo, ".git", "info", "exclude")
            os.makedirs(os.path.dirname(ex), exist_ok=True)
            cur = open(ex, encoding="utf-8").read() if os.path.exists(ex) else ""
            if line not in cur.splitlines():
                open(ex, "a", encoding="utf-8").write(("\n" if cur and not cur.endswith("\n") else "") + line + "\n")
    for repo in GIT_RESET:
        log(f"  git reset (unstage only, files untouched) in {repo}")
        if execute:
            git("-C", repo, "reset", "-q")

    log("\n=== 6. Rewrite old paths in project notes (CLAUDE.md, AGENTS.md, handoffs, .bat/.ps1/.vbs, .vscode/.claude json)")
    total_f = total_n = 0
    for s, d in MOVES:
        top = d if execute else s
        if not os.path.isdir(top):
            continue
        for p in note_files(top):
            t = read_text(p)
            if t is None:
                continue
            t2, n = rewrite(t)
            if n:
                total_f += 1; total_n += n
                log(f"    {n:3d} x {map_path(p) if not execute else p}")
                if execute:
                    backup_file(p, j); open(p, "w", encoding="utf-8", newline="").write(t2)
    log(f"  {total_n} paths in {total_f} files")

    log("\n=== 7. Rewrite old paths in Claude app/CLI data and tool config")
    tf = tn = 0
    for p in ext:
        t = read_text(p)
        if t is None:
            continue
        t2, n = rewrite(t)
        if n:
            tf += 1; tn += n
            if not p.startswith(CD + r"\claude-code-sessions"):
                log(f"    {n:4d} x {p}")
            if execute:
                backup_file(p, j); open(p, "w", encoding="utf-8", newline="").write(t2)
    sess = sum(1 for p in ext if p.startswith(CD + r"\claude-code-sessions"))
    log(f"  {tn} paths in {tf} files (session records are among them; {sess} session files checked)")

    log("\n=== 8. Rename ~\\.claude\\projects folders")
    pdir = H + r"\.claude\projects"
    for name in sorted(os.listdir(pdir)):
        for old, new in PAIRS:
            eo = enc(old)
            if name.lower() == eo.lower() or name.lower().startswith(eo.lower() + "-"):
                target = enc(new) + name[len(eo):]
                src, dst = os.path.join(pdir, name), os.path.join(pdir, target)
                merge = os.path.exists(dst)
                log(f"  {name}\n      -> {target}{'  (merge into existing)' if merge else ''}")
                if execute:
                    if not merge:
                        os.rename(src, dst)
                    else:
                        for c in os.listdir(src):
                            if not os.path.exists(os.path.join(dst, c)):
                                os.rename(os.path.join(src, c), os.path.join(dst, c))
                            else:
                                log("      kept both? no: already exists, left in old folder:", c)
                        if not os.listdir(src):
                            os.rmdir(src)
                    j["renames"].append([src, dst, merge]); journal_save(j)
                break

    log("\n=== 9. Windows task + shortcuts")
    act = ps(f"$a=(Get-ScheduledTask -TaskName {TRADER_TASK}).Actions[0]; $a.Execute+'|'+$a.Arguments+'|'+$a.WorkingDirectory").stdout.strip()
    new_act = "|".join(rewrite(x)[0] for x in act.split("|")) if act else ""
    log(f"  {TRADER_TASK}: {act}\n      -> {new_act}")
    if execute and act and new_act != act:
        e, a, w = new_act.split("|")
        q = lambda s: s.replace("'", "''")
        wd = f" -WorkingDirectory '{q(w)}'" if w else ""
        ps(f"$n=New-ScheduledTaskAction -Execute '{q(e)}' -Argument '{q(a)}'{wd}; Set-ScheduledTask -TaskName {TRADER_TASK} -Action $n | Out-Null")
    if execute and j.get("task") == "was-ready":
        ps(f"Enable-ScheduledTask -TaskName {TRADER_TASK} | Out-Null")
    log("  VayuDrishti-StationCapture: already disabled and points at a folder that no longer exists; left alone")
    lnk_dirs = [D, os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs")]
    lnks = []
    for root in lnk_dirs:
        for dp, _, files in os.walk(root):
            lnks += [os.path.join(dp, f) for f in files if f.lower().endswith(".lnk")]
    mp = json.dumps({"pairs": [[o, n] for o, n in PAIRS]})
    script = r"""
$m = (ConvertFrom-Json $env:MOVE_MAP).pairs; $sh = New-Object -ComObject WScript.Shell
function Fix([string]$s) { if (-not $s) { return $s }; foreach ($p in $m) { $o=[regex]::Escape($p[0]); $s = [regex]::Replace($s, "(?i)$o(?![A-Za-z0-9_\-])", $p[1].Replace('$','$$')) }; return $s }
foreach ($f in $env:LNKS.Split('|')) { if (-not $f) { continue }; $l = $sh.CreateShortcut($f)
  $t=Fix $l.TargetPath; $a=Fix $l.Arguments; $w=Fix $l.WorkingDirectory; $i=Fix $l.IconLocation
  if ($t -ne $l.TargetPath -or $a -ne $l.Arguments -or $w -ne $l.WorkingDirectory -or $i -ne $l.IconLocation) {
    "  $f -> $t $a"; if ($env:DO_IT -eq '1') { $l.TargetPath=$t; $l.Arguments=$a; $l.WorkingDirectory=$w; $l.IconLocation=$i; $l.Save() } } }"""
    if execute:
        for f in lnks:
            backup_file(f, j)
    env = dict(os.environ, MOVE_MAP=mp, LNKS="|".join(lnks), DO_IT="1" if execute else "0")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True, env=env)
    log(r.stdout.rstrip() or "  no shortcuts point at moved folders");
    if r.stderr.strip():
        log("  shortcut WARN:", r.stderr.strip()[:300])

    log("\n=== Not handled (by design)")
    log("  - Antigravity chat history (~\\.gemini\\antigravity) is not rewritten; its worktrees stay and are repaired above.")
    log("  - VS Code / Cursor / GitHub Desktop 'recent' lists will show old paths; reopen from C:\\dev.")
    log("  - ArduinoData, venvs (mitmproxy-venv, whisper_env), Codex, Downloads leftovers stay where they are.")
    if execute:
        log("\nDONE. Backup + journal in", BACKUP, "- run `python move.py --undo` to reverse.")
    else:
        log("\nDRY RUN ONLY - nothing was changed.")

def undo():
    j = journal_load()
    for src, dst, merge in reversed(j["renames"]):
        if not merge and os.path.isdir(dst) and not os.path.exists(src):
            os.rename(dst, src); log("unrename", dst)
        elif merge:
            log("merged folder, restore by hand if needed:", dst)
    for path, bak in j["files"]:
        shutil.copy2(bak, path); log("restored", path)
    for s, d in reversed(j["moves"]):
        if os.path.isdir(d) and not os.path.exists(s):
            os.makedirs(os.path.dirname(s), exist_ok=True); os.rename(d, s); log("moved back", s)
    xml = os.path.join(BACKUP, TRADER_TASK + ".xml")
    if os.path.exists(xml):
        ps(f"Register-ScheduledTask -TaskName {TRADER_TASK} -Xml (Get-Content -Raw '{xml}') -Force | Out-Null")
    back = sorted(((n, o) for o, n in MOVES), key=lambda p: -len(p[0]))
    def unmap(p):
        for new, old in back:
            if p.lower() == new.lower() or p.lower().startswith(new.lower() + "\\"):
                return old + p[len(new):]
        return p
    for s, _ in [m for m in MOVES if os.path.isdir(os.path.join(m[0], '.git'))]:
        git("-C", s, "worktree", "repair", *[unmap(p) for p in worktree_paths(s)])
    log("Undo finished. Check `git worktree list` in portfolio and silly-heisenberg.")

if __name__ == "__main__":
    if "--undo" in sys.argv:
        undo()
    else:
        plan_and_maybe_run("--execute" in sys.argv)
