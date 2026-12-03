# 人物镜头的运动底片

四个工作室镜头使用同一套人物、服装、室内光线和印刷折页。每个镜头包含一张 1536 × 1024 的起始或结束底板、一份 576 × 384 的无损运动素材和一个可编辑的 ComfyUI API 工作流。成片使用 24 fps。所有运动素材均由本机运行 MiniMax H3 FL2VA 生成。

| 镜头 | 底板 | 成片帧数 | 动作与时间方向 |
| --- | --- | ---: | --- |
| H1 | ../h1.png | 96 | 印刷师展开第一幅海，按生成方向播放 |
| H2 | ../h2.png | 72 | 取原生前 26 帧的下降过程，在纸边仍抬着时减速停住，末段轻轻回收 |
| H3 | ../h3.png | 72 | 母亲抬起折页，生成时从最后的抬起姿态往下放，再倒放 |
| H4 | ../h4.png | 96 | 女孩将船放到纸上，使用倒放；着纸点在全片第 1009 帧，按零起算 |

## 从无损素材重建

在工程根目录使用安装了 NumPy、OpenCV、FFmpeg 的 Python 环境运行。脚本先检查实际解码的连续帧，再用光流把原始底板细节映射回移动表面，对遮挡和新露出的区域使用运动素材。FFV1 文件可用标准播放器打开。

```sh
python build/human_finish.py human/h1.png human/motion-source/h1.mkv human/motion/h1.mp4 --frames 96
python build/human_finish.py human/h2.png human/motion-source/h2.mkv human/motion/h2.mp4 --frames 72
python build/human_finish.py human/h3.png human/motion-source/h3.mkv human/motion/h3.mp4 --frames 72 --reverse
python build/human_finish.py human/h4.png human/motion-source/h4.mkv human/motion/h4.mp4 --frames 96 --reverse
```

## 修改生成参数

每份 `h*-workflow.json` 保存完整 API 图。第 6 号节点保存动作提示词、尺寸和源帧数，第 9 号节点保存随机种子，第 10 号节点保存采样步数。重新采样需要安装支持原生 MiniMax H3 节点的 ComfyUI、本地 FL2VA int8 diffusion 模型、Qwen3VL 32B MiniMax H3 nvfp4 文本编码器、H3 int8 视频 VAE 和 FL2V Turbo LoRA。可以用[本片运行环境记录](engine.json)核对 ComfyUI 提交、PyTorch 版本、四份权重的文件名与 SHA-256。

在自己的 ComfyUI 目录以 `python main.py --listen 127.0.0.1 --port 8188 --offline --disable-all-custom-nodes` 启动服务，再从本工程根目录运行以下命令。输出 PNG 由 ComfyUI 保存到输出目录下的同名镜头文件夹。

```sh
python build/submit_human.py h4 --comfy-root "/path/to/ComfyUI"
```

四份已选无损底片带有逐帧解码的 RGB 内容校验值，位于相应的 `../motion/h*.json`。同一随机种子在不同硬件和推理版本上可能产生可见差异。使用附带的 FFV1 可直接复现本片选用的动作。可在工程根目录运行 `python build/check_human_rebuild.py`，逐镜比对重建的 MP4 与成片素材的 SHA-256。
