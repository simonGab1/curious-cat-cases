#!/bin/bash
# get.sh name url  -> raw/name.jpg
curl -sf -o /tmp/g_$1.png "$2" && python3 -c "
from PIL import Image;im=Image.open('/tmp/g_$1.png').convert('RGB');im.save('$(dirname $(readlink -f $0))/raw/$1.jpg',quality=93);print('$1',im.size)"
