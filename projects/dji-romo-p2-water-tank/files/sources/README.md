# DJI ROMO P2 水箱版｜建模与广告 CG 参数调研

**对象为中国大陆销售的 ROMO P2 水箱版，机器人型号 CRR2P，常规基站型号 CRB2P。** 型号、整机尺寸、耗材尺寸和主要动作已有官方依据，可以开始按毫米搭建外观与底盘。外壳曲面、活动件转轴和透明壳内的装配精度是后续特写的主要缺口。核对日期为 2026 年 12 月 2 日。[国行技术规格](https://www.romo.tech/cn/romo-2/specs?set_region=CN) · [水箱版整套官方产品照](https://www.mynewsdesk.com/uk/dji/images/dji-romo-p2-water-tank-dot-png-3531544)

[96 项参数与来源（CSV，可用 Excel 打开）](parameters.csv) · [底盘定位图](underside-map.png) · [底盘读图数据与复核方法](underside-landmarks.md) · [国行用户手册](references/DJI-ROMO-P2-A2-UM-zh-CN.pdf) · [水箱版快速入门指南](references/DJI-ROMO-2-QSG-water-tank.pdf)

## 一　先锁定模型的尺度

整机尺寸按宽 × 深 × 高排列。配件尺寸保留商城给出的顺序，商城没有逐轴命名。

| 建模对象 | 已确认参数 | 建模时如何使用 |
|---|---|---|
| 机器人 | 351 × 351 × 98 mm，4.9 kg | 用于控制机身总宽、总深和落地总高。伸出的拖布与刷毛单建工作包络。[国行规格](https://www.romo.tech/cn/romo-2/specs?set_region=CN) |
| 水箱版常规基站 | 425 × 453 × 440 mm，10 kg | 深度为 453 mm，高度为 440 mm。采用上方可提水箱、前面可打开盖板的版本。手册另列的带电动舱门超薄基站属于其他配置。[国行规格](https://www.romo.tech/cn/romo-2/specs?set_region=CN) · [手册第 8–10 页](references/DJI-ROMO-P2-A2-UM-zh-CN.pdf#page=8) |
| 水箱、尘盒和集尘袋 | 基站清水 4.0 L、污水 3.2 L、尘袋 2.4 L；机身尘盒 215 mL | 分属四个容器。机载清水容量在本次核验的 P2 国行资料中未披露。容积不足以推定箱体形状。[国行规格](https://www.romo.tech/cn/romo-2/specs?set_region=CN) |
| 前盖内两个清洁液舱 | 去污液 400 mL、除菌液 200 mL | 随箱两瓶均为白色外壳，可独立安装。补水动作在顶部，换清洁液和尘袋的动作在前部。[国行包装清单](https://store.dji.com/cn/product/dji-romo-p-2-water-tank-version?set_region=CN) · [国行 FAQ](https://www.romo.tech/cn/romo-2/faq?set_region=CN) · [手册第 14–16 页](references/DJI-ROMO-P2-A2-UM-zh-CN.pdf#page=14) |
| 底盘软胶滚刷、边刷 | 软胶滚刷 51.5 × 91.5 × 33.8 mm，边刷 140 × 140 × 48 mm | 滚刷按配件条目记录，整组有效清扫宽度待量。两边刷需按左右刷毛方向安装，各采用偏置双束设计，毛束夹角 120°。[配件尺寸](https://store.dji.com/cn/product/romo-2-series-cleaning-accessory-kit?from=site-nav&set_region=CN) · [边刷规格](https://store.dji.com/cn/product/romo-2-side-brush?set_region=CN) |
| 拖布、尘盒滤网 | 拖布 133 × 133 × 9.5 mm，滤网 128.5 × 57.8 × 25.4 mm | 133 mm 对应可拆纺织件。硬质拖布盘、驱动座、滤网褶距各需单独取形。[配件尺寸](https://store.dji.com/cn/product/romo-2-series-cleaning-accessory-kit?from=site-nav&set_region=CN) |

**底盘定位，置信度中。** 以官方手册第 7 页底视图拟合外轮廓，并用 351 mm 机宽换算，两行走轮胎面中线相距约 **230 mm**，两个边刷固定螺钉相距约 **218 mm**，前万向轮转座中心位于机身中心前方约 **133 mm**。同一算法读出的拖布直径约 **133.5 mm**，与商城的 133 mm 相近。这个交叉核对支持初模比例，其他零件的实物误差仍未知。图中右拖布已向外摆出，不能取此姿态作收纳位置。[底视定位图](underside-map.png) · [量读说明及坐标](underside-landmarks.md) · [官方底部斜视图](https://www.mynewsdesk.com/uk/dji/images/romo-p2-anti-tangle-performance-dot-png-3531519)

**场景净空，置信度高。** 若拍柜内停靠，官方图要求水箱上方至少留 400 mm、正前方至少留 1000 mm、柜体供机器人进出的开口净高至少 150 mm。手册的摆放图进一步标出两侧各大于 50 mm，前方大于 1 m。150 mm 属于环境柜体开口，基站自身回仓口的尺寸仍需测量。[官方水箱版安装图](references/P2-tank-DJI-dimensions.png) · [手册第 14 页](references/DJI-ROMO-P2-A2-UM-zh-CN.pdf#page=14)

## 二　外观、材质与可拆总成

| 总成 | 产品图与手册能确认的可见特征 | 对近景建模的影响 |
|---|---|---|
| 机身上盖、前脸与外圈 | 上盖具有透视层次，能看到内部浅色罩体。前方为深色感知窗、双目鱼眼与面阵散斑投影激光雷达，外圈有缓冲防撞板。顶部有按键、指示灯及防碰撞感知。[整机大图](https://www.mynewsdesk.com/uk/dji/images/romo-p2-robot-dot-jpg-3531464) · [手册第 6 页](references/DJI-ROMO-P2-A2-UM-zh-CN.pdf#page=6) | 将透明罩、内罩、镜片、遮光区及活动防撞板分别建模，侧光掠过时才能读出层次。镜头中心距、突出量和窗罩曲率待测。 |
| 底盘、拖布与轮刷 | 前万向轮、两只行走轮、左右边刷、滚刷罩与分段滚刷、后方双拖布在底视图中可定位。另有悬空检测、超声波、补光灯及拖布摆臂雷达。官方近景可读出灰色绒圈、浅色拖布中心和有齿纹的深色轮胎。[手册第 7 页](references/DJI-ROMO-P2-A2-UM-zh-CN.pdf#page=7) · [拖布与摆臂近景](references/DJI-store-P2-mop-arm.jpg) | 绒布与硬盘分层，轮胎胎面和软胶滚刷单做轮廓。滚刷罩、左右刷和滤网适合按手册拆装方向做爆炸图。[手册第 30–31 页](references/DJI-ROMO-P2-A2-UM-zh-CN.pdf#page=30) |
| 基站顶部与前面 | 上方为可提清水箱和污水箱。按第 9 页上半幅图面方向，左为污水箱、右为清水箱，可见卡扣和污水浮球。前方透明罩面有独立边界，内部有浅色遮挡件。机器人停靠后前感知窗朝外。[安装图](references/P2-tank-DJI-dimensions.png) · [手册第 8–9 页](references/DJI-ROMO-P2-A2-UM-zh-CN.pdf#page=8) | 透明件保留前后表面、边缘反射和内部遮挡，水面独立于箱壁。材质牌号、透明壁厚、雾度、折射率及粗糙度均未取得实测值。 |
| 接驳区与基站背面 | 清洗盘、底板、定位柱、充电电极、清水注水孔及污水口挡板都有图示。背面另有电源接口、烘干风机进风口和集尘风机排风口。[手册第 8 页](references/DJI-ROMO-P2-A2-UM-zh-CN.pdf#page=8) | 回仓特写可对齐机身后部触点、注水孔和定位孔。喷口位置、风道截面与真实管线走向仍需补证。 |

**内部爆炸图的可信范围。** DJI 国行维修资料列有机器人主板、电池、左右行走轮及刷盘组件，基站列有集尘风机、吸水风机和分水器等，能够确认这些总成存在。公开清单没有给出它们的外形、安装坐标、壳内线束或齿轮尺寸。按手册复现滚刷、拖布、滤网、尘袋及水箱拆装的证据较充分；穿透整机展示电路与传动的镜头目前只能做到原理示意。[国行维修配件清单，见 ROMO P2 / A2 段](https://repair.dji.com/help/content?customId=01700043702&lang=zh-CN&paperDocType=ARTICLE&re=CN&spaceId=17) · [常规基站维护，第 32 页](references/DJI-ROMO-P2-A2-UM-zh-CN.pdf#page=32)

## 三　可用于广告的真实动作

| 镜头 | 可以表现的动作 | 影响真实性的参数 |
|---|---|---|
| 沿墙外摆 | 用贴地跟拍展示机身右侧边刷与拖布外摆，再用俯视切到拖布进入悬空家具下。拖布自转与摆臂公转需要独立控制。 | 官方摆臂外摆 **123°**。单次摆动较上一代多覆盖 **78 mm**，悬空家具场景较上一代多拖 **45 mm**。两数均为覆盖差，转轴位置和实际伸出长度待测。[P2 产品页及脚注](https://www.romo.tech/cn/romo-p2?set_region=CN) · [外摆俯视图](https://www.mynewsdesk.com/uk/dji/images/extra-large-outward-swing-dot-png-3531524) |
| 机械足越障 | 侧视跟随机械足接触门槛、机身抬升、行走轮通过。地面与障碍可先按真实比例搭好。 | 单层上限 **40 mm**。双层累计上限 **85 mm** 的测试要求首级 ≤40 mm、踏面宽 200–220 mm、第二级相对首级 ≤45 mm。支撑足自身行程、接地时间和关节角度未知。[厂方越障条件](https://www.romo.tech/cn/romo-p2?set_region=CN) · [官方越障侧视](https://www.mynewsdesk.com/uk/dji/images/romo-p2-obstacle-crossing-dot-jpg-3531511) |
| 感知、颗粒与地毯 | 镜头从前方双目移到底部显尘区。遇颗粒时减慢行进与边刷转速、提高吸力。切到地毯时拖布抬起、地毯增压板下降。单拖模式下中刷抬升。 | 风机峰值风压 **36,000 Pa**。商城另列风量 **22 L/s**，两者各自的测点与联合工况未给出。显尘灯平均照射面积约 **2,000 cm²**。速度、转速和抬升距离未披露。[官方功能及试验口径](https://www.romo.tech/cn/romo-p2?set_region=CN) · [商城功能图](references/DJI-store-P2-step.jpg) |
| 回基站与清洗盘 | 机器人尾部对接，转入拖布洗盘特写，四路水柱冲洗，污水流向吸污口。实际集尘可另取下次任务开始前的镜头。 | 清洗盘 **4 路水柱**、吸污口 **16 mm**。**80°C** 的测点位于加热器内部，厂家未给出拖布表面温度。FAQ 将回站烘干尘盒和下次出发前集尘列为两个事件。[官方功能及脚注](https://www.romo.tech/cn/romo-p2?set_region=CN) · [FAQ](https://www.romo.tech/cn/romo-2/faq?set_region=CN) · [清洗盘近景](references/DJI-store-P2-wash-tray.jpg) |

指示灯可直接按状态设置。正常常亮白、语音唤醒常亮绿、蓝牙配对或远程视频常亮蓝、任务异常常亮橙、设备故障常亮红。固件升级时机器人黄灯闪烁，基站白灯常亮。水流剖面图的着色只作功能示意，可见光灯效应另据实拍校准。[手册第 11 页](references/DJI-ROMO-P2-A2-UM-zh-CN.pdf#page=11) · [基站冲洗官方图](https://www.mynewsdesk.com/uk/dji/images/four-way-high-pressure-water-flow-dot-jpg-3531523)

## 四　性能数字的适用范围

- 电池为 **5,000 mAh、72 Wh、14.4 V**。约 3 小时续航对应 25°C、安静模式单扫、电量从 100% 降至 12%。约 2.5 小时充满对应 25°C、关闭烘干、电量从 0% 到 100%。[国行规格及脚注](https://www.romo.tech/cn/romo-2/specs?set_region=CN)
- 国行基站输入 **220–240 V AC、50/60 Hz**，输出 **20 V DC、3.3 A**。单充电 55 W、烘干并充电 110 W、集尘 635 W、热洗 1,100 W，分别对应不同工作状态。多语安全概要的英文表另列 2.5 A，制作国行铭牌应按简中表核对；铭牌排版仍需实物照片。[国行规格](https://www.romo.tech/cn/romo-2/specs?set_region=CN) · [安全概要本地副本](references/DJI-ROMO-2-safety.pdf) · [官方多语安全概要](https://manuals.romo.tech/b837a7b0f0e74b71a2a5d2b994507c0e/romo-2/SG/ROMO_2_Safety_Guidelines_30lans.pdf)
- 官方给出的扫拖一体噪声约 **54 dBA**，基站烘干约 **40 dBA**。若出声效对比，厂方所称最高 85% 的改善按两代噪声能量比较。所谓全年免维护指受控条件下的拖布清洗盘，水箱与耗材各有独立维护动作。[国行 FAQ](https://www.romo.tech/cn/romo-2/faq?set_region=CN) · [产品页试验脚注](https://www.romo.tech/cn/romo-p2?set_region=CN)

## 五　进入特写建模前，优先补的三组数据

| 优先级与镜头 | 当前未知 | 最有效的补证 |
|---|---|---|
| 1　透明上盖掠光、镜头模组微距 | 壳体曲率和壁厚、前窗曲率、镜片中心距、分缝宽、标识位置 | 带同平面标尺的正顶、正前、正侧照片，加一张低角度侧光照。用外形轮廓定剖面，单独量镜片中心距和缝宽。 |
| 2　拖布摆出、机械足跨阶 | 摆臂枢轴、收回端点、支撑足接地位置、轮径、悬挂与拖布抬升行程 | 固定相机拍同一底面收回与伸出姿态，再拍带标尺的侧面越障连续帧。单一外摆终点无法唯一反推出转轴。 |
| 3　基站提箱、合盖与剖面 | 箱体剖面与装满水的水位，提手与卡扣转轴，回仓口、盖板和内部管线尺寸 | 固定前侧三分之四视角记录提箱、开盖和空仓，并补带尺正视图。若要做内部精确爆炸图，需对应 P2 水箱版的实物测量、拆解照片或工程图。 |

官方视频可用于判断机构先后和遮挡关系。[水箱版开箱与首次使用](https://videoplayer.romo.tech/watch/0bc30075-674e-4bc6-bc54-8ef91ec5e9e9) · [机器人维护](https://videoplayer.romo.tech/watch/8d9c5d58-f56c-428c-a30d-255240193051) · [基站维护](https://videoplayer.romo.tech/watch/ab0c86e5-ee84-401c-ab27-09bed94ea3bc)

核对透明外壳的反射、内部遮挡与接缝时，可放大官方新闻图库的原图。商城功能图适合辨认拖布绒圈、滚刷颜色和清洗盘结构。[机身与基站分开放置](https://www.mynewsdesk.com/uk/dji/images/romo-p2-robot-dot-jpg-3531464) · [停靠状态大图](https://www.mynewsdesk.com/uk/dji/images/romo-p2-base-station-jpg-3531474) · [商城摆臂原图](https://se-cdn.djiits.com/tpc/uploads/carousel/image/bbc2059b342c5f39c9e5b66bffd93d1b@ultra.jpg) · [商城底盘原图](https://se-cdn.djiits.com/tpc/uploads/carousel/image/14efcc68108b7fbb7fe47452da9afe66@ultra.jpg) · [商城清洗盘原图](https://se-cdn.djiits.com/tpc/uploads/carousel/image/3c36883a8ca82a7398e0c4822c890d3f@ultra.jpg)
