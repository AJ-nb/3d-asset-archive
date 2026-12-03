# 把海铺到墙边 · The Last Fold

一支关于 DJI ROMO P2 水箱版的独立产品 CG 故事片。女儿想把一艘纸船放到整张海图的尽头。母亲已经铺开了几乎整本手印折页，最后一折却要落在柜脚旁的一摊茶上。

[GitHub 影片与工程下载](https://github.com/AJ-nb/3d-asset-archive/releases/tag/dji-romo-p2-last-fold-v1)　·　[完整制作工程 ZIP](https://github.com/AJ-nb/3d-asset-archive/releases/download/dji-romo-p2-last-fold-v1/The-Last-Fold-production.zip)

**[打开本地放映页](review/index.html)**　·　[48 秒横版](master/The-Last-Fold-wide.mp4)　·　[48 秒竖版](master/The-Last-Fold-vertical.mp4)　·　[电影海报](master/film-poster.jpg)

## 成片

[![《把海铺到墙边》电影海报，橙色纸船驶过靛青折页](master/film-poster.jpg)](https://github.com/AJ-nb/3d-asset-archive/releases/download/dji-romo-p2-last-fold-v1/The-Last-Fold-wide.mp4)

| 用途 | 横版 1920 × 1080 | 竖版 1080 × 1920 |
| --- | --- | --- |
| 48 秒故事片，中文字幕 | [观看](master/The-Last-Fold-wide.mp4) | [观看](master/The-Last-Fold-vertical.mp4) |
| 48 秒无字母版，保留完整混音 | [下载](master/The-Last-Fold-wide-clean.mp4) | [下载](master/The-Last-Fold-vertical-clean.mp4) |
| 15 秒贴边清洁短版 | [观看](master/Edge-cleaning-15s-wide.mp4) | [观看](master/Edge-cleaning-15s-vertical.mp4) |
| 产品片尾定帧 | [横构图](master/poster-wide.jpg) | [竖构图](master/poster-vertical.jpg) |

所有视频为 24 fps、Rec.709、H.264 与 AAC。长片每版 1152 帧，短版每版 360 帧。[可编辑中文字幕](edit/The-Last-Fold.zh-CN.srt)与无字长片共用同一时间轴。竖版单独调整了产品相机、折纸海峡机位、人物取景、光学字幕与手机混音。

## 叙事与摄影

| 片段 | 现实和纸上的行动 | 观看重点 |
| --- | --- | --- |
| 00–10 秒 | 女儿举起船，母亲铺纸。茶渍挡住最后一折，母亲短按启动键。 | 室内低机位建立地面、柜脚与纸边的关系；从沾湿风险切到按键的实体行程。 |
| 10–21 秒 | 按键声打开折页内的海峡。橙船跟随一根铜线前行，浮标依次亮起。 | 产品前感知窗连接船的视线。岸壁是手印纸卷，刻线随船尾向外推开。 |
| 21–31 秒 | 母亲将最后一角抬高，给机器人让出沿柜通道。纸船抵达断线处，第一次停下。 | 抬页的三角形接上折起的纸崖。底部特写显露右拖盘与支承臂，观众能看清它如何摆出。 |
| 31–40 秒 | 拖布沿柜脚擦过，一道弧线从地面延伸到纸面。障壁沿折痕放平，航道重新接通。 | 35 秒附近的重叠转场让产品与纸船同处一帧。船穿过折痕，镜头回转至侧面。 |
| 40–48 秒 | 女儿把橙船放下，母亲抚平海面。最后一折终于铺到了墙边。 | 船的方向与落点跨越两种材质。末镜让主机、水箱基站、橙船和折页共享同一地面。 |

核心利益是给贴近家具边缘的地面腾出干净空间。纸海航标、铜线和折叠墙是女儿对这件事的想象。产品特写使用机械 CG，人物与居室为生成式影像。片中茶渍的大小、擦除速度和色泽服务于叙事，未据此测量去渍率或实际作业耗时。

## 产品依据与可编辑素材

- 大陆水箱版采用透明主机和透明基站。产品镜头采用同一版 Blender 装配，启动与回站键、前感知窗和拖盘在不同画幅中共用几何。[大疆商城产品资料](https://store.dji.com/cn/product/dji-romo-p-2-water-tank-version?set_region=CN) · [机型说明书](https://manuals.romo.tech/b837a7b0f0e74b71a2a5d2b994507c0e/romo-2/UM/ROMO_P2_A2_UM_zh-cn.pdf)
- 片中标出的 123° 来自大疆公布的机械臂最大外摆角。按键压入量等未公开尺寸按微距摄影需要估计。四份 Blender 场景保留机构、摄影机、灯光与所需图像。[本片产品工程](product/README.md) · [V3 装配与外观核对资料](https://github.com/AJ-nb/3d-asset-archive/releases/tag/dji-romo-p2-water-tank-v3)
- 四个虚拟镜头共享一艘纸船、一条航线和同一片折纸河谷。手工指定的三维折面、纸卷、铰接岸壁与二维印刷排线在还原同一张纸时采用同一空间尺度。[虚拟布景与重建说明](virtual/README.md)
- 四张人物底板、[底板创作设定](human/prompts.json)、逐镜动态素材及锁定的运动源随工程交付。人物主镜头采用局部光流将低分辨率生成运动带回原尺寸底板。[人物成片素材](human/motion/) · [运动源](human/motion-source/)

## 声音

按键发出短促的落点，纸擦与航道里的音色共享 D–A–G 三音动机。纸船受阻时抽掉节奏，让拖盘伸出的机械声引出合流段。人物的对话写在画面里。配乐、纸与布料、机器、空间四轨均为原创合成；机器拟音经过艺术处理。

[立体声总混](audio/mix.wav) · [手机总混](audio/mix-mobile.wav) · [配乐](audio/music.wav) · [纸与布料](audio/paper.wav) · [机械](audio/machine.wav) · [空间](audio/spaces.wav) · [声画提示表](audio/cues.csv)

## 分镜、检查与复现

- [横版带声动态分镜](proof/Animatic-wide.mp4)与[竖版动态分镜](proof/Animatic-vertical.mp4)保留母亲、产品及纸船三者的完整节拍。[十三镜关键帧](proof/keyframes-wide.jpg) · [纸海风格帧](virtual/style-wide.jpg)
- [五秒带声转场测试](proof/transition-test.mp4)与[六帧拆解](proof/transition-strip.jpg)覆盖拖布靠边、纸面铺开及纸船恢复前进。最终的手指接触、纸船侧影、字幕明度与竖版构图以成片为准。
- 已编码视频的[横版技术记录](proof/encoded-wide.json)与[竖版技术记录](proof/encoded-vertical.json)包含时长、帧数、全段解码、声轨与真峰值。[最终横版联系表](proof/final-wide.jpg) · [最终竖版联系表](proof/final-vertical.jpg)
- 完整项目解压后打开 `review/index.html` 可切换版本、播放及下载。需要本地 HTTP 时，在项目根目录运行 `python -m http.server 8000`，再打开 `http://localhost:8000/review/`。
- 剪辑软件可通过[剪辑交换说明](edit/INTERCHANGE.md)接手工程。[横版 OTIO](edit/The-Last-Fold-wide.otio)和[竖版 OTIO](edit/The-Last-Fold-vertical.otio)各包含 13 段原始画面、4 条同步声轨与 7 个转场区间，目录内也附 CMX 3600 EDL。

重剪使用 Python 3、OpenCV、NumPy、Pillow 和编入 libx264、libass 的 FFmpeg。片内中文排版使用宋体与微软雅黑，品牌文字使用 Arial。剪辑位置在 `build/timeline.py`，相机重构图、转场、片内文字在 `build/editor.py`，短版取段与成片检查在 `build/delivery.py`。在项目根目录运行以下命令。

```powershell
foreach ($layout in @('wide','vertical')) {
    python build/editor.py --phase final --layout $layout
    python build/delivery.py final $layout
}
python build/key_art.py
```

独立创作，品牌与产品名称归其权利人所有。

