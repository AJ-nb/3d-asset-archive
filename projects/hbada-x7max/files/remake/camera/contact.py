from pathlib import Path
from PIL import Image, ImageDraw
root=Path(__file__).resolve().parents[1]/'plates'
for tag,width,height,cols in [('wide',320,180,4),('tall',154,274,8)]:
 files=sorted(root.glob(tag+'-???.jpg'))
 sheet=Image.new('RGB',(cols*width,((len(files)+cols-1)//cols)*(height+18)),'#101822')
 draw=ImageDraw.Draw(sheet)
 for i,file in enumerate(files):
  x=i%cols*width
  y=i//cols*(height+18)
  sheet.paste(Image.open(file).resize((width,height),Image.Resampling.LANCZOS),(x,y))
  draw.text((x+5,y+height),file.stem,fill='white')
 sheet.save(root/(tag+'-proof.jpg'),quality=92)

