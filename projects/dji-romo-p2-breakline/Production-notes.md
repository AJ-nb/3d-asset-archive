# 《破界回路》 / BREAKLINE

一支完全由产品、结构和环境完成表演的 DJI ROMO P2 水箱版独立 CG 概念广告。影片以一条被中断的通路为目标。感知让路径出现，跨越落差让通路接上，拖布外扩让最后的封锁消退。可维护组件归位触发两个空间的共同落点，最后回到主机与水箱基站。

## 交付内容

- 横版与竖版主片，52 秒，24 fps，独立相机和构图。发布版本为 1920 × 1080 和 1080 × 1920，Rec.709。
- 15 秒竖版，保留三项功能与产品收束。另附横版无字片、简中字幕和原创混音。
- 写实产品、机器人拆装、半色调虚拟场景及剪辑源码。音轨为原创程序合成，分轨 48 kHz、24 bit、立体声。
- 横竖海报、透明主视觉 PNG、线性多层 EXR、结构检查与解码报告随制作包交付。EXR 包含合成底图、深度、阴影捕捉、直接漫反射、直接高光与对象遮罩。透明主视觉保留独立于地面阴影的裁切空间。

## 影片依据

| 镜头或动作 | 资料与演绎范围 |
| --- | --- |
| 感知窗和感知启动 | 机身公开图与手册支持双鱼眼、面阵散斑投影激光雷达等配置。片中的圆环和印刷纹路是视觉转场，屏幕上未模拟遥控界面。 |
| 通过两处层级 | 真实产品支持双层越障。镜头使用保守的双级倒坡与轮组接触计算，画面没有给出厂方越障上限，重建的支撑足行程未作为卖点展示。 |
| 外扩拖布 | 123° 为厂方公开规格。重建模组按该角度运行，痕迹按算出的接触时序消退，属于动作和作用部位演绎。 |
| 机械拆装 | 以公开维护手册可定位的滚刷、滚刷罩和双拖布盘为主。零件沿各自装卸方向运动；校验针对本项目模型。悬浮、空间折叠、线条激活与拟音为广告演绎。 |
| 主机与基站 | 沿用校正后的 P2 水箱版外观资产。公开资料可支持 351 × 351 × 98 mm 的主机外包络以及 425 × 453 × 440 mm 的水箱基站外包络。材料牌号、真实壳厚、隐藏连接形状和内部公差缺乏实物计量。 |

置信度高的范围是公开功能，模型、帧率、分轨和验收记录所能直接验证的场景结果。重建的零件形状和材质属于参考资料约束下的视觉估计。影片为独立概念制作。

[DJI ROMO P2 水箱版官方商城](https://store.dji.com/cn/product/dji-romo-p-2-water-tank-version?set_region=CN) · [国行技术规格](https://www.romo.tech/cn/romo-2/specs?set_region=CN) · [DJI ROMO P2 产品页](https://www.romo.tech/cn/romo-p2?set_region=CN) · [DJI 官方使用及维护说明](https://repair.dji.com/help/content?customId=01700043697&documentType=&lang=zh-CN&paperDocType=ARTICLE&re=CN&spaceId=17)

## 打开工程

- 在 Blender 5.2 打开 real/ 下横、竖场景。时间轴标记切换 6 段写实镜头，长度单位为米。两方向共用同一版主机几何与材质。
- assembly/ 提供机械高潮场景、可维护组件控制与镜头。显示台控制与局部拆装变换分离。参考姿态为局部第 1 帧。
- virtual/ 的程序文件生成四条虚拟镜头。真实产品透明层由 real/ 的第三个 Blender 工程生成，随后在 build/edit.py 内投影到对应虚拟地面。alpha 定义来自 Blender 相机投影。
- build/timeline.json 使用左闭右开的 24 fps 帧区间。build/edit.py 以同一时间线合成横、竖及无字版。build/cutdown.py 选择 15 秒竖版。这些脚本的输出位置及命令见制作说明。
- audio/ 的 cues.csv 记录音乐与机构的对应帧，合成脚本可以重建分轨。

## 生产复现

Windows 上需 Blender 5.2、FFmpeg、Python 3.11 和 Pillow、NumPy、OpenCV、ModernGL、SciPy。写实循环使用 OptiX，其他 GPU 可以修改 Blender 渲染设备。中文与拉丁字形采用 Windows 自带微软雅黑和 Bahnschrift。

可直接打开制作包中的横版与竖版场景，重建时运行 Blender 后台脚本 build/build_real.py。用 PowerShell 运行 build/render_real.ps1，分别传入 -Layout wide 和 -Layout vertical。开场微距使用 Cycles，后续写实段使用启用光线追踪的 EEVEE。序列输出到 work/physical-wide 与 work/physical-vertical，范围 1–576。透明主体用 build/build_alpha.py 和 build/project_alpha.py 建立，输出到 work/sprites/alpha_####.png，范围 1–360，每隔 3 帧。虚拟场景与装配场景的脚本自带运行参数。

合成运行 python build/edit.py wide、python build/edit.py vertical、python build/edit.py wide --clean 和 python build/cutdown.py。在 Blender 后台加载横版写实工程并执行 build/render_delivery_still.py 可重建透明 PNG 与多层 EXR。验收使用 build/verify_master.py。proof/continuous-review.md 记录最终播放与抽帧结果。

## 视觉规范

深墨底色贯穿两线，铜色断面、薄荷色通路和三道登记线分别承担故障、恢复、已通过节点的叙事识别。虚拟世界的半色调、时间保帧和短冲击帧属于构图与运动设计。全片没有人类人物、人体零件、剪影、反射或人形替代物。
