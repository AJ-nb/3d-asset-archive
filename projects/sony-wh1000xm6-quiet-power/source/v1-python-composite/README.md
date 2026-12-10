# v1 合成脚本 · Gemini 关键帧 + Veo 镜头 + Python 逐帧合成

v1 的做法：Gemini 在同一个对话里连续出 13 张 9:16 关键帧锁住产品外形，Gemini 里的 Veo 只拍最需要真实运动的镜头，其余由 Python 逐帧合成（网点、套印错位、速度线、冲击帧、拟声字、标注线），配乐和音效也由代码生成。

这里只放脚本。关键帧、视频素材、零件抠图、音频分轨在发布版本的 `XM6-v1-production.zip` 里，解压后目录结构与脚本里的相对路径一致（脚本放在 `06_合成工程/` 下）。

| 文件 | 内容 |
| --- | --- |
| `timeline.py` | 全片唯一的时间表（24 fps），画面和声音都按它的帧号对齐 |
| `render.py` | 逐帧合成与封装，`--stills 100,400,600` 只渲几帧 |
| `fx.py` | 网点、套印错位、速度线、冲击帧、漫画字幕框、拟声字、标注线 |
| `assemble.py` | 爆炸图装配，零件图层见 `parts/parts.json` |
| `audio.py` | 代码作曲：配乐、鼓组、音效、噪音层与混音 |
| `cover.py`、`breakdown.py`、`qc.py` | 封面、小红书幕后拆解图、九宫格质检 |
| `gemini_scripts/` | 用浏览器自动化操作 Gemini 批量出图、出视频、出空背景。从 `06_合成工程/gemini_scripts` 目录运行，或用 `XM6_ROOT` 指定项目根目录 |

```
cd 06_合成工程
python audio.py
python render.py --out ../07_成片/新版本.mp4
python cover.py
```

`fx.py` 使用本机字体（思源宋体 Heavy、Noto Sans SC、Impact），路径写在文件开头。
