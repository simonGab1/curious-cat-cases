import sys
from PIL import Image
n=sys.argv[2:];S=Image.new('RGB',(700*len(n),1240))
for i,x in enumerate(n):S.paste(Image.open(f'raw/{x}.jpg').resize((695,1231)),(i*700,0))
S.save(sys.argv[1],quality=90)
