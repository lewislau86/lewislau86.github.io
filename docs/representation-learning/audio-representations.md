---
title: "第 25 章：音频表征：从波形到声音特征"
description: "理解采样率、窗、hop 和时频分辨率。"
pageClass: representation-learning-course
prev:
  text: 第 24 章 · 图表征：把关系编码进去
  link: /representation-learning/graph-representations
next:
  text: 第 26 章 · 多模态表征：连接不同的数据世界
  link: /representation-learning/multimodal-representations
---

# 第 25 章：音频表征：从波形到声音特征

[全书目录](./index.md#book-contents) · [上一章](./graph-representations.md) · [实验环境](./setup.md#modality-labs)

<a href="/representation-learning/notebooks/audio-representations.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/audio-representations.md) · <a href="/representation-learning/code/audio-representations.py" download>下载完整 .py</a>

::: tip 本章学习目标
- 理解采样率、窗、hop 和时频分辨率。
- 对比同一声音的波形、log-STFT 与学习向量。
- 识别人工时频处理已足够解决任务的情况。

**前置：** [第 4 章的评估协议](./evaluating-representations.md)，按需回看前面的核心方法。

**实践方式：** CPU 小实验，完整脚本含中文注释；notebook 由脚本生成并实际执行。依赖见[第五部分实验环境](./setup.md#modality-labs)。
:::

两段听起来相近的声音，逐采样点的差异可能很大：相位、音量与起始位置都能改变波形。先把声音分解成时间和频率，常比直接让小模型从波形里摸索更容易。本章用可控的扫频信号，把这个变化画出来。

<RepresentationLearningMap active="audio-representations" />

## 入门例子：先把声音想成快慢不同的振动

纯音在波形中周期性起伏，在时频图上表现为大致水平的能量带；上扫声的能量带随时间向高频移动。相位决定从周期的哪个位置开始，所以两段频率相同的声音也可能逐点不同。傅里叶变换用不同频率的振动去分解信号；含复数的公式可以第二遍再读。

8 kHz 表示每秒 8,000 个采样点，1,024 点持续 0.128 秒。窗长 128 点对应 16 ms，频率格间隔为 $8000/128=62.5$ Hz；实数信号的单边谱保留 $128/2+1=65$ 个频点。`center=False`、hop=32 时，完整窗口数为 $1+\lfloor(1024-128)/32\rfloor=29$。hop 对应 4 ms，不等于窗口长度。

先在 notebook 把 hop 改成 64，预测帧数变为 15 再核对；更大 hop 会减少观察的时间位置。幅度取平方得到功率、再取对数压缩动态范围；mel 还会重新汇总频率，本章使用的是 log-STFT。

## 1. 波形距离与听觉相似不是同一件事

单通道波形为 $x[n]$，采样率决定 $n$ 对应的时间。相位移动可以显著改变逐点距离，却保留频率结构。STFT 对局部窗口做傅里叶变换：

$$
X(k,m)=\sum_{n=0}^{N-1}x[n+mH]w[n]\exp(-2\pi i kn/N),\qquad
S(k,m)=\log(|X(k,m)|^2+\epsilon).
$$

窗长 $N$ 增大有利于频率分辨，却降低时间定位；hop $H$ 决定相邻帧间隔。取功率丢掉相位，再取对数改变动态范围。这里的 log-STFT 不是 mel 频谱；mel 还要应用一组感知频率滤波器。

| 层次 | 保留什么 | 会丢掉什么 |
| --- | --- | --- |
| 波形 | 相位与采样细节 | 没有自动获得频率不变性 |
| 时频图 | 局部能量与频率轨迹 | 功率表示丢失相位 |
| 池化时频特征 | 粗粒度频率随时间变化 | 精确的局部位置 |
| 学习向量 | 当前训练任务需要的差异 | 未受监督约束的声学信息 |

## 2. 从信号特征到声音语义

识别上扫与下扫需要频率变化，识别词语还涉及音素与上下文，识别环境声音又是另一种目标。wav2vec 2.0 等方法研究从大量语音中学习上下文特征，不能把本章三类合成声分类解释成理解语义。

工业流程还要确认采样率、声道混合、重采样、幅度约定、分段和静音规则。同一录音裁出的片段通常应分到同一集合；本实验每段独立生成，没有来源录音重叠。

## 3. 动手：先划分，再构造输入

独立生成 360／90／150 段训练、验证、测试，8 kHz、每段 1,024 点，约 128 ms。标签为上扫、下扫、低频恒音；起止频率、相位、音量与噪声均独立扰动。每类数量相等，模型只看信号，不读取生成器标签以外的潜变量。

<<< @/public/representation-learning/code/audio-representations.py#data

## 4. 编码器与对照怎样训练

Hann 窗 128、hop 32、center=False；频率间隔 62.5 Hz，得到 65×29 的单边谱，取前 32 个频点后形成 32×29 log-power，再平均池化为 16×8、128 维。学习组用 128→24→12 的 MLP，训练 250 步、batch 64、Adam 0.003，三初始化共享批次。能量、原始 1,024 点波形、128 维时频输入、12 维学习向量统一接受岭读出；维度与参数预算不同。

<<< @/public/representation-learning/code/audio-representations.py#model

<<< @/public/representation-learning/code/audio-representations.py#experiment

## 5. 先看表征前后，再看指标

![原始输入与处理后的特征，来自同一次真实脚本运行；具体面板说明见下文。](/representation-learning/figures/audio-representations-before-after.svg)

[打开前后对照原图](/representation-learning/figures/audio-representations-before-after.svg)

第一排展示同一段未见上扫声的原始波形与 log-power 时频图；横轴分别是采样时间与帧起始毫秒，时频图纵轴为 Hz。第二排对同一批测试声音画波形 PCA 与冻结编码器 PCA。相位使原始波形变化复杂，时频变换突出扫频轨迹，学习向量又针对三类标签压缩。

二维 PCA 的轴只在训练特征上拟合，各表征分别拟合。它展示部分高方差方向，不保留全部距离、标签信息或可读出能力；不同面板坐标不能直接比较。图中学习模型固定为初始化 11，结论使用三个初始化的实际指标。

<<< @/public/representation-learning/outputs/audio-representations.txt

![定量对照：条形为三初始化均值，误差线为最小到最大范围；确定性基线重复值相同。](/representation-learning/figures/audio-representations-experiment.svg)

测试准确率：能量 0.353333、原始波形岭读出 0.366667、log-STFT 与学习表征均为 1.000000。这个易分合成任务中，时频处理已提供足够信息，增加编码器没有指标收益。结果不代表真实语音或设备噪声下也能满分，也不能据此忽略音频预训练。

## 6. 接到真实任务时替换什么

换成工业音频时，先按说话者、设备、录音源或采集时间分组。将简单频谱基线与固定预训练编码器对齐在同一留出协议上，分开评价分类、片段定位或检索；检查截断、静音和采样率误配。

完整脚本的 `plotting` 区域包含绘图代码，下载 notebook 可交互查看。图与数值共享 JSON，不手填聚类形状或挑选好看的样本。修改数据或模型后重新运行，按同一协议比较。

::: warning 常见误区
本例不是语音识别，也没有使用预训练音频模型。log-STFT 与 mel 表征不同；功率图隐藏了相位，但仍需核对目标是否依赖这部分信息。
:::

## 本章结论

时频变换能直接暴露与目标相关的频率轨迹。当前任务中人工处理已足够，后续编码器没有额外准确率收益；声音语义需要更真实的任务与评估。

## 检查理解

1. 为什么相位扰动会让波形线性读出困难？

   <details><summary>参考答案</summary>

   相同频率在不同相位下逐点值不同，小线性模型不自动获得频率或相位不变性。

   </details>

2. center=False 是否保证整个模型因果？

   <details><summary>参考答案</summary>

   它只避免 STFT 在边界居中补齐。池化和后续模型仍可能读取完整片段，需按在线决策要求逐项审计。

   </details>

3. 时频基线满分意味着下一步做什么？

   <details><summary>参考答案</summary>

   先提高任务真实性、加入来源分组与真实噪声，而不是只增加网络层数或声称学习向量更优。

   </details>

## 参考资料

- [PyTorch 2.11 STFT 固定版本实现](https://github.com/pytorch/pytorch/blob/v2.11.0/torch/functional.py)：stft、窗与复数输出接口。
- [wav2vec 2.0](https://arxiv.org/abs/2005.11401)：自监督语音上下文表征，未在本章复现。

资料核对日期：2026-12-10。正文与实验独立编写；外部完整模型没有在本章复现。

继续阅读：[第 26 章：多模态表征：连接不同的数据世界 →](./multimodal-representations.md)。
