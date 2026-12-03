# DJI ROMO P2 水箱版 · 净，自有章法

面向中国大陆水箱版的独立产品 CG 作品。V3 同时重做透明顶盖下的铸件轮廓、前感知窗、滚刷与轮组装配，并把修订带入静帧、检修动画和广告的横竖两个机位。

![透明机身与水箱基站的产品主视觉](stills/11-Campaign.png)

**下载工程**　[完整 ZIP](https://github.com/AJ-nb/3d-asset-archive/releases/download/dji-romo-p2-water-tank-v3/DJI-ROMO-P2-Water-Tank-V3.zip) · [Blender 装配母版](https://github.com/AJ-nb/3d-asset-archive/releases/download/dji-romo-p2-water-tank-v3/ROMO-P2-V3.blend) · [带刚性动画的 GLB](https://github.com/AJ-nb/3d-asset-archive/releases/download/dji-romo-p2-water-tank-v3/ROMO-P2-V3-Service.glb) · [逐文件下载与校验](FILES.md)

**观看广告**　[横版 18 秒](https://github.com/AJ-nb/3d-asset-archive/releases/download/dji-romo-p2-water-tank-v3/ROMO-P2-wide.mp4) · [竖版 18 秒](https://github.com/AJ-nb/3d-asset-archive/releases/download/dji-romo-p2-water-tank-v3/ROMO-P2-vertical.mp4) · [贴边功能短片 6 秒](https://github.com/AJ-nb/3d-asset-archive/releases/download/dji-romo-p2-water-tank-v3/ROMO-P2-feature-6s.mp4) · [带声音动态分镜](previs/animatic.mp4)

**核对外观**　解压完整 ZIP 后，双击 `review/shape-fit.html`，可逐点核对主机俯视与基站正视的 22 个特征，并切换轮廓差异。GitHub 上可直接查看 [V2 与 V3 同机位对比](qa/v2-v3-comparison.jpg) · [主机六面图](qa/CRR2P-elevations.jpg) · [基站六面图](qa/CRB2P-elevations.jpg) · [同款商城参考图索引](qa/reference_manifest.json)。

装配母版和六份派生场景各有独立的 SHA-256，可用校验表确认版本。空目录重建复核覆盖 589 个产品表面和 89 种材质，另有保险杠与前罩的局部网格复查。[七份工程指纹](qa/model-provenance.json) · [源码重建](qa/rebuild-check.json) · [局部网格复查](qa/shell-warning-detail.json) · [全部文件校验表](SHA256SUMS.txt)

## 对象、尺寸与材料

| 部件 | 已知规格 | 在模型中的用途 |
| --- | --- | --- |
| CRR2P 主机 | 宽 351 × 深 351 × 高 98 mm，透明外观 | 控制静止外壳尺度，登记顶面部件和传感窗位置 |
| CRB2P 水箱基站 | 宽 425 × 深 453 × 高 440 mm，清水箱 4.0 L、污水箱 3.2 L | 控制站体比例、双箱布局、底座与回仓空间 |
| 拖布外摆臂 | 厂方公布最大外摆角 123° | 设定贴边镜头中支点、拖盘和柜边之间的关系 |

Blender 场景使用米，1 mm 等于 0.001 场景单位。主机朝 −Y，Z 向上。顶罩与感知窗采用独立的透射材质，轮胎、弹性刷翼和纤维拖布分别设定表面粗糙度。公开图支持可见形状和部件布局。玻璃及塑料的光学常数、隐藏支架截面、配合公差和检修行程属于视觉重建设定。核对具体卖点时可查 96 项调研记录中的适用工况与证据类型。[技术规格](https://www.romo.tech/cn/romo-2/specs?set_region=CN) · [大陆商城](https://store.dji.com/cn/product/dji-romo-p-2-water-tank-version?set_region=CN) · [参数表](research/parameters.csv)

## 从外观到机构

官方主机俯视图与模型的轮廓交并比为 0.971，基站正视图为 0.986。两组图按产品宽度统一缩放并居中，保留原有纵横比。选取的可见特征点最大偏移分别占产品图像宽度的 1.14% 和 1.43%。底部装配用说明书第 7 页的图作为定位基准，回读位置的最大差值为 0.65 mm，参考图自身的读点余量约为 1.14 mm。这些数值描述投影与示意图的贴合程度，实物三维偏差仍未知。[轮廓与特征点对照](qa/revision/geometry-fit-with-landmarks.json) · [底部定位记录](qa/underbody-layout.json) · [材料与机构复核图](qa/surface-plates/)

| 观看顺序 | 可以检查什么 |
| --- | --- |
| [主机俯视](stills/02-Robot-top.png) | 沿透明罩下的风道、滤芯、金属罩与紧固件判断不对称分件和顶面比例。 |
| [前感知窗微距](stills/12-Window-macro.png) · [同机位双光照](qa/cmf-crosslight.jpg) | 从软箱反射和掠射条光观察窗片曲率、边缘台阶、双目镜筒与内部光阑。 |
| [轮组与滚刷](stills/14-Rolling-assembly.png) · [运动采样](qa/rolling-assembly.json) | 检查滚刷刷翼的螺旋交接、轮轴支承、万向轮转向和拖布升降时的导向关系。 |
| [基站格栅](stills/13-Station-grille.png) · [基站检修](stills/15-Service-access.png) · [水箱行程检查](qa/surface-tanks.json) | 观察进排风区凹口、检修盖转轴、清污水箱的独立箱口与提取方向。检修镜头取自动画第 31 帧。 |
| [离座水箱翻盖](stills/16-Tank-hinge.png) · [双箱开启检查图](qa/open-tanks-both.png) | 第 75 帧展示取出后的清水箱、箱盖转轴和箱口。水箱与箱盖分别受平移和旋转控制，开启形式可对照[产品说明书第 9 页](https://manuals.romo.tech/b837a7b0f0e74b71a2a5d2b994507c0e/romo-2/UM/ROMO_P2_A2_UM_zh-cn.pdf#page=9)。 |
| [原生检修动作](model/ROMO-P2-V3-Service.blend) · [GLB 回导记录](qa/service-roundtrip.json) | 在原生文件编辑机械控制器。GLB 使用烘焙的刚体变换，并简化透明与程序化材质，以便跨软件查看。 |

网格报告覆盖主机与基站的可评估几何。自相交检查逐件列出相连表面与独立壳体之间的可疑交叠。运动检查针对滚刷、万向轮、拖布导柱等部件，按各自的自由度采样。报告列明所选部件对、轴承和纺织绒毛的排除范围，以及逐帧测得的轮胎滚动距离。实际充电接触、密封、承载及全机制造公差需要另行实测。[机构与装配说明](qa/机构与装配复核.md) · [完整网格审计](qa/full-mesh-final.json) · [自相交明细](qa/self-intersections.json) · [地面行驶](qa/rolling-floor-travel.json) · [回仓检查](qa/docking-path.json)

11 个主要壳件还单独做了近共面检查，阈值为 0.01 mm。原始报告保留了背靠背面和装配高度等警告。[主要壳件逐件检查](qa/primary-shells.json)

回仓镜头表现主机沿坡道驶回基站。两版广告均在第 329–350 帧使用修正位姿，装配母版的对应视图在第 4 帧。镜头结束时，模型两侧金属触片与对应基站触片的最近采样距离均为 37.605 mm，画面停在电气接触之前。主机与基站的相交检测逐帧记录了进入三角面计算的部件对，其中轮胎与坡面的接触单列。[回仓静帧](stills/04-Docked.png) · [帧差记录](qa/docking-revision-frames.json) · [末帧触片测距](qa/docking-path.json) · [主机与基站干涉记录](qa/product-to-station.json)

## 交付与使用

| 用途 | 文件 |
| --- | --- |
| 造型与布光 | [装配场景](model/ROMO-P2-V3.blend) · [主视觉摄影棚](model/ROMO-P2-V3-Key-Visual.blend) · [检修摄影棚](model/ROMO-P2-V3-Inspection.blend) |
| 住宅环境 | 窗框和窗台形成投影，可在侧窗光与石材地板的反射中检查透明外罩。重新打开原生场景并按交付尺寸渲染后，RGB 通道最大差异为一个 8 bit 码值。[下载 2560 × 1720 场景图](https://github.com/AJ-nb/3d-asset-archive/releases/download/dji-romo-p2-water-tank-v3/17-Window-light.png) · [下载可编辑住宅场景](https://github.com/AJ-nb/3d-asset-archive/releases/download/dji-romo-p2-water-tank-v3/ROMO-P2-V3-Residential.blend) · [重渲染记录](qa/residential-reopen.json) |
| 静态发布与合成 | [静帧联系表](qa/stills-contact.jpg) · [17 张 PNG](stills/) · [透明底组合](stills/10-Cutout.png) · [线性多层 EXR](https://github.com/AJ-nb/3d-asset-archive/releases/download/dji-romo-p2-water-tank-v3/11-Campaign.exr) |
| 动画剪辑 | [原生横版场景](film/ROMO-P2-V3-wide.blend) · [原生竖版场景](film/ROMO-P2-V3-vertical.blend) · [无字幕横版](deliverables/ROMO-P2-wide-clean.mp4) · [无字幕竖版](deliverables/ROMO-P2-vertical-clean.mp4) · [字幕源文件](edit/) |
| 声音 | 三条立体声分轨均为程序合成，保留 48 kHz、24 bit WAV。将它们逐样本相加后，与总混的最大差异为一个量化单位。[原创音乐](audio/music.wav) · [机械拟音](audio/foley.wav) · [环境声](audio/ambience.wav) · [立体声混音](audio/mix.wav) · [混音指标](audio/mix-report.json) · [分轨重建检查](qa/audio-reconstruction.json) |
| 审片 | [镜头联系表](qa/film-contact.jpg) · [逐帧解码与字幕检查](qa/film-review.json) · [两条净版与渲染原帧的逐帧比较](qa/encode-fidelity.json) · [横版连续画面局部放大](qa/motion-continuity-wide.jpg) · [竖版连续画面局部放大](qa/motion-continuity-vertical.jpg) · [桌面与竖屏排版检查](qa/web-layout.json) |

广告面向关注柜边清洁效果的家庭用户。镜头从罩下结构切入双目感知，再跟随拖布向外摆至柜边，让观众看到拖盘覆盖的路径，最后沿坡道驶回基站。地面图案随着拖盘接触淡出，呈现这一条模拟路径。横版为 1920 × 1080，竖版为 1080 × 1920，两版均为每秒 24 帧。两套相机分别检查拖盘外缘在整个外摆过程中的画面位置。[横版贴边路径](qa/edge-cleaning-wide.json) · [竖版拖盘构图](qa/film-framing-vertical.json) · [七份工程的模型对照](qa/model-provenance.json)

解压 ZIP 后可打开本地审片页，播放影片、切换画幅并放大细节。[本地审片页](review/index.html) · [V2 历史发行版](https://github.com/AJ-nb/3d-asset-archive/releases/tag/dji-romo-p2-water-tank-v2) · [V1 历史发行版](https://github.com/AJ-nb/3d-asset-archive/releases/tag/dji-romo-p2-water-tank-v1)

## 本地重建

从 ZIP 解压后的项目根目录运行。建模与渲染使用 Blender 5.2 系列和 Cycles。后期使用 Python、NumPy、Pillow、FFmpeg、FFprobe。中文字幕使用 Microsoft YaHei。下列命令按依赖顺序生成母版、动作、检修摄影、预演和完整成片。

~~~sh
blender -b -P build/studio.py -- build
blender -b -P build/motion.py
blender -b -P build/studio.py -- render
blender -b -P build/key_visual.py
blender -b -P build/home_portrait.py
blender -b -P build/detail_plates.py
blender -b -P build/detail_plates.py -- --raking
blender -b -P build/elevations.py
python build/elevations.py --compose
blender -b -P build/film.py -- build wide
blender -b -P build/film.py -- build vertical
blender -b -P build/film.py -- proof wide
blender -b -P build/film.py -- proof vertical
python build/finish.py --audio --previs
python build/film_review.py --previs
blender -b -P build/film.py -- render wide
blender -b -P build/film.py -- render vertical
python build/finish.py --final --encoder auto
python build/film_review.py
python build/inspect_stills.py
python build/review_images.py
~~~

需要修改造型或动画时，请在新的解压目录中工作。渲染器支持断点续算，已存在的同编号 JPEG 帧会被复用。重跑双版本对照可将 V2 解压到同级的 `v2` 目录，然后执行以下命令。

~~~sh
python build/comparison_plates.py --previous ../v2
blender -b -P build/rolling_audit.py -- --before ../v2/model/ROMO-P2-V2.blend --after model/ROMO-P2-V3.blend
blender -b -P build/rolling_film_check.py -- --before ../v2/film/ROMO-P2-V2-wide.blend
~~~
