"""Orthographic observations of the two actual assemblies, in their working orientation.
blender -b -P build/elevations.py ; python build/elevations.py --compose
"""
import math
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
BUILDS=BASE/"work"/"elevations"
VIEWS=(("front",(0,-1,0)),("right",(-1,0,0)),("rear",(0,1,0)),
       ("left",(1,0,0)),("top",(0,0,1)),("underside",(0,0,-1)))


def render():
    import bpy
    from mathutils import Vector
    sys.path.insert(0,str(BASE/"build"))
    import studio
    BUILDS.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(BASE/"model/ROMO-P2-V3.blend"))
    s,robot,dock=studio.scene_info()
    studio.gpu()
    s.frame_set(1)
    for m in list(s.timeline_markers):s.timeline_markers.remove(m)
    for ob in (robot,dock,*studio.find_toe(dock)):
        ob.animation_data_clear()
        ob.hide_render=False
    # The studio floor curves up behind the product. Its keyed render switch
    # would otherwise put that cove between the object and the rear camera.
    floor=bpy.data.objects["Stage | continuous sweep"]
    floor.animation_data_clear()
    floor.hide_render=True
    floor.visible_camera=False
    s.render.film_transparent=True
    s.render.image_settings.file_format="PNG"
    s.render.image_settings.color_mode="RGBA"
    s.render.resolution_x,s.render.resolution_y=880,640
    s.cycles.samples=50
    inspector=studio.light("Inspection | soft frontal return",(0,0,1),(0,0,0),(.65,.46),6,(.95,.97,1.))
    for name,active,other,height,span in (("CRR2P",robot,dock,.049,.56),("CRB2P",dock,robot,.22,.71)):
        active.location=(0,0,0)
        active.rotation_euler=(0,0,0)
        other.location=(5,5,0)
        for view,direction in VIEWS:
            target=Vector((0,0,height))
            eye=target+Vector(direction)*2
            up=(0,0,math.pi) if view=="top" else (math.pi,0,0) if view=="underside" else None
            camera=studio.camera(name+" "+view,eye,target,span,up)
            inspector.location=target+Vector(direction)*.76+Vector((.07,-.09,.06))
            studio.aim(inspector,target)
            s.camera=camera
            s.render.filepath=str(BUILDS/f"{name}-{view}.png")
            bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(camera,do_unlink=True)


def compose():
    from PIL import Image,ImageDraw,ImageFont
    fontpaths=[Path("C:/Windows/Fonts/segoeui.ttf"),Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")]
    font=next((str(p) for p in fontpaths if p.is_file()),None)
    def face(size):return ImageFont.truetype(font,size) if font else ImageFont.load_default(size=size)
    for name,label in (("CRR2P","Robot"),("CRB2P","Water tank station")):
        board=Image.new("RGB",(1964,1100),"#e5e8ea")
        draw=ImageDraw.Draw(board)
        draw.text((43,23),f"{label}   /   {name}",fill="#202d36",font=face(42))
        draw.text((1540,39),"ROMO P2   /   V3",fill="#4d5c65",font=face(26))
        for i,(view,_) in enumerate(VIEWS):
            x=36+(i%3)*638
            y=100+(i//3)*482
            image=Image.open(BUILDS/f"{name}-{view}.png").convert("RGBA")
            mask=image.getchannel('A').point(lambda a:255 if a>24 else 0)
            box=mask.getbbox()
            assert box is not None,(name,view,'empty product')
            assert (box[2]-box[0])>.30*image.width and (box[3]-box[1])>.14*image.height,(name,view,box)
            assert mask.getpixel((0,0))==0 and mask.getpixel((image.width-1,image.height-1))==0,(name,view,'stage in frame')
            image.thumbnail((625,410),Image.Resampling.LANCZOS)
            panel=Image.new("RGBA",(623,412),"#d6dcdf")
            panel.alpha_composite(image,((panel.width-image.width)//2,(panel.height-image.height)//2))
            board.paste(panel.convert("RGB"),(x,y))
            caption="Front  /  cartridges installed" if name=="CRB2P" and view=="front" else view.capitalize()
            draw.text((x+8,y+418),caption,font=face(25),fill="#263640")
        board.save(BASE/"qa"/(name+"-elevations.jpg"),quality=94,subsampling=0)


if __name__=="__main__":
    if "--compose" in sys.argv:compose()
    else:render()
