"""24 fps edit decision list. Durations include transition overlaps."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FPS = 24
SHOTS = [
    ('h1',0,4,'一本海洋折页'),
    ('h2',4,7,'最后一折'),
    ('p1',7,10,'指腹按下启动键'),
    ('v1',10,14,'纸峡入口'),
    ('p2',14,17,'双目与前行'),
    ('v2',17,21,'沿铜线寻岸'),
    ('h3',21,24,'腾出墙边'),
    ('v3',24,28,'铜线在折痕前中断'),
    ('p3',28,31,'外摆'),
    ('p4',31,35,'沿柜脚擦拭'),
    ('v4',35,40,'侧岸展开'),
    ('h4',40,44,'小船下水'),
    ('p5',44,48,'把海铺到墙边'),
]
# Seconds at the cut, frames on either side, physical/graphic link.
BRIDGES = {
    10:(6,11,'aperture'), 14:(4,6,'slit'), 17:(4,8,'engrave'),
    24:(5,9,'fold'), 28:(4,5,'fan'), 35:(16,22,'shore'),
    40:(10,12,'boat'),
}
# Editorial story captions and product identification. The virtual sea is
# explicitly identified on first entry; no sensor or application UI is implied.
CUES = [
    (.55,3.79,'story','妈妈，海能铺到墙边吗？'),
    (4.48,6.74,'story','最后一折，先等等。'),
    (7.43,9.54,'product','按下启动键'),
    (10.48,12.48,'print','纸上的海'),
    (18.83,20.82,'story','妈妈，边上有条路。'),
    (21.42,23.66,'story','我把这一角抬起来。'),
    (28.38,30.84,'product','拖布外摆 · 最大 123°'),
    (31.52,34.57,'product','沿柜脚，贴边擦拭'),
    (40.62,43.70,'story','好啦，下水吧。'),
]
