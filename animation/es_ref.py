from pathlib import Path
from PIL import Image,ImageDraw
src=Path('pack/img/Espeon')
names=['shime3','shime3b','shime3c','shime3d','shime3e','shime3f','shime11','shime11b','shime11c','shime11d','shime11e','shime11a','stretch1','stretch2','stretch3','stretch4','stretch5','stretch6']
if __name__=='__main__':
 board=Image.new('RGB',(1100,510),'#f5f2eb')
 for i,n in enumerate(names):
  im=Image.open(src/(n+'.png')).convert('RGBA')
  x=i%6*182;y=i//6*170
  board.paste(im,(x,y),im); ImageDraw.Draw(board).text((x+5,y+144),n,fill='black')
  print(n,im.size,im.getbbox())
 board.save('work/es-ref.png')
