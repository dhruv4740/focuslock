"""Scan every blob reachable from any ref in bare mirrors for secrets and personal data.
Usage: python pubscan.py <dir-with-*.git-mirrors> > report.txt"""
import os, re, subprocess, sys
from collections import defaultdict

ROOT = sys.argv[1]
SECRET = {
    "private-key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "aws-key": r"AKIA[0-9A-Z]{16}",
    "github-token": r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}",
    "openai/anthropic-key": r"sk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}",
    "google-key": r"AIza[0-9A-Za-z_-]{35}",
    "stripe-live": r"[sr]k_live_[0-9A-Za-z]{10,}",
    "slack": r"xox[baprs]-[0-9A-Za-z-]{10,}",
    "jwt": r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
    "hardcoded-password": r"(?i)(?:password|passwd|passcode|pwd|secret|api[_-]?key|token)\s*[:=]\s*['\"][^'\"\s]{6,}['\"]",
    "conn-string": r"(?i)(?:mongodb(?:\+srv)?|postgres(?:ql)?|mysql|redis)://[^\s'\"]*:[^\s'\"@]+@",
}
PERSONAL = {
    "phone-IN": r"(?<![\d.])(?:\+91[\s-]?)?[6-9]\d{9}(?![\d.])",
    "email": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    "upi-id": r"\b[\w.-]{3,}@(?:ok(?:axis|hdfcbank|icici|sbi)|ybl|paytm|upi|axl|ibl|apl|ptyes|ptsbi)\b",
    "bank-sms": r"(?i)(?:debited|credited|withdrawn)\b.{0,60}?(?:a/c|acct|account|card)\b",
    "masked-acct": r"(?i)(?:a/c|acct|card)\s*(?:no\.?\s*)?[xX*]{2,}\d{3,4}",
    "pan": r"\b[A-Z]{5}\d{4}[A-Z]\b",
    "aadhaar": r"(?<!\d)\d{4}\s\d{4}\s\d{4}(?!\d)",
}
EMAIL_OK = re.compile(r"(?i)example\.(com|org)|noreply|no-reply|users\.noreply\.github|@test\.|@email\.com|@domain|\.(png|jpg|svg|webp)$|@\d|@[a-z]+\.local|@localhost|@sentry|@vitejs|@babel|@types|@react|@expo|@nestjs")
BAD_NAME = re.compile(r"(?i)(^|/)(\.env(\.[^/]*)?|.*\.(pem|key|p12|pfx|jks|keystore|db|sqlite3?|ab|apk|aab|csv|xlsx?)|google-services\.json|GoogleService-Info\.plist|credentials[^/]*\.json|service[-_]?account[^/]*\.json|id_rsa[^/]*|.*backup[^/]*\.json)$")
SKIP_PATH = re.compile(r"(?i)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|\.min\.js|/vendor/|node_modules/|\.map$)")
SEC = {k: re.compile(v) for k, v in SECRET.items()}
PER = {k: re.compile(v) for k, v in PERSONAL.items()}

def mask(s):
    s = s.strip()
    return s if len(s) <= 8 else s[:4] + "…" + s[-3:]

for repo in sorted(d for d in os.listdir(ROOT) if d.endswith(".git")):
    g = os.path.join(ROOT, repo)
    objs = subprocess.run(["git", "-C", g, "rev-list", "--objects", "--all"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.splitlines()
    path_of = {}
    for line in objs:
        sha, _, p = line.partition(" ")
        if p and sha not in path_of:
            path_of[sha] = p
    # keep blobs only
    batch = subprocess.run(["git", "-C", g, "cat-file", "--batch-check=%(objectname) %(objecttype) %(objectsize)"],
                           input="\n".join(path_of), capture_output=True, text=True).stdout.split("\n")
    blobs = [(l.split()[0], int(l.split()[2])) for l in batch if l.endswith(tuple("0123456789")) and " blob " in l]
    names = sorted({path_of[s] for s, _ in blobs if BAD_NAME.search(path_of[s])})
    hits = defaultdict(lambda: defaultdict(set))  # kind -> value -> paths
    for sha, size in blobs:
        p = path_of[sha]
        if size > 3_000_000 or SKIP_PATH.search(p):
            continue
        data = subprocess.run(["git", "-C", g, "cat-file", "blob", sha], capture_output=True).stdout
        if b"\0" in data[:4000]:
            continue
        t = data.decode("utf-8", "replace")
        for k, rx in list(SEC.items()) + list(PER.items()):
            for m in rx.finditer(t):
                v = m.group(0)
                if k == "email" and EMAIL_OK.search(v):
                    continue
                hits[k][v].add(p)
    print(f"\n######## {repo}  ({len(blobs)} blobs)")
    if names:
        print("  sensitive-looking FILES ever committed:")
        for n in names[:40]:
            print("    ", n)
    for k in list(SECRET) + list(PERSONAL):
        if k not in hits:
            continue
        vals = hits[k]
        print(f"  [{k}] {len(vals)} distinct")
        for v, ps in sorted(vals.items(), key=lambda kv: -len(kv[1]))[:12]:
            shown = v if k in ("email", "hardcoded-password", "bank-sms", "masked-acct") else mask(v)
            print(f"      {shown[:110]!r}  in {sorted(ps)[:3]}{' +' + str(len(ps)-3) if len(ps) > 3 else ''}")
