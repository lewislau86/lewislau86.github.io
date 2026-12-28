"""Archive the MIT-licensed original book. Never overwrite site-edited chapters.

python3 scripts/import-opencode-book.py /path/to/OpencodeSrcChineseDoc [--check]
Current chapters live in docs/opencode-source/; use sync-opencode-source.py for metadata.
"""
import argparse
from io import BytesIO
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
REV = '33c65dbaeb347bf53054d1358ff86cfd0cc34d52'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    def git(*cmd):
        return subprocess.check_output(['git', '-C', str(args.source), *cmd])
    if git('rev-parse', 'HEAD').decode().strip() != REV:
        raise SystemExit(f'请检出原书固定提交 {REV}')
    paths = git('ls-tree', '-r', '--name-only', REV).decode().splitlines()
    originals = {p: git('show', f'{REV}:{p}') for p in paths}
    archive = BytesIO()
    with ZipFile(archive, 'w', ZIP_DEFLATED) as z:
        for path, content in sorted(originals.items()):
            entry = ZipInfo(f'OpencodeSrcChineseDoc-{REV[:7]}/{path}', (2026, 12, 10, 12, 52, 24))
            entry.compress_type = ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, content)
    outputs = {'opencode-source-snapshot.zip': archive.getvalue(),
               'LICENSE.txt': originals['LICENSE'], 'LICENSE-opencode.txt': originals['LICENSE-opencode']}
    public = ROOT / 'docs/public/opencode-source'
    changed = [name for name, data in outputs.items() if not (public / name).exists() or (public / name).read_bytes() != data]
    if args.check:
        if changed:
            raise SystemExit('原书归档已过期：' + ', '.join(changed))
    else:
        public.mkdir(parents=True, exist_ok=True)
        for name, data in outputs.items():
            (public / name).write_bytes(data)
    print(f'Original archive: {len(originals)} files, licenses match {REV[:7]}; site chapters untouched.')


if __name__ == '__main__':
    main()
