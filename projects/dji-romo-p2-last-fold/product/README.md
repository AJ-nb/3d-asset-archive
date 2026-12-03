# 最后一折 · 产品摄影

五段无声 CG 素材服务于母亲短按启动、镜头跨入机器视角、拖布外摆、擦净柜脚和尾版回到折页的五个剪辑节点。每段均有独立的横竖机位。交付编码为 24 fps、H.264、Rec. 709，横版 1920 × 1080，竖版 1080 × 1920。生成文件使用 p1-wide.mp4 至 p5-vertical.mp4 的命名。

| 段落 | 时长 | 镜头动作与剪辑点 |
| --- | --- | --- |
| P1  短按 | 3 秒 | 人物裸手从上左侧延续上一场动作，短甲无甲油。微距相机缓慢靠近。指腹于段内第 27 帧抵达启动键，30–34 帧触压变平，36 帧已回弹脱开。返回键保留在旁侧。 |
| P2  前感知窗 | 3 秒 | 掠过两枚鱼眼镜头和前窗反射，给虚拟任务一个真实的入场形状。 |
| P3  拖布外摆 | 3 秒 | 从底面看支承臂带动右盘旋出。第 67 帧达到 V3 绑定的展开端点，最后数帧留给跨场衔接。 |
| P4  柜脚 | 4 秒 | 实体拖布沿踢脚线前行，地面茶迹随拖盘扫过而消退，摄像机跟随主机。 |
| P5  海岸折页 | 4 秒 | 原创靛青海图印在有八面的立体折页上，橙色纸船与主机、基站同处窗光下。独立构图的横幅在左上留白，竖幅在上部留白。最后一秒供片尾文字停留。 |

P1、P5 的两份 Blender 场景含摄影机运动、实际按键和指腹位移、灯光、纸船网格及已打包的海图纸纹。P2–P4 沿用 V3 对应机位、原生机构动画和 Cycles 材质。成片把相邻的全尺寸渲染做双向运动补偿以延长阅读时间。茶迹退去的速度是剪辑设计，本片未测量实机清洁时间或去渍率。

## 功能与场景证据

启动与暂停对应同一个实体启动键的短按动作，返回键独立设置。场景把启动键的下沉量设为 0.43 mm，以形成可读的微距动作，厂商资料没有公布该行程。右拖盘几何来自 V3 绑定模型，项目沿用了厂方公开的 123° 最大外摆角。 [中国大陆使用说明书](https://manuals.romo.tech/b837a7b0f0e74b71a2a5d2b994507c0e/romo-2/UM/ROMO_P2_A2_UM_zh-cn.pdf#page=6) · [水箱版商城](https://store.dji.com/cn/product/dji-romo-p-2-water-tank-version?set_region=CN)

V3 的柜脚镜头根据拖盘在地面的扫过区域驱动污迹透明度。柜脚与拖盘外缘的最小间距约为 1.6 mm，属于本镜头的场景测量。 [V3 摄影与装配工程](https://github.com/AJ-nb/3d-asset-archive/releases/tag/dji-romo-p2-water-tank-v3)

## 编辑与复现

用 Blender 5.2 打开 scenes 下对应画幅的 Last Fold 文件即可编辑 P1、P5。时间轴第 1–72 帧为指腹短按，第 73–168 帧为主视觉。主视觉相机在第 145 帧停止。scenes/film 中的两份动作工程可修改 P2–P4 的机位、接触驱动和拖布运动。

以下命令在本目录运行。Python 需安装 Pillow、NumPy 和 opencv-python，并使 ffmpeg 和 ffprobe 可执行。将 Blender 可执行文件位置赋给 $blender。

```powershell
$blender = 'D:/blender/blender.exe'
python src/render_native.py --blender $blender
foreach ($format in @('wide','vertical')) {
    & $blender -b --python-exit-code 2 -P src/action_inserts.py -- $format --source scenes --integer-plates
}
python src/retime_plates.py --source scenes
python src/assemble.py --source scenes
& $blender -b --python-exit-code 2 -P src/verify_contact.py
& $blender -b --python-exit-code 2 -P src/check_finger_collision.py
& $blender -b --python-exit-code 2 -P src/verify_socket.py
python src/verify_delivery.py
```

可另用 `action_inserts.py -- <画幅> --source scenes --full` 在精确的亚帧时刻重新求值动画并渲染。组片程序优先读取这些原生亚帧。若需要改动生成逻辑，从 V3 完整包中取 model/ROMO-P2-V3-Residential.blend，使用 src/product_scene.py 的 build 模式按画幅重建 P1、P5 场景。印刷图案的生成程序与原始 PNG 均保留在 src。

proof/button-contact.json 记录细分后指腹与实际按键表面的射线测量、按压形态键与焦距。食指网格、独立甲板与甲襞由 src/skin_performer.py 生成。src/skin_detail.py 使用上一场 H2 人物图的局部手纹，去除该图的缓慢明暗变化，结合约 0.48 mm 纹距的程序指纹生成高度与色差贴图。原始局部保存在 src/actor-skin-sample.png，两个拍摄场景都已打包渲染所用贴图。

四个可编辑场景共用同一份透明顶盖网格。双键孔沿原键槽成形，槽缘承托顶盖。场景取孔宽 50.6 mm、孔深方向的平面尺寸 16.3 mm，这些尺寸由既有键座推定。proof/control-opening.json 同时检查网格指纹、闭合性、两键孔中心及两侧承托面的射线。按压期间第 27–34 帧指腹到启动键表面的间隙为 0.025 mm，第 35 帧增至 0.160 mm。proof/press-interference.json 保存完整动作的整帧及接触区间的亚帧三角面测试。

初次像素对照保存在 proof/control-opening-pixel-review.jpg，第三列放大 6 倍显示差分。六个样本的局部 RGB 平均绝对变化是 0.74–0.86 / 255。proof/control-opening-noise.json 比较两种采样种子，并用相机主射线逐像素测量开孔的直接投影。选取的 P2/P4 横竖帧中，直接投影占完整画面的 0.109%–0.219%，重复改变种子仍可测到光学变化。P5 两种构图分别占 0.0176% 和 0.0163%。这六帧仅用于分析变更范围。

## 正式镜头的开孔修订

P1 横竖各逐帧重新渲染。P2、P4、P5 在每一帧实际用到的原生时刻，用相同机位、灯光、随机种子和 32 spp 各渲染一次旧盖板和新盖板。两种画幅共 362 对、724 张区域渲染。每一画幅包含 P2 的 36 个原生时刻、P4 的 72 个和 P5 的 73 个。渲染窗口超出按键座投影 48 像素以容纳附近的折射、反射与阴影，外缘采用羽化。最终画面将原生 RGB 差分叠加到原高采样底板，P2、P4 的亚帧按照旧版同一双向光流和时间映射求差，P5 沿用原相机运动及末帧停留。P3 的两个机位都看不到盖板开孔，保留原底面摄影及编码。四个可编辑场景的盖板网格指纹完全一致。

逐帧验证覆盖上述六个修订片段的 528 个成片帧。压缩前，所有保护区域以外的源像素完全一致。编码时保留原底板的 JPEG 到 Rec. 709 限幅转换，局部光学变化进入亮度和 4:2:0 色度平面。H.264 编码后的最差单帧保护区外平均亮度差，横版 P2/P4/P5 分别为 0.4778、0.6352、0.4052，竖版为 0.3141、0.4080、0.2063，均按 8 位亮度级计。proof/optical-transfer-wide.json 和 vertical 对应文件保留逐帧记录，proof/optical-final-wide.jpg 和 vertical 对应图对照更新前后的实际编码。

plates 下的两个独立 ZIP 保存相应画幅的原生底板、定稿前的重定时帧、带位置坐标的无损光学差分，以及用于对照的旧视频。每个输入的来源、字节数与 SHA-256 均在 proof/optical-inputs 对应的 JSON 中。在本目录运行以下指令，会在 work/optical-rebuild/rebuilt 下重建六个修订视频和代理。重建程序核对源与成片 SHA-256。Python 依赖见上文；此次逐字节复现所用软件版本记录在 proof/optical-reconstruction.json。

```powershell
python src/rebuild_optical_cut.py --layout wide
python src/rebuild_optical_cut.py --layout vertical
```

两份源包均已在新的工作目录内解包、逐项验算并重建。六份全尺寸成片和六份代理各自与相应交付文件的 SHA-256 完全相同。可进一步对重建帧和旧编码重跑保护区核验。

```powershell
$scratch = 'work/optical-rebuild'
foreach ($format in @('wide','vertical')) {
    python src/verify_optical_transfer.py --layout $format --scratch $scratch --archive "$scratch/work/optical-source" --encodes "$scratch/rebuilt" --proof "$scratch/verified"
}
```

若要修改几何或重设摄影机，可从四个编辑场景直接渲染完整帧。重新从 V3 起建时，src/sync_control_socket.py 的 --native 指向带开孔的 P1 工程，--source 和 --destination 分别指向两份动作场景的源及目标目录。若需重新测量局部光学变化，src/render_window_probe.py 接受 --scene、--dest 和 --frames；同一命令加 --cover-from 并指定原 V3 工程，即可将参考一侧换成旧盖板。

proof/scene-dependencies.json 检查四份场景的图片与外部库。proof/decode-validation.json 记录全解码核验及每条交付片段的 SHA-256。proof/locked-ending-check.json 保留片尾修订前后的文件指纹及原生第 104 帧对照，当前成片以 final_sha256 字段为准。两份 product-sequence 联系表均取自最终视频。

proof/product-file-manifest.json 按相对路径记录本产品摄影包的文件大小、来源和 SHA-256。清单省略自身。proof 中的 001、030 是动态预演及按压测试，带 bare 的第 30 帧是裸手重新建模后的测试；104、story-window 和 product-sequence 展示最终版本。P2 到 P4 的早期重定时测试另见 retime-sample-fidelity.json。
