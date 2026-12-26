---
title: "第 1 章 · 后训练范式"
description: "把“查上个月的客户数”拆成三种训练样本。"
pageClass: post-training-book
outline: 2
---

# 第 1 章 · 后训练范式

[后训练](../index.md) · [全书目录](./index.md) · [下一篇](./policy.md)

::: tip 本章学习目标
把“查上个月的客户数”拆成三种训练样本。
:::

<PostTrainingMap />

## 训练前先认清手里的反馈

业务方写了一条正确的查询，给了你第一份示范。后来他们嫌写 SQL 太慢，只愿意在两条候选里选一条。再后来，团队搭好了测试库，可以让每条查询跑完再比结果。

第一份记录能直接指定下一步该写什么。第二份只说明甲比乙好，甲也可能有错。第三份允许模型提交从没人写过的解法，代价是你得保证测试库能暴露错误。读完本章，给每条样本写下是谁判断了好坏。

## 对照原书

<PostTrainingReader :page="33" />

<details><summary>按小节跳读中文原书</summary>

- [1.1 后训练是什么 · PDF 第 33 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=33)
- [1.2 预训练为何不够 · PDF 第 35 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=35)
- [1.3 简史 · PDF 第 37 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=37)
- [1.4 现代流水线的解剖 · PDF 第 39 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=39)
- [1.5 三种反馈来源 · PDF 第 41 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=41)
- [1.6 后训练的经济学 · PDF 第 42 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=42)
- [1.7 反复出现的主题 · PDF 第 43 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=43)
- [1.8 一个完整演算的微型例子 · PDF 第 44 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=44)
- [本章小结 · PDF 第 45 页](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=45)

</details>

::: warning 常见误区
只含一单一人的测试库，会让数订单和数人数得到同一结果。
:::

## 本章结论

反馈决定了训练能识别哪些错误。

## 检查理解

怎么造一个最小反例？

<details><summary>参考答案</summary>

让同一位客户在上月下两单。按订单计是 2，按客户去重计是 1。

</details>

## 参考资料

[原书中文 PDF · 第 1 章](https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf#page=33) · [对应章节源码](https://github.com/2218342221/llm-post-training-book/blob/aecf554f9f4ff3a71cc950fc862036bff5a2d980/zh/chapters/ch01_paradigm.tex)

[继续阅读 · 前缀改变了概率 →](./policy.md)
