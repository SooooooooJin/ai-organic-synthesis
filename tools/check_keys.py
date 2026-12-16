"""커밋이나 제출 전에 API 키가 파일에 들어 있는지 검사한다.

사용법 (project 폴더에서):
    python tools/check_keys.py              # 프로젝트 전체 + git 기록
    python tools/check_keys.py <경로> ...   # 지정한 파일이나 폴더만

검사 방법
  1. 환경변수에 저장된 실제 키 값과 똑같은 문자열을 찾는다.
  2. 흔한 키 형식을 찾는다.
.gitignore로 제외한 파일도 검사한다(압축 파일로 제출할 때 섞일 수 있으므로).
docx, zip은 안쪽까지 본다. 그림 속 글자는 읽지 못하므로 목록만 출력한다.
찾은 키 값은 화면에 출력하지 않는다.

종료 코드: 0 발견 없음, 1 키 의심 문자열 발견, 2 검사하지 못한 파일이나 오류 있음
"""
import io
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff"}
SECRET_NAME = re.compile(r"(API_?KEY|TOKEN|SECRET)", re.I)
PATTERNS = [
    ("AIMy 키 형식", rb"(?<![A-Za-z0-9])baz[A-Za-z0-9_\-]{30,}"),
    ("Upstage 키 형식", rb"(?<![A-Za-z0-9])up_[A-Za-z0-9]{20,}"),
    ("sk- 키 형식", rb"(?<![A-Za-z0-9])sk-[A-Za-z0-9_\-]{20,}"),
    ("GitHub 토큰 형식", rb"(?<![A-Za-z0-9])(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{20,}"),
    ("Bearer 토큰", rb"(?i)bearer\s+[A-Za-z0-9_\-.]{20,}"),
    ("키를 직접 적은 줄",
     rb"(?i)(?:api_?key|token|secret)[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{20,}"),
]
PATTERNS = [(name, re.compile(rx)) for name, rx in PATTERNS]


def load_secrets():
    """환경변수의 실제 키. 터미널을 다시 열지 않았어도 찾도록 레지스트리도 읽는다."""
    pairs = dict(os.environ)
    if sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                for i in range(winreg.QueryInfoKey(key)[1]):
                    name, value, _ = winreg.EnumValue(key, i)
                    pairs.setdefault(name, str(value))
        except OSError:
            pass
    return {n: v.strip().encode() for n, v in pairs.items()
            if SECRET_NAME.search(n) and len(v.strip()) >= 16}


class Scanner:
    def __init__(self, secrets):
        self.secrets = secrets
        self.found = []
        self.images = []
        self.unchecked = []
        self.count = 0

    def match(self, label, data):
        hits = set()
        # NUL을 지우면 PowerShell이 만든 UTF-16 파일도 같은 방법으로 찾을 수 있다.
        for view in {data, data.replace(b"\0", b"")}:
            for name, value in self.secrets.items():
                pos = view.find(value)
                if pos >= 0:
                    hits.add((view.count(b"\n", 0, pos) + 1, f"환경변수 {name}의 실제 값"))
            for name, rx in PATTERNS:
                for m in rx.finditer(view):
                    hits.add((view.count(b"\n", 0, m.start()) + 1, name))
        self.found += [(label, line, why) for line, why in sorted(hits)]

    def scan(self, label, data):
        self.count += 1
        self.match(label, data)
        suffix = Path(label).suffix.lower()
        if suffix in IMAGES:
            self.images.append(label)
        elif suffix == ".pdf":
            self.scan_pdf(label, data)
        elif data[:4] == b"PK\x03\x04":
            try:
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    for item in z.infolist():
                        if not item.is_dir():
                            self.scan(f"{label} > {item.filename}", z.read(item))
            except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as e:
                self.unchecked.append(f"{label} ({e})")
        elif suffix == ".xml":
            # Word는 한 단어를 여러 태그로 나눠 저장하므로 태그를 지우고 한 번 더 본다.
            self.match(label, re.sub(rb"<[^>]+>", b"", data))

    def scan_pdf(self, label, data):
        tool = shutil.which("pdftotext")
        if not tool:
            self.unchecked.append(f"{label} (pdftotext가 없어 PDF 본문을 읽지 못함)")
            return
        done = subprocess.run([tool, "-", "-"], input=data, capture_output=True)
        if done.returncode:
            self.unchecked.append(f"{label} (pdftotext 오류)")
        else:
            self.match(label, done.stdout)

    def scan_path(self, path):
        files = [path]
        if path.is_dir():
            files = []
            for folder, dirs, names in os.walk(path, onerror=self.walk_error):
                dirs[:] = [d for d in dirs if d != ".git"]
                files += [Path(folder) / n for n in names]
        for f in sorted(files):
            label = str(f.relative_to(ROOT)) if f.is_relative_to(ROOT) else str(f)
            try:
                data = f.read_bytes()
            except OSError as e:
                self.unchecked.append(f"{label} ({e.strerror})")
            else:
                self.scan(label, data)

    def walk_error(self, e):
        self.unchecked.append(f"{e.filename} ({e.strerror})")


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), "-c", "core.quotepath=off", *args],
                          capture_output=True, check=True).stdout


def scan_git(scanner):
    """지운 파일도 git 기록에는 남으므로 모든 커밋과 스테이징한 내용을 검사한다."""
    if not (ROOT / ".git").exists():
        return
    try:
        blobs = {}
        for line in git("ls-files", "-s").decode("utf-8", "replace").splitlines():
            meta, name = line.split("\t", 1)
            blobs[meta.split()[1]] = name
        for line in git("rev-list", "--objects", "--all").decode("utf-8", "replace").splitlines():
            sha, _, name = line.partition(" ")
            if name:
                blobs.setdefault(sha, name)
        for sha, name in blobs.items():
            if git("cat-file", "-t", sha).strip() == b"blob":
                scanner.scan(f"[git {sha[:7]}] {name}", git("cat-file", "blob", sha))
        scanner.match("[git 커밋 메시지]", git("log", "--all", "--format=%B") if
                      git("rev-list", "--all", "-n", "1") else b"")
    except (OSError, subprocess.CalledProcessError) as e:
        scanner.unchecked.append(f"git 기록 ({e})")


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")
    targets = [Path(a).resolve() for a in sys.argv[1:]]
    missing = [str(t) for t in targets if not t.exists()]
    if missing:
        print("경로가 없습니다:", ", ".join(missing))
        return 2

    secrets = load_secrets()
    scanner = Scanner(secrets)
    for target in targets or [ROOT]:
        scanner.scan_path(target)
    if not targets:
        scan_git(scanner)

    print(f"검사한 항목: {scanner.count}개 (압축 파일 안쪽과 git 기록 포함)")
    if secrets:
        print("직접 대조한 환경변수:", ", ".join(sorted(secrets)))
    else:
        print("주의: 환경변수에서 키를 찾지 못해 키 형식으로만 검사했습니다.")
    images = [i for i in scanner.images if not i.startswith("[git")]
    if images:
        print(f"\n그림 {len(images)}개는 글자를 읽지 못합니다. 직접 열어 확인하세요:")
        for i in images:
            print("  -", i)
    if scanner.unchecked:
        print("\n검사하지 못한 항목:")
        for u in scanner.unchecked:
            print("  -", u)
    if scanner.found:
        print("\n[위험] 키로 의심되는 문자열이 있습니다 (값은 표시하지 않음):")
        for label, line, why in scanner.found:
            print(f"  - {label}:{line}  {why}")
        print("진짜 키라면 파일에서 지우고, 이미 올렸거나 공유했다면 키를 새로 발급받으세요.")
        return 1
    if scanner.unchecked:
        return 2
    print("\n[통과] 키로 의심되는 문자열이 없습니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
