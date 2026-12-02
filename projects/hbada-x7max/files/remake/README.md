# 把工位切到主场

**黑白调 X7 Max 星轨白 · 截稿前夜**

终稿发错，客户退件，催办单涌进夜班控制室。操作者长按扶手 AI 键，在座椅上调整坐姿，拉开脚托，然后回到工作台亲手发送终稿。签收印章落下，纸张倒卷、工位退场，留下整椅。红色属于催件，青绿色属于接管与交付。

[放映室](index.html) · [亲手操作](X7-Night-Shift.html) · [镜头联系表](stills/story-contact.jpg) · [小幅动态预览](stills/motion-preview.webp)

| 成片 | 播放 | 拆分 |
| --- | --- | --- |
| 横版 · 24 秒 · 1920 × 1080 | [剧情版](film/wide.mp4) · [无叠加字卡版](film/wide-clean.mp4) | [中文字幕](design/wide.zh-CN.srt) · [配乐](sound/wide-music.wav) · [拟音](sound/wide-sfx.wav) |
| 竖版 · 12 秒 · 1080 × 1920 | [剧情版](film/tall.mp4) · [无叠加字卡版](film/tall-clean.mp4) | [中文字幕](design/tall.zh-CN.srt) · [配乐](sound/tall-music.wav) · [拟音](sound/tall-sfx.wav) |

两种画幅均为 24 fps，H.264、Rec.709、48 kHz 立体声 AAC。竖版重设相机、字卡与声音落点。无叠加字卡版保留了场景内电脑屏幕和纸张上的道具文字。完整音轨为 48 kHz、24 位立体声 PCM，两版混音均为 −16.00 LUFS。[声音交付说明](sound/声音交付.md) · [横版透明动效层](design/layers/wide-graphics.mkv) · [竖版透明动效层](design/layers/tall-graphics.mkv)

## 镜头与可操作动作

| 横版 | 竖版 | 戏剧动作与镜头 |
| --- | --- | --- |
| 0–3 秒 | 0–2 秒 | 进入红色夜班控制室。工作台计时，错误版本遭退回。印章落下，退件单从镜头前掠过。 |
| 3–6 秒 | 2–5 秒 | 指尖持续接触扶手 AI 键三秒，进度与声音一起落点。 |
| 6–10 秒 | 5–7.5 秒 | 光色转青。机位沿三段腰托移动，三个画面标记随模型投影，显示两翼与中央承托。 |
| 10–15 秒 | 7.5–10 秒 | 侧机位跟随戴手套的手。手指抓住脚托，双导轨先伸出，承托面随后绕铰链翻起。剪辑工作台另行弹出发送窗口。 |
| 15–19 秒 | 并入片尾 | 收件方签收。横版工位后退、退件回卷，镜头打开，给品牌留出空间。 |
| 19–24 秒 | 10–12 秒 | 展开状态下的整椅和型号。横版最后两秒留给产品与片名。 |

互动页可以直接按住椅上标记，提前松手或切离页面须重新计时，使用鼠标、触屏或键盘均可逐步调节。键盘用空格或回车长按，滑块用方向键调整，End 到达终点。脚托必须完成伸出才进入翻转步骤。最后的「发送终稿」由使用者独立触发。放映室提供章节跳转、横竖画幅和净版切换。解压后直接打开 HTML；播放时保留与页面同级的 film 和 stills 文件夹。

## 查看素材与验证

- [退件](stills/rejected.png) · [实际按键镜头](stills/hold.png) · [拉轨](stills/rail.png) · [回执](stills/receipt.png) · [整椅无字主视觉](stills/star-white.png)。
- 竖版片尾第 270 帧另渲染为 2160 × 3840 分层静帧。三层共用镜位和原点。地面投影在主光位置周围积分了 192 个样本，可调阴影浓度。[整椅透明 PNG](stills/hero-chair-rgba.png) · [地面投影](stills/hero-floor-shadow.png) · [产品蒙版](stills/hero-product-mask.png)。
- [带声音的横版预演](evidence/previsualization-wide.mp4)与[竖版预演](evidence/previsualization-tall.mp4)取自早期真实试镜，在低帧率样帧间过渡，记录纸张风暴、脚托手套及大章定稿前的剪辑和声音判断。正式版本逐帧重新绘制。
- [成片验收](verify/验收.md) · [逐帧按键和脚托接触检查](evidence/film-action-check.json) · [旧版与新版同帧比较](verify/previous-vs-remake.jpg) · [触屏与鼠标直抓部件](evidence/pointer-check.json) · [竖版封镜 48 帧整椅投影边距](plates/tall-hero-frame-bounds.json) · [关节、键盘与复位](evidence/interaction-check.json) · [放映室验收](evidence/cinema-check.json)。
- [交互模型检查室](../X7-Max.html) · [可编辑 GLB](../X7-Max.glb) · [商品照片轮廓比较](../compare.html) · [中立位 1,108 层截面包](../evidence/sections-svg-1mm.zip) · [单层尺寸索引](../evidence/section-index.csv)。

## 资料与使用边界

影片沿用上一版依据公开资料重建的星轨白 X7 Max。三分区腰托、智能追腰和手动脚托有公开型号页与指南支持。三秒长按参照型号指南；脚托动作、光色、拟音、手套、控制室、纸张和收发工作流按照剧情编排。真实按键字符、实机响应时间、内部传动与相对实物的毫米误差尚待实测。数字模型截面以 1 mm 为采样间距。本轮改动集中于导演、操作动作、交互、布光与声画。[中国型号页](https://www.heibaidiao.com/ProductRtgxy/info/180) · [X7 Max 快速使用指南](https://www.bilibili.com/video/BV1DttT65EzV/)

## 复现

源场景使用 Three.js。Windows 下准备 Node.js、Edge 或可执行的 Chromium，Python 3、Pillow、NumPy、FFmpeg 与 ffprobe。字体使用已安装的等线、Bahnschrift、Consolas 和微软雅黑。下表的命令从本文件所在目录运行。在上一级含 package-lock.json 的工程目录先执行 `npm ci`。

| 要重建的内容 | 命令 |
| --- | --- |
| 离线操作页 | `node experience/build.mjs` |
| 全部三维镜头和逐帧投影 | `node camera/capture.mjs movie wide tall` |
| 整椅透明图与地面投影 | `node tools/chair-passes.mjs`，然后运行 `python tools/check-passes.py` |
| 原创音乐、拟音和 WAV | `python sound/compose.py` |
| 图形、字幕、主版与净版 | `python design/master.py both` |
| 成片验收、联系表、动态预览及剧照 | `python verify/audit.py`，然后运行 `python tools/stills.py` |
| 逐帧验证手指接触、导轨行程与翻转顺序 | `node tools/check-film-actions.mjs` |
| 重开网页走完整流程 | `node tools/check-experience.mjs --film`、`node tools/check-pointers.mjs`、`node tools/check-screening.mjs` |

[最终拍摄的 JavaScript](camera/locked-film.js) 与横竖摄影清单中的 SHA-256 一致。可在 PowerShell 设定 `$env:X7_LOCKED_BUNDLE="1"` 后运行摄影命令，精确调用这份编译文件。常规构建使用可编辑源文件。相机、夜班控制室、手套与刚性模型分别保留源文件。[摄影](camera/scene.mjs) · [控制室](camera/deck.mjs) · [按键与抓握手型](camera/glove.mjs) · [衣袖与折肘](camera/operator.mjs) · [退件纸张与回卷运动](experience/paperstorm.mjs) · [字卡](design/graphics.py) · [机构](../rig.mjs) · [声音](sound/compose.py)
