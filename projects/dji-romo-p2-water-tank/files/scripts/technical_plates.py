"""Orthographic views from the native assembly. Run with Blender, then with Python + Pillow."""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TMP = Path(tempfile.gettempdir()) / 'romo_p2_metric_views'
TMP.mkdir(exist_ok=True)
SPAN = .568
PIXELS = 720


def render_views():
    import bpy
    from mathutils import Vector
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'model/ROMO-P2-assembly.blend'))
    scene = bpy.context.scene
    robot = bpy.data.objects['RobotRoot']
    station = bpy.data.objects['StationRoot']
    station.location = (0, 0, 0)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.cycles.transparent_max_bounces = 10
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 7
    scene.render.film_transparent = True
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -.27
    scene.world = bpy.data.worlds.new('Neutral orthographic studio')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (.75,.84,.88,1)
    bg.inputs[1].default_value = .32
    def aim(ob, center):
        ob.rotation_euler = (Vector(center) - ob.location).to_track_quat('-Z', 'Y').to_euler()
    def light(position, center, energy, size, size_y, color):
        data = bpy.data.lights.new('Orthographic softbox', 'AREA')
        data.energy, data.shape, data.size, data.size_y, data.color = energy, 'RECTANGLE', size, size_y, color
        ob = bpy.data.objects.new('Orthographic softbox', data)
        scene.collection.objects.link(ob)
        ob.location = position
        aim(ob, center)
    light((-.42,.74,.84),(0,0,.14),16,.54,.67,(1,.95,.88))
    light((.61,-.49,.60),(0,0,.16),17,.18,.68,(.76,.89,1))
    light((-.53,-.46,.33),(0,0,.16),7,.38,.55,(.76,.89,1))
    light((.15,.38,-.40),(0,0,.08),5,.36,.34,(.94,.95,.98))
    camera = bpy.data.cameras.new('Metric orthographic camera')
    cam = bpy.data.objects.new(camera.name,camera)
    scene.collection.objects.link(cam)
    scene.camera = cam
    camera.type = 'ORTHO'
    camera.clip_start, camera.clip_end = .005, 8
    scene.render.resolution_x = scene.render.resolution_y = PIXELS
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    camera.ortho_scale = SPAN
    orientations = {'front':(0,1.5,0),'side':(1.5,0,0),'top':(0,0,1.5)}
    def select(root):
        for item in (station,robot):
            for ob in item.children_recursive:
                if ob.type in ('MESH','CURVE','FONT'):
                    ob.hide_render = item != root
    def shoot(name, center, direction):
        cam.location = Vector(center) + Vector(direction)
        if direction[0] == 0 and direction[1] == 0:
            cam.rotation_euler = (0,0,0)
        else:
            aim(cam, center)
        scene.render.filepath = str(TMP / (name+'.png'))
        bpy.ops.render.render(write_still=True)
    if '--service-only' not in sys.argv:
        for target, root, z in [('robot',robot,.049),('station',station,.22)]:
            select(root)
            scene.frame_set(1)
            for view, direction in orientations.items():
                shoot(target+'-'+view, (0,0,z),direction)
    select(station)
    camera.ortho_scale = .76
    for f in (1,51,97):
        scene.frame_set(f)
        shoot('service-'+str(f),(0,.067,.238),(-.77,1.64,.79))


def compose():
    from PIL import Image, ImageDraw, ImageFont
    fonts = Path('C:/Windows/Fonts')
    def font(size, heavy=False):
        return ImageFont.truetype(str(fonts/('msyhbd.ttc' if heavy else 'msyh.ttc')),size)
    cream = '#f3f3ed'
    ink = '#173d3c'
    muted = '#435c59'
    line = '#a2b0a8'
    accent = '#09716d'
    paper = '#e7ebe6'
    def base(height):
        board = Image.new('RGB',(2220,height),cream)
        return board, ImageDraw.Draw(board)
    def heading(d, title, kicker):
        d.text((74,41),kicker,font=font(25,True),fill=accent)
        d.text((70,77),title,font=font(60,True),fill=ink)
        d.line((74,183,2146,183),fill=line,width=2)
    def panel(board, left, top, filename):
        im = Image.open(TMP/(filename+'.png')).convert('RGBA')
        board.paste(paper,(left,top,left+PIXELS,top+PIXELS))
        board.paste(im,(left,top),im)
    def dim(d, x1, y1, x2, y2, text, color=accent):
        d.line((x1,y1,x2,y2),fill=color,width=2)
        if y1 == y2:
            for x in (x1,x2):
                d.line((x,y1-8,x,y1+8),fill=color,width=2)
            d.text(((x1+x2)/2,y1+6),text,font=font(27,True),anchor='mt',fill=color)
        else:
            for y in (y1,y2):
                d.line((x1-8,y,x1+8,y),fill=color,width=2)
            d.text((x1-10,(y1+y2)/2),text,font=font(25,True),anchor='rm',fill=color)
    scale=PIXELS/(SPAN*1000)
    board,d=base(1960)
    heading(d,'整机尺寸与正投影视图','DJI ROMO P2    /    国行水箱版')
    for i, (slug, name, widths, height) in enumerate([
        ('robot','机器人 CRR2P',(351,351),98),('station','水箱基站 CRB2P',(425,453),440)]):
        top=205+i*808
        for j,(view,cn) in enumerate([('front','正面'),('side','侧面'),('top','顶部')]):
            left=18+732*j
            panel(board,left,top,slug+'-'+view)
            d.text((left+28,top+22),name+'  /  '+cn,font=font(27,True),fill=ink)
            w,dep=widths
            horiz=(w,dep,w)[j]
            vert=(height,height,dep)[j]
            cx,cy=left+360,top+360
            dx,dy=horiz*scale/2,vert*scale/2
            dim(d,cx-dx,cy+dy+16,cx+dx,cy+dy+16,str(horiz))
            if j==0:
                dim(d,cx-dx-16,cy-dy,cx-dx-16,cy+dy,str(vert))
            if j==2:
                dim(d,cx-dx-16,cy-dy,cx-dx-16,cy+dy,str(vert))
    d.line((74,1816,2146,1816),fill=line,width=2)
    d.text((74,1844),'单位 mm。六幅取自同一装配工程的收纳姿态，采用相同正交比例。标注为 DJI 国行公开外廓尺寸。',font=font(29),fill=ink)
    d.text((74,1900),'曲率、壁厚、接缝与装配公差需用实物复核。',font=font(23),fill=muted)
    board.save(ROOT/'model/Dimensional-views.png',optimize=True)
    board,d=base(1210)
    heading(d,'水箱、前盖与洗盘的结构展开','DJI ROMO P2    /    基站结构示意')
    for j,(f,label,explain) in enumerate([(1,'收纳','箱体落座，前盖闭合。'),(51,'提手转起','提手绕各自铰轴向上转动。'),(97,'提箱与洗盘展开','模型中洗盘抬起后移至前方。')]):
        left=18+732*j
        top=298
        panel(board,left,top,'service-'+str(f))
        d.text((left+30,202),label,font=font(33,True),fill=ink)
        d.text((left+29,253),explain,font=font(25),fill=muted)
    d.line((74,1051,2146,1051),fill=line,width=2)
    d.text((74,1074),'同一相机、同一维护骨架从左到右取第 1、51、97 帧；结构可在原工程的 Station_Service_Rig 中查看。',font=font(28),fill=ink)
    d.text((74,1132),'洗盘路径为 CG 结构示意。厂方未公布整盘拆出行程；日常清洁方法见国行用户手册。',font=font(24),fill=muted)
    board.save(ROOT/'model/Service-positions.png',optimize=True)


if __name__=='__main__':
    try:
        import bpy
    except ImportError:
        compose()
    else:
        render_views()
