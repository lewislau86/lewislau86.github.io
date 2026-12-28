"""Sync OpenCode source evidence, navigation and figures; never overwrite editorial chapters.

python3 scripts/sync-opencode-source.py --source /path/to/opencode [--check]
The source checkout must match scripts/data/opencode-source-lock.json exactly.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile
from opencode_figures import figures

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / 'docs/opencode-source'
PUBLIC = ROOT / 'docs/public/opencode-source'
LOCK = ROOT / 'scripts/data/opencode-source-lock.json'


def pretty(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    lock = json.loads(LOCK.read_text())
    rev = lock['revision']
    figure_set = figures()
    evidence_path = PUBLIC / 'outputs/memory/report.json'
    evidence = json.loads(evidence_path.read_text()) if evidence_path.exists() else None
    validation = 'Static source review and document checks; live models and full upstream suite not executed.'
    if evidence:
        if evidence['revision'] != rev: raise SystemExit('Memory evidence uses a different source revision')
        for test in evidence['tests']:
            output = evidence_path.parent / test['output']
            if sha256(output.read_bytes()).hexdigest() != test['sha256']:
                raise SystemExit(f'Memory test output changed: {output}')
        fixture = evidence.get('fixture')
        if fixture and sha256((ROOT / fixture['source']).read_bytes()).hexdigest() != fixture['sha256']:
            raise SystemExit('Memory fixture differs from executed evidence')
        validation += ' Selected offline test evidence: outputs/memory/report.json (see each group status).'
    def git(*cmd):
        return subprocess.check_output(['git', '-C', str(args.source), *cmd])
    if git('rev-parse', 'HEAD').decode().strip() != rev:
        raise SystemExit(f'需要官方固定提交：{rev}')
    # Git objects are the evidence source; uncommitted upstream files cannot affect results.
    sources = {}
    for row in lock['chapters']:
        text = (BOOK / (row['slug'] + '.md')).read_text()
        for ref in row['references']:
            path = ref['path']
            if path not in sources:
                sources[path] = git('show', f'{rev}:{path}')
            lines = sources[path].decode().splitlines()
            if not 1 <= ref['start'] <= ref['end'] <= len(lines):
                raise SystemExit(f'源码行号越界：{path}')
            expected = f"{lock['repository']}/blob/{rev}/{path}#L{ref['start']}-L{ref['end']}"
            if expected not in text:
                raise SystemExit(f"正文缺少登记引用：{row['slug']} / {path}")
        if '2026 年 1 月 OpenCode 源码快照**，文档固定' in text or '不要手改 -->' in text:
            raise SystemExit(f"旧导入覆盖了本站校订：{row['slug']}")
    license = git('show', f'{rev}:LICENSE')
    if license != (PUBLIC / 'LICENSE-opencode.txt').read_bytes():
        raise SystemExit('官方源码许可变化，先核对版权与说明')
    slugs = [p['slug'] for g in lock['groups'] for p in g['pages']]
    if len(slugs) != len(set(slugs)):
        raise SystemExit('目录有重复主题')
    expected_pages = {'index', *slugs}
    actual_pages = {p.stem for p in BOOK.glob('*.md')}
    if expected_pages - {'source-index'} != actual_pages - {'source-index'}:
        raise SystemExit(f'目录与正文不一致：{expected_pages ^ actual_pages}')
    originals = [row for row in lock['chapters'] if row['original']]
    if len(originals) != 39 or len({r['original'] for r in originals}) != 39:
        raise SystemExit('39 个原书主题的迁移映射不完整')
    outputs = {}
    def put(path, content):
        outputs[ROOT / path] = content.encode() if isinstance(content, str) else content
    sidebar = [{'text': 'OpenCode 源码中文详解', 'items': [{'text': '全书总览与阅读路线', 'link': '/opencode-source/'}]}]
    toc = ['## 全书目录', '']
    for i, group in enumerate(lock['groups'], 1):
        sidebar.append({'text': group['title'], 'collapsed': False, 'items': [
            {'text': row['label'], 'link': f"/opencode-source/{row['slug']}"} for row in group['pages']]})
        toc += [f"## {group['title']} {{#part-{i}}}", '']
        toc += [f"- [{row['label']}](./{row['slug']}.md)" for row in group['pages']]
        toc.append('')
    put('docs/.vitepress/opencode-source-sidebar.json', pretty(sidebar))
    index = (BOOK / 'index.md').read_text()
    put('docs/opencode-source/index.md', index.split('<!-- toc -->')[0] + '<!-- toc -->\n\n' + '\n'.join(toc))
    rows = ['---', 'title: 逐章源码核对索引', 'description: 每章当前源码位置、固定行号与原书迁移关系。', 'pageClass: opencode-book', '---', '',
            '<!-- 由 scripts/sync-opencode-source.py 生成；正文校订在各章直接维护。 -->', '',
            '# 逐章源码核对索引', '', '[全书总览](./index.md) · [版本基线](./version-guide.md)', '',
            '::: tip 本章学习目标', '从主题找到固定源码，并区分原书目录、当前实现与验证范围。', ':::', '', '<OpenCodeMap active="source-index" />', '',
            f"所有链接固定到官方 `{rev[:7]}`。以下索引核对文件存在、行号范围和内容摘要；它不能自动证明正文语义正确，也不等于运行了这些模块。", '',
            f"共 {len(lock['chapters'])} 篇主题、{sum(len(r['references']) for r in lock['chapters'])} 处登记引用、{len(sources)} 个不同源码文件。39 个原书主题均有迁移记录，新增 {sum(not r['original'] for r in lock['chapters'])} 篇主线专题。", '',
            '## 逐章对应', '', '| 当前章节 | 原书文件 | 当前源码入口 |', '| --- | --- | --- |']
    for row in lock['chapters']:
        first = row['references'][0]
        path = first['path']
        link = f"{lock['repository']}/blob/{rev}/{path}#L{first['start']}-L{first['end']}"
        rows.append(f"| [{row['title']}](./{row['slug']}.md) | {'`' + row['original'] + '`' if row['original'] else '本站新增'} | [{path}]({link}) |")
    rows += ['', '## 核对方法与维护', '', '当前正文直接维护在 `docs/opencode-source/`。修改后运行以下命令刷新索引、配图与摘要；`--check` 只比对，不改文件。源码 checkout 必须处于锁定提交，脚本读取 Git 对象，忽略上游未提交文件。', '',
             '```sh', 'python3 scripts/sync-opencode-source.py --source /path/to/opencode', 'python3 scripts/sync-opencode-source.py --source /path/to/opencode --check', 'npm run docs:build', '```', '',
             '这两条 Python 命令属于本站维护命令，不会启动 OpenCode 或调用模型。原书导入器现在只生成归档和许可，不再覆盖正文。更新到另一个 SHA 时必须重新审阅正文、行号与来源文件，不能只修改版本字符串。', '',
             '::: warning 常见误区', '源码引用校验不是自动语义审稿。上游 test 文件存在不代表本次已运行；专题内实际离线测试见版本页，本书没有声称全仓或真实模型测试通过。', ':::', '',
             '## 本章结论', '', '以固定源码查事实，以正文解释职责，以实际运行验收功能。三个证据范围分别记录。', '',
             '## 检查理解', '', '索引全部通过后，是否就能声称所有 provider 已可用？', '', '<details><summary>参考答案</summary>', '',
             '不能。索引只确认源码与文档引用一致，provider 可用性仍需凭证、连接、协议与真实调用验证。', '', '</details>', '',
             '## 参考资料', '', '[机器可读清单](/opencode-source/manifest.json) · [版本与许可](./version-guide.md) · [返回全书总览](./index.md)', '']
    put('docs/opencode-source/source-index.md', '\n'.join(rows))
    for name, svg in figure_set.items():
        put('docs/public/opencode-source/figures/' + name, svg)
    notice = f'''OpenCode 源码中文详解 · 本站校订说明
原作：Ubik42 / OpencodeSrcChineseDoc（原作者说明中文讲解由 Claude Opus 4.5 生成）。
原书固定提交：{lock['original']['revision']}。
原书源码：作者注明 2026 年 1 月快照，未给出对应官方 SHA。
本站当前分析：{lock['repository']} / dev / {rev}。
源码提交时间：{lock['committed_at']}；核对日期：{lock['checked_on']}（{lock['timezone']}）。
核对当日 latest release：{lock['latest_release']['tag']}（区别于开发分支）。
原文版权：Copyright (c) 2026 Ubik42，MIT，见 LICENSE.txt。
源码版权：Copyright (c) 2025 opencode，MIT，见 LICENSE-opencode.txt。
改编：保留原书 39 个主题地址，依据当前官方固定源码重写正文；
新增 Effect、AI 运行时、Code Mode、记忆与上下文五章、版本说明与源码索引；
共 {len(figure_set)} 张脚本生成的职责/流程图；
统一网站导航、课程地图、阅读工具与主题。兼容字段与当前运行能力分别说明。
原书原文件完整保留在 opencode-source-snapshot.zip，未将旧示例作为新版 API。
当前正文在 docs/opencode-source/ 维护；import-opencode-book.py 仅维护原书归档。
验证范围：静态源码研读、引用与产物一致性、站点构建和页面检查。
未运行上游全套测试、真实模型或跨平台服务；专题离线验证见 outputs/memory/report.json。
非 OpenCode 官方文档；代码链接用于研读，不构成生产可用性承诺。
'''
    put('docs/public/opencode-source/NOTICE.txt', notice)
    with ZipFile(PUBLIC / 'opencode-source-snapshot.zip') as z:
        original_files = {name.split('/', 1)[1]: sha256(z.read(name)).hexdigest() for name in z.namelist()}
    editorial = {}
    for name in sorted(expected_pages - {'source-index', 'index'}):
        editorial['docs/opencode-source/' + name + '.md'] = sha256((BOOK / (name + '.md')).read_bytes()).hexdigest()
    manifest = {
        'repository': lock['repository'], 'revision': rev, 'branch': lock['branch'],
        'checked_on': lock['checked_on'], 'committed_at': lock['committed_at'], 'latest_release': lock['latest_release'],
        'original': lock['original'], 'validation': validation,
        'memory_evidence': evidence,
        'source_files': {p: {'sha256': sha256(data).hexdigest(), 'lines': len(data.decode().splitlines())} for p, data in sorted(sources.items())},
        'pages': [{'route': '/opencode-source/' + name, 'slug': name} for name in slugs],
        'chapters': lock['chapters'], 'original_files': original_files,
        'archive_sha256': sha256((PUBLIC / 'opencode-source-snapshot.zip').read_bytes()).hexdigest(),
        'editorial_files': editorial,
        'lock_sha256': sha256(LOCK.read_bytes()).hexdigest(),
        'generated_files': {str(p.relative_to(ROOT)): sha256(data).hexdigest() for p, data in sorted(outputs.items())},
    }
    put('docs/public/opencode-source/manifest.json', pretty(manifest))
    changed = [str(p.relative_to(ROOT)) for p, data in outputs.items() if not p.exists() or p.read_bytes() != data]
    if args.check:
        if changed:
            raise SystemExit('需刷新元数据或配图：\n' + '\n'.join(changed))
    else:
        for p, data in outputs.items():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
    print(f"OpenCode {rev[:7]}: {len(expected_pages)} pages, {len(originals)} original mappings, {len(sources)} source files, {len(figure_set)} figures verified.")


if __name__ == '__main__':
    main()
