#!/bin/bash
# usage: dlx.sh index timestamp jobid ...   (index = picture number in the painting plan)
cd "$(dirname "$0")"; a=()
while [ $# -ge 3 ]; do n=$(python3 -c "
M={3:'2341',4:'1342',5:'1243',6:'2341',7:'1243',8:'2341',9:'1342',10:'1234',11:'2341',12:'1243',13:'1342',14:'1234',15:'2341',16:'1243',17:'132',18:'1234'}
i=$1; o={253:'p05_4',250:'p05_scene',273:'p07_4',300:'thumb1',301:'thumb2',254:'p05_3',204:'p04_scene',205:'p05_scene',207:'p07_scene',217:'p17_scene',218:'p17_2',212:'p12_scene',190:'home',191:'beach',192:'ski'}
print(o.get(i) or f'p{i//10:02d}_'+('scene' if i%10==0 else M[i//10][i%10-1]))"); a+=("$n" "$2" "$3"); shift 3; done
./dl.sh "${a[@]}"
