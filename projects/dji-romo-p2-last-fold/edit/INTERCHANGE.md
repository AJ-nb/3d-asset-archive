# 《把海铺到墙边》剪辑工程交换

横版用 `The-Last-Fold-wide.edl` 或 `The-Last-Fold-wide.otio`，竖版用文件名带 `vertical` 的对应文件。建立 24.000 fps 非丢帧序列，横版为 1920 × 1080，竖版为 1080 × 1920，方形像素。记录起点与素材起点均为 `00:00:00:00`，最后一帧为 `00:00:47:23`，排他出点为 `00:00:48:00`，共 1152 帧。每版包含 13 个镜段、13 个记录入点及 12 处镜间边界。

CMX 3600 EDL 的 V 轨保留原始镜头、源入出点、记录入出点、短卷名、文件名和相对路径。OTIO 工程另含四条对齐的立体声音轨和七个带持续时间的转场标记。路径均以本 `edit/` 目录为基准。解压并保留 `human/motion/`、`product/`、`virtual/` 和 `audio/` 的目录关系；需要重连时，先用“文件名”匹配媒体池，再查 EDL 的 `FROM FILE` 注释。[OpenTimelineIO CMX 3600 适配器说明](https://github.com/OpenTimelineIO/otio-cmx3600-adapter)

## 画面与音轨

13 镜顺序为 H1、H2、P1、V1、P2、V2、H3、V3、P3、P4、V4、H4、P5。H 为人物镜头，P 为产品镜头，V 为纸海镜头。四个人物源片沿用生成后的 3∶2 画面；横竖行进式取景和竖版 V4 的尾段推进由 `../build/editor.py` 的 `Source` 重建。EDL / OTIO 导入的素材给剪辑师保留原始可视范围。需要复现正式取景时，用无字幕母版同时间段作为已合成画面，或运行原合成脚本。中文字幕读 `The-Last-Fold.zh-CN.srt`，需要复现创作版字级、位置和渐变时使用同画幅 ASS 或已配字的母版。

四条源分轨均为 48 kHz、24 bit、双声道，每声道 2,304,000 个采样。四轨首样对齐序列零帧，均于 `00:00:48:00` 前结束。

| 立体声音轨 | 相对路径 | 内容 |
| --- | --- | --- |
| A1 | `../audio/music.wav` | 原创主题、和声与节奏 |
| A2 | `../audio/paper.wav` | 折页、纸船与印刷触感 |
| A3 | `../audio/machine.wav` | 启动、运动与机器反馈拟音 |
| A4 | `../audio/spaces.wav` | 环境底与空间衔接 |

制作记录给出四分轨按原振幅相加与横版 `../audio/mix.wav` 的最大差为 0 个 PCM 码值。竖版正式混音使用 `../audio/mix-mobile.wav`，另有高通、低架、声场宽度和增益处理。要沿用它的混音时将四分轨静音并使用该立体声文件；要从分轨重新混合时按 `../build/mobile_sound.py` 复建母线处理。

## 七处原创转场

每个标记都是记录时间线上的半开区间，结束帧属于后续正常画面。两份交换文件均保留原镜头入点。合成程序会在标记区间内重采样相邻镜头的首尾帧，并沿二维场掩模过渡。源片恰好覆盖对应镜段。锁定画面可从 `../master/The-Last-Fold-wide-clean.mp4` 或 `../master/The-Last-Fold-vertical-clean.mp4` 的相同时间范围取出，覆盖在 V1 之上。若需改动墨线、纸纹或扫掠轨迹，使用 `../build/editor.py` 的 `Portal` 和 `source_sample`。

| 记录入点 | 记录出点（排他） | 原创转场 |
| --- | --- | --- |
| 00:00:09:18 | 00:00:10:11 | 光圈穿入折页 · aperture |
| 00:00:13:20 | 00:00:14:06 | 狭缝展开 · slit |
| 00:00:16:20 | 00:00:17:08 | 铜版刻线 · engrave |
| 00:00:23:19 | 00:00:24:09 | 纸折 · fold |
| 00:00:27:20 | 00:00:28:05 | 扇形轨迹 · fan |
| 00:00:34:08 | 00:00:35:22 | 岸线接通 · shore |
| 00:00:39:14 | 00:00:40:12 | 船形匹配 · boat |

## 程序读回

本机以 OpenTimelineIO 0.18.1 和 CMX 3600 适配器 1.0.0 重新导入两份 EDL 和两份 OTIO，并用 ffprobe 核对源视频帧数、起始时间及分轨声道、采样率和长度。结果在 `exchange-check.json`。此次验收使用原生解析库，未在 Premiere Pro 或 DaVinci Resolve 界面内验收。

```console
python -m pip install opentimelineio==0.18.1 otio-cmx3600-adapter==1.0.0
python exchange.py
```
