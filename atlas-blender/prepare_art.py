"""두 독립 3D 데이터 세트의 그림을 인쇄용 해상도에서 같은 방향으로 투영한다."""
from render_proof import render_body, ROOT, OUT, PROJECT
import numpy as np
import json, os
from PIL import Image
# 데이터베이스를 열 때만 원래 압축 파일 경로를 쓴다.
os.chdir(PROJECT.parents[1]/"work"/PROJECT.name)
import atlas
os.chdir(ROOT)
OUT.mkdir(exist_ok=True)
INKS=["#aEB5BB","#C1533D","#1C857A","#BF8328"]
for i in range(2,20):
    layers, ac, _,_ = atlas.data[i]
    atlas.pal=INKS
    if i in (13,14,15):
        ac=(*ac[:4],0)
    if i in atlas.vertical:
        w,h=850,1210
        if i==2:
            ac=((0,-90,772),1530,0)
    elif i in (13,14,15):
        w,h=850,1210
        ac=(ac[0],ac[1]*1.42,*ac[2:])
    else:
        w,h=932,1120
        ac=(ac[0],ac[1]*1.68,*ac[2:])
    A,m=atlas.anatomy(layers,(w,h),ac,i)
    A.save(OUT/f"human-{i:02}.png",compress_level=3)
    B=render_body(i,1440)
    B.save(OUT/f"body-{i:02}.png",compress_level=3)
    coverage=[int((m==k).sum()) for k in range(1,4)]
    print("도판",i,"표본별 색 영역",coverage,flush=True)
