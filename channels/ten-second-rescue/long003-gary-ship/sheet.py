import cv2,sys,numpy as np
ims=[cv2.resize(cv2.imread(f'raw/{n}.jpg'),(760,428),interpolation=cv2.INTER_AREA) for n in sys.argv[2:]]
for i,n in zip(ims,sys.argv[2:]): cv2.putText(i,n,(8,30),0,1,(0,255,255),3)
c=2 if len(ims)<=4 else 3
while len(ims)%c: ims.append(np.zeros_like(ims[0]))
cv2.imwrite(sys.argv[1],np.vstack([np.hstack(ims[i:i+c]) for i in range(0,len(ims),c)]),[1,84])
