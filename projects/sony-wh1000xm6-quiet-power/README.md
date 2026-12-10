# 静是超能力 · Sony WH-1000XM6

<img src="poster.jpg" alt="《静是超能力》主视觉" width="420">

《静是超能力》是一支以 Sony WH-1000XM6 为唯一主角的 45 秒竖版 CG 概念广告。噪音被做成有重量的 3D 拟声字反派，砸向展台、砸塌城市。耳机展开折叠转轴，12 颗麦克风锁定每一个噪音，QN3 处理器在数据隧道里算出反相声波。随后零件沿耳罩轴线爆炸分解，再按拍点一件件锁回去，世界在一次真静音之后安静下来。

v2 全片由代码逐帧渲染。产品本身就是漫画材质，8 种画风（11 个变体）沿一条能量抛物线同屏混战，最高点在零件重组的那两秒。片中没有任何人物。悬浮、冲击波、零件自主飞行和画风切换均为艺术化演绎，卖点只采用公开可核实的规格。

[v2 成片](https://github.com/AJ-nb/3d-asset-archive/releases/download/sony-wh1000xm6-quiet-power-v1/XM6-Quiet-Power-v2.mp4) · [仅音效版](https://github.com/AJ-nb/3d-asset-archive/releases/download/sony-wh1000xm6-quiet-power-v1/XM6-Quiet-Power-v2-sfx-only.mp4) · [v2 制作工程](https://github.com/AJ-nb/3d-asset-archive/releases/download/sony-wh1000xm6-quiet-power-v1/XM6-v2-production.zip) · [逐文件浏览](FILES.md) · [制作说明](Production-notes.md) · [发布版本](https://github.com/AJ-nb/3d-asset-archive/releases/tag/sony-wh1000xm6-quiet-power-v1)

## 两个版本

| 版本 | 做法 | 规格 | 下载 |
| --- | --- | --- | --- |
| v2 多画风混战版 | Three.js 程序化建模与材质，Ammo.js 物理烘焙，Anime.js、Tween.js、rough.js 编排与手绘层，SuperCollider 原创配乐，Remotion 逐帧渲染，FFmpeg 封装 | 1080 × 1920，60 fps，45 秒，128 BPM | [成片](https://github.com/AJ-nb/3d-asset-archive/releases/download/sony-wh1000xm6-quiet-power-v1/XM6-Quiet-Power-v2.mp4) · [母版](https://github.com/AJ-nb/3d-asset-archive/releases/download/sony-wh1000xm6-quiet-power-v1/XM6-Quiet-Power-v2-master.mp4) · [工程](https://github.com/AJ-nb/3d-asset-archive/releases/download/sony-wh1000xm6-quiet-power-v1/XM6-v2-production.zip) |
| v1 静帧 + AI 视频版 | Gemini 同一对话连续出 13 张关键帧锁住产品，Veo 拍动态镜头，Python 逐帧合成网点、套印与装配 | 1080 × 1920，24 fps，37.7 秒 | [成片](https://github.com/AJ-nb/3d-asset-archive/releases/download/sony-wh1000xm6-quiet-power-v1/XM6-Quiet-Power-v1.mp4) · [上传版](https://github.com/AJ-nb/3d-asset-archive/releases/download/sony-wh1000xm6-quiet-power-v1/XM6-Quiet-Power-v1-upload.mp4) · [工程](https://github.com/AJ-nb/3d-asset-archive/releases/download/sony-wh1000xm6-quiet-power-v1/XM6-v1-production.zip) |

<img src="styles-grid.jpg" alt="九格画面：从真实 CG 到美漫、波普、像素、霓虹、数据隧道、碎玻璃和主视觉" width="420">

## 影片依据

| 段落 | 真实依据 | 演绎范围 |
| --- | --- | --- |
| 转轴展开 | 回归折叠设计的 MIM 金属转轴 | 按拍点逐级展开，每步配一声机械咔哒 |
| 麦克风锁定 | 12 颗麦克风，每侧 4 颗前馈、2 颗反馈 | 雷达扫描与锁定框为视觉演绎 |
| 数据隧道 | QN3 处理器，算力约为前代 7 倍 | 噪声波加反相波等于 0 对应主动降噪原理，隧道空间为演绎 |
| 爆炸分解 | 耳垫、前腔板、30 mm 碳纤维复合振膜驱动单元、驱动中框、主板、电池、外壳 | 零件沿耳罩轴线等距分离、无穿模，悬浮与火花为演绎 |
| 主视觉参数 | 降噪开启 30 小时续航，充电 3 分钟约听 3 小时，约 254 g | 原样呈现 |

卖点依据 Sony 官网规格页、Engadget 与爱范儿评测、iFixit 拆解报道整理，详见 [v1 总方案](docs/v1-总方案与优化提示词.md)。

## 目录

| 位置 | 内容 |
| --- | --- |
| [Production-notes.md](Production-notes.md) | v2 分幕表、画风库、节奏抛物线、音乐与版权、技术分工、合规与质检 |
| [source/v2-three-remotion/](source/v2-three-remotion/) | v2 全部源码与运行方法 |
| [source/v1-python-composite/](source/v1-python-composite/) | v1 合成、作曲与 Gemini 自动化脚本 |
| [docs/](docs/) | v1 总方案、优化后的提示词与分镜脚本 |
| [poster.jpg](poster.jpg) · [cover-3x4.jpg](cover-3x4.jpg) · [styles-grid.jpg](styles-grid.jpg) | 9:16 主视觉、3:4 封面、九格画风总览 |

## 声明

非官方概念广告，画面为艺术化演绎，与索尼官方无关。Sony 与 WH-1000XM6 是其权利人的商标。配乐与音效为原创代码合成。v1 的制作流程参考了 X 用户 369Serena 分享的「Gemini 生图 + Veo 生视频 + 代码合片」思路。

仓库不分发第三方字体与参考原文：Impact 与 Noto Sans SC 由 `make_fonts.mjs` 从本机字体生成。
