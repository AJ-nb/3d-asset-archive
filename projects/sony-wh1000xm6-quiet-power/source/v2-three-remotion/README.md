# v2 源码 · Three.js + Remotion 代码渲染

《静是超能力》v2 的全部源码。画面、物理、配乐共用 `src/shared/timeline.js` 这一份时间表（60 fps，128 BPM，2700 帧）。

| 位置 | 内容 |
| --- | --- |
| `src/shared/timeline.js` | 拍点、各段帧号、能量抛物线 `energy(f)` |
| `src/shared/words.js` | 噪音拟声字、城市与地砖布局（浏览器和物理烘焙共用） |
| `src/three/xm6.ts` | 程序化 WH-1000XM6 模型：头梁、滑轨、转轴、耳罩和 7 层内部零件 |
| `src/three/materials.ts` | 程序化材质（皮革、磨砂、拉丝、碳纤维、PCB）与漫画着色 |
| `src/three/post.ts` | 后期合成与 8 种画风（11 个变体）的区域切分着色器 |
| `src/three/styles.ts` | 每一帧用哪几种画风、怎么切分画面 |
| `src/three/world.ts` | 场景、相机、分格镜头、粒子与各段动作 |
| `src/Overlay.tsx`、`src/HandLayer.tsx` | 字幕、标注、锁定框、拟声字，rough.js 手绘涂鸦 |
| `scripts/bake.mjs` | Ammo.js 离线物理烘焙，噪音字落点按拍点迭代校准 |
| `scripts/score.mjs`、`audio/*.scd` | SuperCollider 原创配乐与音效（非实时渲染） |
| `scripts/render.mjs`、`scripts/stills.mjs` | 全片渲染、抽帧检查 |

## 运行

需要 Node.js 20+、带 WebGL 的显卡。Windows 上 Remotion 通过 ANGLE 使用 GPU。

```
npm install
node scripts/make_fonts.mjs                 # 从本机字体抽取字形并复制字体文件到 public/fonts
node scripts/bake.mjs                       # 生成 public/phys/（约 12 MB）
node scripts/stills.mjs 700,1650,2699 out/stills   # 渲几帧检查
node scripts/render.mjs out/video.mp4 4     # 全片，第三个参数可写帧段如 0-899
npx remotion studio src/index.ts            # 可视化时间线
```

- 字体不随仓库分发。`make_fonts.mjs` 默认读取 `C:/Windows/Fonts/impact.ttf`（Windows 自带）和 `Noto Sans SC Bold`（可从 Google Fonts 免费下载）。路径不同时用环境变量 `IMPACT_TTF`、`NOTO_SC_BOLD` 指定。
- 不想重新烘焙物理和配乐，可以从发布版本下载 `XM6-v2-production.zip`，其中已有 `public/phys/` 和 `public/audio/mix.wav`。
- 带音轨渲染：Remotion 组合 `Film` 的 `audio` 参数为真时读取 `public/audio/mix.wav`。成片的音轨是渲染后用 FFmpeg 封装的。

## 配乐

```
node scripts/score.mjs <目录>/events.scd          # 完整配乐的事件表
node scripts/score.mjs <目录>/events.scd sfx      # 只有音效
```

把 `audio/synths.scd`、`audio/render.scd` 和生成的 `events.scd` 放进同一个**纯英文路径**的目录，运行 `sclang render.scd` 写出 `score.osc`，再运行 `scsynth -N score.osc _ score.wav 48000 WAV int24 -o 2`。最后用 FFmpeg 两遍 `loudnorm`（线性模式）把配乐版做到约 −14 LUFS、仅音效版约 −20 LUFS。SuperCollider 对中文路径支持不好，所以这一步要放在纯英文目录里。
