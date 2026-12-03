# DJI ROMO P2 水箱版 · 外观重建与产品 CG

中国大陆水箱版，主机 CRR2P，基站 CRB2P。这个独立作品从主机透明盖下的不对称布局和基站拱形回仓口重新建模。下面的产品图、广告、可编辑场景及动作均来自同一套 V2 几何。

![V2 主机与水箱基站](stills/11-Campaign.png)

**查看造型**　[主机六面图](qa/CRR2P-elevations.jpg) · [基站六面图](qa/CRB2P-elevations.jpg) · [V1 与 V2 的同机位对照](qa/revision/v1-v2-neutral.jpg) · [逐点复核](qa/投影复核.md)

**看广告**　[横版 18 秒](deliverables/ROMO-P2-wide.mp4) · [原生竖版 18 秒](deliverables/ROMO-P2-vertical.mp4) · [贴边功能短版 6 秒](deliverables/ROMO-P2-feature-6s.mp4) · [动态分镜与声音](previs/animatic.mp4)

**打开模型**　[Blender 装配母版](model/ROMO-P2-V2.blend) · [可编辑检修动作](model/ROMO-P2-V2-Service.blend) · [带动画的 GLB](model/ROMO-P2-V2-Service.glb) · [发行下载](https://github.com/AJ-nb/3d-asset-archive/releases/tag/dji-romo-p2-water-tank-v2)

## 外观修订

| 部位 | 模型中可以检查的结构 |
| --- | --- |
| 主机前部 | 白色马蹄形保险杠包覆前半圈。深灰凹座内嵌黑色感知窗，双目光学件位于窗后。 |
| 主机顶面 | 偏心按键、带真实开孔的横向金属罩、纵向褶式滤芯、带斜纹的小盖及不对称风道分别建件。 |
| 主机底盘 | 前万向轮由浅色轮罩包住黑色胎面，两侧弧形检修盖避开感知窗口。橙色与深灰色半滚刷同轴安装，双驱动轮和双拖布分居刷仓两侧与后方。 |
| 基站正面 | 透明前舱盖绕下缘转动。清洁液瓶可以移出，露出灰色插槽。下仓的弧边、黑色感知区、弹片和洗盘有各自的空间位置。 |
| 基站侧后 | 两个水箱后缘的 D 形轮廓随各自箱盖移动。水箱、检修舱与底座板分件。装瓶与拆瓶状态分别对应使用场景和商城包装清单正视图。 |

厂方标称主机外包尺寸为 **351 × 351 × 98 mm**，水箱版基站为 **425 × 453 × 440 mm**。在 Blender 中 1 单位为 1 米，界面显示毫米。主机朝 −Y，Z 向上。动作和可拆件可超出静止机壳包络。[国行技术规格](https://www.romo.tech/cn/romo-2/specs?set_region=CN) · [大陆商城同款](https://store.dji.com/cn/product/dji-romo-p-2-water-tank-version?set_region=CN)

配套调研表收录 96 项参数，逐项保留单位、适用条件、出处和置信度。例如，官方给出的单片拖布为 133 × 133 × 9.5 mm，模型沿用了 133 mm 的布盘直径。尘盒滤网的 128.5 × 57.8 × 25.4 mm 指可替换配件的外包尺寸，罩下能看到的褶纸和支架只是其中一部分。[96 项参数表](research/parameters.csv) · [官方耗材规格](https://store.dji.com/cn/product/romo-2-series-cleaning-accessory-kit?set_region=CN)

在官方俯视、正视两个投影中，能辨认的预选特征从 V1 的 16/22 增至 V2 的 22/22。对于两代均能定位的相同特征，主机 7 点的偏差中位数从投影宽度的 8.55% 降到 0.30%，基站 9 点从 3.60% 降到 1.17%。主机边刷姿态及后部拖布外缘仍与官方俯视图有差异。照片也无法唯一确定透明壳折射率、遮挡后的深度、隐藏卡扣和制造公差。[逐点数据与方法](qa/投影复核.md) · [官方图索引](qa/reference_manifest.json)

## 镜头与交付

银灰色棚景用侧向高光交代透明罩的边界。七个镜头依次展示罩下结构、前向感知窗、底部拖布外摆、沿柜边擦拭、水箱基站、回仓和双机落版。擦拭示意按模型中右拖布的位置计算地面颜色变化。123° 来自厂方公布的拖布机械臂最大外摆角。镜头中的运动速度、柜体和污迹均为演示设定。[官方产品页](https://www.romo.tech/cn/romo-p2?set_region=CN)

| 交付 | 打开 |
| --- | --- |
| 摄影与灯光 | [主视觉场景](model/ROMO-P2-V2-Key-Visual.blend) · [全部静帧](stills/) · [透明底组合图](stills/10-Cutout.png) · [线性多层 OpenEXR](https://github.com/AJ-nb/3d-asset-archive/releases/download/dji-romo-p2-water-tank-v2/11-Campaign.exr) |
| 原生动画机位 | [横版场景](film/ROMO-P2-V2-wide.blend) · [竖版场景](film/ROMO-P2-V2-vertical.blend) |
| 无字幕画面与混音 | [横版](deliverables/ROMO-P2-wide-clean.mp4) · [竖版](deliverables/ROMO-P2-vertical-clean.mp4) |
| 原创声音 | [音乐](audio/music.wav) · [机械拟音](audio/foley.wav) · [环境声](audio/ambience.wav) · [混音](audio/mix.wav)，均为 48 kHz 双声道；编辑字幕在 [edit](edit/) |
| 图像复核 | [11 张静帧联系表](qa/stills-contact.jpg) · [静帧和 EXR 通道](qa/stills-review.json) · [横竖版镜头联系表](qa/film-contact.jpg) · [成片检查](qa/film-review.json) |
| 结构复核 | [底盘及基站其他视向](qa/其他视向复核.md) · [87 个关键网格](qa/structural-mesh.json) · [刚性动画 GLB 回导](qa/service-roundtrip.json) · [回仓路径检查](qa/docking-path.json) · [片尾姿态连续性](qa/docking-continuity.json) |

回仓镜头覆盖 80 帧。在模型采样面与接触路径上，驱动轮和万向轮相对支撑面的最大垂直偏差分别为 0.68 和 0.88 毫米，拖布硬背板与坡面的最小间隙为 8.58 毫米。结尾停在电极接合前，模型中配对电极中心相距约 19.76 毫米。影片展示机器人驶入基站的过程。

基站检修动作和机身的驱动、拖布外摆、边刷及机械足运动可独立编辑。GLB 在 18 个刚性节点上保存了 20 条动画通道，其中 12 条为旋转，8 条为平移。回导 Blender 后逐帧比对 27 个运动件及装配基准，共 121 帧、3,267 次姿态对照。Blender 母版保留透明材质与微观程序纹理，glTF 使用可移植的 PBR 近似。3D 重建依据公开资料和图像投影，实际充电接触、服务行程、密封、承载和制造装配仍需实物或原厂工程资料复验。

完整项目包解压后，可在 [本地审片页](review/index.html) 切换横、竖成片，并放大查看造型图。横片为 1920 × 1080，竖片为 1080 × 1920，均按每秒 24 帧制作。

## 在本地复现

用 Blender 5.2 系列执行以下命令。后期需要 Python、NumPy、Pillow，以及可执行的 FFmpeg 和 FFprobe。中文字幕使用微软雅黑；替换字体后可用成片复核脚本重新量取画面留边。

~~~shell
blender -b -P build/studio.py -- build
blender -b -P build/studio.py -- render
blender -b -P build/key_visual.py
blender -b -P build/elevations.py
python build/elevations.py --compose
blender -b -P build/motion.py
blender -b -P build/film.py -- build wide
blender -b -P build/film.py -- build vertical
blender -b -P build/film.py -- proof wide
blender -b -P build/film.py -- proof vertical
python build/finish.py --audio --previs
blender -b -P build/film.py -- render wide
blender -b -P build/film.py -- render vertical
python build/finish.py --final --encoder auto
python build/film_review.py
python build/inspect_stills.py
blender -b -P build/structural_mesh.py
~~~

逐帧文件写入 frames；重新生成不同几何或灯位的镜头时，请先将同名旧帧移至独立目录，避免复用旧帧。历史版保存于 [V1 Release](https://github.com/AJ-nb/3d-asset-archive/releases/tag/dji-romo-p2-water-tank-v1)。
