"""核对后训练专栏。可选 --pdf <2026 年 7 月中文版 PDF>，用 pdftotext 核对分节页码。"""
import argparse
import json
import re
import subprocess
import unicodedata
from pathlib import Path
from zipfile import ZipFile

DOCS = Path(__file__).resolve().parents[1] / 'docs'
ROOT = DOCS / 'post-training'
PUBLIC = DOCS / 'public/post-training'
PDF_LINK = 'https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page='


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def heading_found(title, text):
    """上游部分 PDF 书签偏离正文。按小节号和标题开头匹配，忽略换行和数学字形。"""
    def normalized(value):
        value = unicodedata.normalize('NFKC', value).lower().replace('χ 2', 'chi-squared')
        return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', value)

    marker = title.split()[0]
    for line in text.splitlines():
        if marker == title and line.strip() == title:
            return True
        if line.split()[:1] == [marker] and normalized(line).startswith(normalized(title)[:8]):
            return True
    return False


def check_reader(file, text, pages):
    match = re.search(r'<PostTrainingReader :page="(\d+)" />', text)
    require(match, f'{file} 缺少原书入口')
    start = int(match[1])
    sections = re.findall(r'^- \[(.*?) · PDF 第 (\d+) 页\]\((.*?)\)$', text, re.M)
    require(sections, f'{file} 缺少分节索引')
    require(text.count(PDF_LINK) == len(sections) + 1 and
            f']({PDF_LINK}{start})' in text.split('## 参考资料')[-1], f'{file} 原书页码不一致')
    previous = start
    for title, number, url in sections:
        require(url == PDF_LINK + number and int(number) >= previous, f'{file} 链接异常 {title}')
        previous = int(number)
        if pages:
            require(previous <= len(pages) and heading_found(title.strip(), pages[previous-1]),
                    f'{file} PDF 第 {number} 页未找到 {title}')
    return len(sections)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf', type=Path)
    args = parser.parse_args()
    pages = None
    if args.pdf:
        pages = subprocess.check_output(['pdftotext', '-layout', str(args.pdf.resolve()), '-'],
                                        encoding='utf-8').split('\f')
    total = 0
    for book, count in [('datawhale', 9), ('rlhf', 19), ('alignment', 30)]:
        sidebar = DOCS / f'.vitepress/post-training-{book}-sidebar.json'
        groups = json.loads(sidebar.read_text())
        links = [item['link'] for group in groups[1:] for item in group['items']]
        folder = ROOT / book
        expected = {f'/post-training/{book}/{p.stem}' for p in folder.glob('*.md') if p.stem != 'index'}
        require(len(links) == count and set(links) == expected, f'{book} 侧栏与章节不符')
        slugs = [link.split('/')[-1] for link in links]
        toc = re.findall(r'^- \[.*?\]\(\./([a-z-]+)\.md\)', (folder / 'index.md').read_text(), re.M)
        require(toc == slugs, f'{book} 首页顺序与侧栏不符')
        for i, slug in enumerate(slugs):
            file = folder / f'{slug}.md'
            text = file.read_text()
            for part in ['::: tip 本章学习目标', '<PostTrainingMap />', '::: warning 常见误区',
                         '## 本章结论', '## 检查理解', '<details><summary>参考答案</summary>\n\n', '## 参考资料']:
                require(part in text, f'{file} 缺少 {part}')
            if i:
                require(f'[上一篇](./{slugs[i-1]}.md)' in text, f'{file} 上一篇错误')
            if i + 1 < count:
                require(f'[下一篇](./{slugs[i+1]}.md)' in text, f'{file} 下一篇错误')
            if book == 'alignment':
                total += check_reader(file, text, pages)
            for target in re.findall(r'href="#(ref-\d+)"', text):
                require(text.count(f'id="{target}"') == 1, f'{file} 文献引用错误 {target}')
        print(f'{book} · {count} 篇')
    for slug in ['sft', 'sft-english', 'dpo', 'grpo']:
        nb = (PUBLIC / f'notebooks/{slug}.ipynb').read_bytes()
        preview = (ROOT / f'notebooks/{slug}.md').read_text()
        require(f'/post-training/notebooks/{slug}.ipynb" download' in preview, f'{slug} 下载链接错误')
        with ZipFile(PUBLIC / f'labs/{slug}.zip') as archive:
            notebooks = [n for n in archive.namelist() if n.endswith('.ipynb')]
            require(archive.testzip() is None and len(notebooks) == 1 and archive.read(notebooks[0]) == nb,
                    f'{slug} 配套包与 Notebook 不一致')
    print(f'4 份 Notebook 与学习包一致。{total} 个分节链接。' +
          ('已核对 PDF 正文标题。' if pages else '未提供 PDF，仅检查链接。'))


if __name__ == '__main__':
    main()
