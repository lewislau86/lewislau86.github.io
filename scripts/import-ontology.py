"""Run with the original GitHub source ZIP as the only argument."""
from pathlib import Path
import re, json, sys, zipfile, unicodedata

docs = Path('docs')
out = docs / 'ontology'
public = docs / 'public/ontology'
out.mkdir(exist_ok=True)
public.mkdir(exist_ok=True)
archive = zipfile.ZipFile(sys.argv[1])
rev = archive.comment.decode()
root = next(zipfile.Path(archive).iterdir())
book = root / 'book'
repo = 'https://github.com/utopian-yuan/ontology-book'
pack = 'BPLUS-20261221-01.zip'
for name in [pack, 'LICENSE']:
    (public / (name if name == pack else 'license.txt')).write_bytes((root / name).read_bytes())

toc = (book / '目录.md').read_text(encoding='utf8')
paths = re.findall(r'^### \[.*?\]\((.*?\.md)\)', toc, re.M)
slugs = """preface reading-guide semantics concepts scope lifecycle terminology conceptual-model
identity time rules reuse rdf owl sparql validation quality extraction graph-services rag
actions runtime patterns architecture palantir governance production transfer use-cases
collaboration enterprise-data roi glossary modeling checklist answers experiments references afterword""".split()
assert len(paths) == len(slugs), paths
mapping = dict(zip(paths, slugs))
mapping['目录.md'] = 'contents'
groups = [dict(text='本体工程', items=[dict(text='全书总览',link='/ontology/'),dict(text='详细目录',link='/ontology/contents')])]
intro = """# 本体工程：从业务语义到可信智能系统

销售说有 12 位客户，财务却只数出 9 位。如果销售按签约公司统计，财务按集团结算，怎样让报表和 AI 助手都能解释这三个名额的差异？

广州启明致远的这本书从这样的业务分歧出发，用六篇 30 章讲解概念建模、知识图谱、推理校验与 Agent 的行动边界。

[从前言开始](./preface.md) · [按小节查阅](./contents.md) · [练习参考答案](./answers.md) · [实验环境](./experiments.md)

::: tip 阅读路线
- **第一次建模**　从[定义业务问题](./scope.md)到[画出对象和关系](./conceptual-model.md)，再补上[时间和状态](./time.md)。
- **验证模型**　用 [RDF](./rdf.md) 记录事实，用 [SPARQL](./sparql.md) 查询，再用[测试](./validation.md)找出遗漏。
- **开发 Agent**　先核对 [RAG 的证据](./rag.md)，再检查[行动授权](./actions.md)和[执行回执](./runtime.md)。
:::

"""
for section in toc.split('\n## ')[1:]:
    label = section.splitlines()[0].split('：')[0]
    group = dict(text=label, collapsed=False, items=[])
    groups.append(group)
    intro += '## '+label+'\n\n'
    for title,path in re.findall(r'^### \[(.*?)\]\((.*?\.md)\)',section,re.M):
        slug = mapping[path]
        group['items'].append(dict(text=title.replace('　',' · '), link='/ontology/'+slug))
        intro += f'- [{title}](./{slug}.md)\n'
    intro += '\n'
(docs/'.vitepress/ontology-sidebar.json').write_text(json.dumps(groups,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

# Each pair identifies the data block and the block after which the lab appears.
labs = {
    'rdf': [('copy', 1, 1), ('batches', 6, 7)],
    'owl': [('domain', 0, 0)],
    'sparql': [('inventory', 0, 1), ('receipts', 3, 4)],
    'validation': [('dates', 1, 1)],
}
examples = {}

def render(path, slug, raw, nav):
    def link(m):
        target, _, anchor = m[1].partition('#')
        if not target or target.startswith(('http:', 'https:', 'mailto:')):
            return m[0]
        import posixpath
        key = posixpath.normpath(posixpath.join('book',posixpath.dirname(path),target))
        if key[5:] in mapping and key.startswith('book/'):
            url = './'+mapping[key[5:]]+'.md'
        elif key.startswith('book/assets/'):
            dest = public/key[5:]
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes((root/key).read_bytes())
            url = '/ontology/'+key[5:]
        else:
            url = f'{repo}/blob/{rev}/{key}'
        return ']('+url+('#'+anchor if anchor else '')+')'
    heading, body = raw.split('\n',1)
    notes = {}
    def note(m):
        notes[m[1]] = m[2]
        return ''
    body = re.sub(r'^\[\^([^\]]+)\]: *(.*)$',note,body,flags=re.M)
    for i,(key,value) in enumerate(notes.items(),1):
        body = body.replace('[^'+key+']',f'<sup>[{i}](#note-{i})</sup>')
        body += ('\n\n## 注释与参考资料\n' if i==1 else '')+f'\n<span id="note-{i}">{i}.</span> {value}\n'
    body = re.sub(r'\]\(([^)\n]+)\)',link,body)
    def anchor(m):
        name = ''.join(c for c in m[2].lower() if c=='-' or unicodedata.category(c)[0] in 'LN' or c==' ')
        return m[0]+' {#'+name.replace(' ','-')+'}'
    body = re.sub(r'^(#{2,4}) (.+)$',anchor,body,flags=re.M)
    body = re.sub(r'^(!\[.*?\]\(.*?\))\\\n(图 .*)',r'\1\n\n*\2*',body,flags=re.M)
    if slug=='experiments':
        nav += f'\n\n::: tip 随书资料\n[下载 {pack}](/ontology/{pack})，解压后按下文核对版本。\n:::'
    if slug in labs:
        blocks = list(re.finditer(r'^```(turtle|trig|sparql)\n(.*?)^```', body, re.M | re.S))
        for key, source, end in reversed(labs[slug]):
            fmt, data = blocks[source].groups()
            assert fmt in ('turtle', 'trig')
            examples[key] = dict(format=fmt, data=data.strip())
            if source != end:
                assert blocks[end][1] == 'sparql'
                examples[key]['query'] = blocks[end][2].strip()
            pos = blocks[end].end()
            body = body[:pos] + f'\n\n<RdfLab example="{key}" />' + body[pos:]
    title = heading[2:].replace('　',' · ')
    (out/(slug+'.md')).write_text(f"""---
title: {json.dumps(title,ensure_ascii=False)}
pageClass: ontology-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-ontology.py 生成，来源 {rev} -->

# {title}

{nav}

{body.strip()}
""",encoding='utf8')

for i,path in enumerate(paths):
    links = ['[全书总览](./index.md)']
    if i: links.append(f'[上一篇](./{slugs[i-1]}.md)')
    if i+1<len(paths): links.append(f'[下一篇](./{slugs[i+1]}.md)')
    render(path,slugs[i],(book/path).read_text(encoding='utf8'),' · '.join(links))
render('目录.md','contents',toc.replace(toc.splitlines()[0],'# 本体工程 · 详细目录'),'[全书总览](./index.md)')
(out/'index.md').write_text(f'---\ntitle: 本体工程\npageClass: ontology-book\neditLink: false\n---\n\n<!-- 由 scripts/import-ontology.py 生成，来源 {rev} -->\n\n'+intro.rstrip()+'\n',encoding='utf8')

(docs/'.vitepress/theme/components/ontology-examples.json').write_text(
    json.dumps(examples, ensure_ascii=False, indent=2, sort_keys=True)+'\n', encoding='utf8')
