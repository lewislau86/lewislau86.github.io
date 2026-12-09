#!/usr/bin/env python3
"""Generate the sidebar and planned outlines. Never overwrite authored chapters."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "docs/.vitepress"
COURSE = ROOT / "docs/representation-learning"
MARKER = "<!-- generated:representation-learning-plan -->"


def load_course():
    data = json.loads((CONFIG / "representation-learning-course.json").read_text())
    lessons = []
    for part in data["parts"]:
        for chapter in part["chapters"]:
            lessons.append({**chapter, "part": part, "number": len(lessons) + 1})
    slugs = {lesson["slug"] for lesson in lessons}
    if len(slugs) != len(lessons):
        raise ValueError("Duplicate chapter slug")
    for lesson in lessons:
        if lesson["status"] not in {"planned", "written"}:
            raise ValueError(f"Invalid status: {lesson['slug']}")
        if any(slug not in slugs for slug in lesson["prerequisites"]):
            raise ValueError(f"Unknown prerequisite: {lesson['slug']}")
    return data, lessons


def planned_page(lesson, lookup):
    title = f"第 {lesson['number']} 章：{lesson['title']}"
    topics = "\n".join(f"- {topic}。" for topic in lesson["topics"])
    prerequisites = "、".join(
        f"[第 {lookup[slug]['number']} 章 · {lookup[slug]['title']}](./{slug}.md)"
        for slug in lesson["prerequisites"]
    ) or "从[阅读指南](./reading-guide.md)开始，按需补充张量与线性代数基础。"
    part = lesson["part"]
    return f'''---
title: "{title}"
description: "{lesson['question']}"
pageClass: representation-learning-course
status: planned
search: false
prev: false
next: false
---

{MARKER}

# {title}

[全书目录](./index.md#book-contents) · [阅读指南](./reading-guide.md) · [实验约定](./experiment-protocol.md)

::: info 本章状态：规划中
当前页面是写作提纲。正文、PyTorch 脚本与 notebook 尚未完成，下面的实验尚未执行。
:::

::: tip 本章学习目标（计划）
{topics}

**建议前置：** {prerequisites}
:::

<RepresentationLearningMap active="{lesson['slug']}" />

## 本章要回答的问题

{lesson['question']}

本章属于**{part['label']} · {part['name']}**。{part['description']}

## 动手实验设计（待实现）

{lesson['experiment']}

实现时按[统一实验约定](./experiment-protocol.md)记录数据、环境、对照和指标；只有完成独立运行与输出核对后，才把实验标为已验证。

## 完成本章的检查点

- 能独立解释本章的问题、输入、表征和目标任务。
- 能运行完整脚本，核对正文引用的结果与实际输出。
- 能说明实验支持什么结论，以及哪些条件尚未验证。

本章成文时将补齐常见误区、本章结论、带折叠答案的自测与逐项原始参考资料。

[返回全书目录，选择已成文内容 →](./index.md#book-contents)
'''


def sidebar(data):
    result = [{"text": data["title"], "items": [
        {"text": "全书目录", "link": "/representation-learning/"},
        {"text": "阅读指南", "link": "/representation-learning/reading-guide"},
        {"text": "实验约定", "link": "/representation-learning/experiment-protocol"},
        {"text": "参考资料与来源", "link": "/representation-learning/references"},
        {"text": "实验环境与代码下载", "link": "/representation-learning/setup"},
    ]}]
    number = 0
    planned = []
    for part in data["parts"]:
        ready_items, planned_items = [], []
        for chapter in part["chapters"]:
            number += 1
            item = {"text": f"第 {number} 章 · {chapter['title']}",
                    "link": f"/representation-learning/{chapter['slug']}"}
            (ready_items if chapter["status"] == "written" else planned_items).append(item)
        if ready_items:
            result.append({"text": f"{part['label']} · {part['name']}",
                           "collapsed": False, "items": ready_items})
        if planned_items:
            planned.append({"text": f"{part['label']} · {part['name']}",
                            "collapsed": False, "items": planned_items})
    if planned:
        result.append({"text": "规划中（尚未成文）", "collapsed": True, "items": planned})
    return json.dumps(result, ensure_ascii=False, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data, lessons = load_course()
    lookup = {lesson["slug"]: lesson for lesson in lessons}
    outputs = {CONFIG / "representation-learning-sidebar.json": sidebar(data)}
    for lesson in lessons:
        path = COURSE / f"{lesson['slug']}.md"
        if lesson["status"] == "written":
            if not path.is_file() or MARKER in path.read_text():
                raise ValueError(f"Written chapter must have authored body: {path}")
            continue
        if path.exists() and MARKER not in path.read_text():
            raise ValueError(f"Refusing to replace an authored chapter: {path}")
        outputs[path] = planned_page(lesson, lookup)
    stale = []
    for path, content in outputs.items():
        if path.exists() and path.read_text() == content:
            continue
        stale.append(str(path.relative_to(ROOT)))
        if not args.check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    if args.check and stale:
        raise SystemExit("Outdated course files:\n" + "\n".join(stale))
    written = sum(lesson["status"] == "written" for lesson in lessons)
    print(f"Course: {len(lessons)} chapters; {written} written; {len(lessons) - written} planned")
    print(f"{'Checked' if args.check else 'Updated'} {len(outputs)} generated files")


if __name__ == "__main__":
    main()
