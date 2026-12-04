# 黑白调 X7 Max 星轨白 · 把工位切到主场

同款产品另有 36 秒概念广告《支撑轴》，含横版、净片、15 秒竖版及独立可编辑工程。[进入《支撑轴》](dimension/)

一支以截稿前夜为背景的 Three.js 产品广告。退件单涌入控制室，镜头跟着操作者长按扶手键、拉出双导轨、翻起脚托，最后回到工作台发送终稿。

![退件、操作与签收镜头的动态预览](files/remake/stills/motion-preview.webp)

[完整工程 ZIP（296.2 MB）](https://github.com/AJ-nb/3d-asset-archive/releases/download/hbada-x7max-night-shift-v1/X7-Night-Shift.zip) · [可编辑模型 GLB](https://github.com/AJ-nb/3d-asset-archive/raw/refs/heads/main/projects/hbada-x7max/files/X7-Max.glb) · [逐文件浏览](FILES.md) · [制作与复现说明](files/remake/README.md)

| 画幅 | 剧情版 | 无叠加字卡版 |
| --- | --- | --- |
| 横版 · 24 秒 · 1920 × 1080 | [下载 MP4](https://github.com/AJ-nb/3d-asset-archive/releases/download/hbada-x7max-night-shift-v1/X7-Night-Shift-wide.mp4) | [下载 MP4](https://github.com/AJ-nb/3d-asset-archive/raw/refs/heads/main/projects/hbada-x7max/files/remake/film/wide-clean.mp4) |
| 竖版 · 12 秒 · 1080 × 1920 | [下载 MP4](https://github.com/AJ-nb/3d-asset-archive/releases/download/hbada-x7max-night-shift-v1/X7-Night-Shift-tall.mp4) | [下载 MP4](https://github.com/AJ-nb/3d-asset-archive/raw/refs/heads/main/projects/hbada-x7max/files/remake/film/tall-clean.mp4) |

## 观看与操作

下载并解压完整工程，打开根目录的 `index.html` 进入放映室，可切换横竖版、净版或按章节跳转。打开 `remake/X7-Night-Shift.html` 进入三维互动版，使用鼠标、触屏或键盘完成长按、伸出和翻起脚托等操作。工程保留镜头、灯光、材质、声音分轨和透明动效层。

[六格分镜](files/remake/stills/story-contact.jpg) · [摄影设置](files/remake/camera/scene.mjs) · [声音分轨](files/remake/sound/) · [透明动效层](files/remake/design/layers/) · [镜头和声音验收](files/remake/verify/验收.md)

## 建模依据与截面

此项目根据公开资料重建，模型基准姿态为直立、脚托收起。在这个姿态下，沿高度每隔 1 mm 采样，共 1,108 个水平截面。切片记录数字几何，实物轮廓误差与装配公差未知。导轨运动、剧情灯光和退件纸张的动画均可在源工程中查看。

[公开资料索引](files/reference_manifest.json) · [截面尺寸表](files/evidence/section-index.csv) · [截面 SVG 包](files/evidence/sections-svg-1mm.zip?raw=1) · [影片动作核验](files/remake/evidence/film-action-check.json)

对照图中的第三方商品照片用于说明建模依据，原始页面列在资料索引中。工程包未附这些照片的再授权文件。

完整 ZIP 的 SHA-256 是 `8b4e292459cc83d0f5fff3151b598465d04bfe730b507973bbd2130313fddecc`。[包内文件校验清单](files/SHA256SUMS.txt)
