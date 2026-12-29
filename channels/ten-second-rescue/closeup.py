"""Close-up sheets for the picture check: every painting cut into six large, slightly overlapping pieces, so fingers and toes can be counted.
Usage: python closeup.py <episode dir>        -> <dir>/qa/closeup_<picture>.jpg   (look at EVERY sheet, tick PICTURE CHECK in QA_LIST.md)"""
import sys, os, glob
from PIL import Image
d = sys.argv[1]; os.makedirs(f'{d}/qa', exist_ok=True); fs = sorted(glob.glob(f'{d}/raw/*.jpg'))
for f in fs:
    im = Image.open(f).convert('RGB').resize((2720, 1536)); S = Image.new('RGB', (2010, 1160), 'white')
    for i in range(6):
        x, y = (0, 860, 1720)[i % 3], (0, 636)[i // 3]; S.paste(im.crop((x, y, x + 1000, y + 900)).resize((664, 575)), ((i % 3) * 673, (i // 3) * 585))
    S.save(f'{d}/qa/closeup_{os.path.basename(f)}', quality=88)
print(len(fs), 'close-up sheets')
