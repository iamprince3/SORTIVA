"""Read-only release checks for local links, archive integrity, and private material."""
from pathlib import Path
import json
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
LINK=re.compile(r"""\[[^\]\n]*\]\((<[^>]+>|[^\s)]+)(?:\s+"[^"]*")?\)""")
HTML=re.compile(r"""<(?:img|a)\b[^>]+\b(?:src|href)=["']([^"']+)["']""",re.I)
PRIVATE=[
    re.compile(r'(?i)(?:[A-Z]:[\\/](?:Users|Project)[\\/][^\s]+|/(?:mnt|home)/[^/\s]+/)'),
    re.compile(r'-----BEGIN (?:OPENSSH |RSA |EC |DSA |ENCRYPTED )?PRIVATE KEY-----'),
    re.compile(r'\b(?:gh[oprsu]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AIza[0-9A-Za-z_-]{34,}|AKIA[A-Z0-9]{16}|sk-proj-[A-Za-z0-9_-]{30,})\b'),
]
DENY={'.project','.pem','.p12','.key','.pfx','.cert','.db','.sqlite','.sqlite3','.zip','.log','.mp4'}
TEXT={'.md','.py','.js','.html','.css','.st','.svg','.txt','.csv','.json','.yml','.yaml','.cff','.gitignore','.xml','.toml'}
def run():
    files=subprocess.check_output(['git','ls-files','-z','--cached','--others','--exclude-standard'],cwd=ROOT).decode().strip('\0').split('\0')
    findings=[]; links=0; bytes_total=0
    for rel in sorted(set(files)):
        p=ROOT/rel
        if not p.is_file():continue
        if p.is_symlink() or not p.resolve().is_relative_to(ROOT):
            findings.append((rel,'external/symlink'));continue
        suffix=p.suffix.lower()
        size=p.stat().st_size
        bytes_total+=size
        if size==0 and suffix in {'.pdf','.xlsx','.gif','.png','.jpg','.svg'}:
            findings.append((rel,'empty media/archive'))
        if suffix in DENY or any(n in {'.env','.venv','node_modules','__pycache__'} for n in p.relative_to(ROOT).parts):
            findings.append((rel,'forbidden artifact type'))
        if suffix=='.xlsx':
            with ZipFile(p) as x:
                if x.testzip() or any(q.startswith(('xl/externalLinks/','xl/vbaProject')) for q in x.namelist()):
                    findings.append((rel,'corrupt, macro or external link'))
        if suffix not in TEXT:continue
        t=p.read_text(encoding='utf-8-sig',errors='replace')
        if any(q.search(t) for q in PRIVATE):
            findings.append((rel,'possible private path, address or credential'))
        if suffix!='.md':continue
        for target in LINK.findall(t)+HTML.findall(t):
            parsed=urlsplit(target.strip('<>'))
            if parsed.scheme or parsed.netloc or not parsed.path:continue
            links+=1
            dest=(p.parent/unquote(parsed.path)).resolve()
            if not dest.is_relative_to(ROOT) or not dest.exists():
                findings.append((rel,'missing local link: '+target))
    print(json.dumps(dict(scanned_files=len(set(files)),relative_links=links,working_tree_bytes=bytes_total,findings=findings),indent=2))
    return bool(findings)

if __name__=='__main__':
    sys.exit(run())
