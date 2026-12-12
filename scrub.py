"""Replace real-looking bank SMS details with fake ones in the current directory tree.
Run by git filter-branch --tree-filter (cwd = commit's tree). Arg 1: file of 12-digit refs to remap."""
import hashlib, os, re, sys

refs = [l.strip() for l in open(sys.argv[1], encoding="utf-8") if l.strip()]

def fake_ref(n: str) -> str:
    h = str(int(hashlib.sha256(("fake-" + n).encode()).hexdigest(), 16))
    return n[:2] + h[:10]

WORDS = [  # (pattern, replacement) — case variants listed explicitly
    (r"\bVINCHURKAR\b", "SAMPLEKAR"), (r"\bVinchurkar\b", "Samplekar"), (r"\bvinchurkar\b", "samplekar"),
    (r"\bSONIYA\b", "TESTA"), (r"\bSoniya\b", "Testa"), (r"\bsoniya\b", "testa"),
    (r"\bASHA\b", "ANITA"), (r"\bAsha\b", "Anita"), (r"\basha\b", "anita"),
    (r"\bDILIP\b", "KIRAN"), (r"\bDilip\b", "Kiran"), (r"\bdilip\b", "kiran"),
    (r"\bRAVI\b", "ARUN"), (r"\bRavi\b", "Arun"), (r"\bravi\b", "arun"),
    (r"(?<!\d)3262(?!\d)", "3333"), (r"(?<!\d)3630(?!\d)", "3636"),
    (r"(?<!\d)4954(?!\d)", "4545"), (r"(?<!\d)8578(?!\d)", "5858"),
]
WORDS = [(re.compile(p), s) for p, s in WORDS]
REF = re.compile(r"(?<!\d)(" + "|".join(map(re.escape, refs)) + r")(?!\d)") if refs else None
EXTS = {".ts", ".tsx", ".js", ".jsx", ".kt", ".java", ".md", ".json", ".txt"}
SKIP_DIRS = {".git", "node_modules", "android/build", "ios/Pods"}
SKIP_FILES = {"package-lock.json", "yarn.lock"}

for root, dirs, files in os.walk("."):
    dirs[:] = [d for d in dirs if d not in {".git", "node_modules", "build", "Pods"}]
    for f in files:
        if f in SKIP_FILES or os.path.splitext(f)[1] not in EXTS:
            continue
        p = os.path.join(root, f)
        try:
            with open(p, "r", encoding="utf-8", newline="") as fh:
                src = fh.read()
        except (UnicodeDecodeError, OSError):
            continue
        out = src
        for rx, rep in WORDS:
            out = rx.sub(rep, out)
        if REF:
            out = REF.sub(lambda m: fake_ref(m.group(1)), out)
        if out != src:
            with open(p, "w", encoding="utf-8", newline="") as fh:
                fh.write(out)
