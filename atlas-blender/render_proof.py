"""수치 기준점을 읽기 위한 같은 시점의 표면 도판."""
from layout import *
import os, sys
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(PROJECT))
import render
os.chdir(ROOT)


def render_body(i,sz=1000):
    take=select(i,centers)
    tri=t[take].astype("i")
    data=np.column_stack((tri,np.zeros(len(tri),dtype="i")))
    # 단색의 무광 모형에 부드러운 그림자를 준다.
    im,ids,p=render.render(v,n,data,[[156,178,186]],(sz,sz),CAMS[i])
    return im


def overview(ids,tag):
    side=348
    p=Image.new("RGB",(side*3,(side+30)*((len(ids)+2)//3)),"#f7f4ed")
    d=ImageDraw.Draw(p)
    ft=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",13)
    for k,i in enumerate(ids):
        x,y=(k%3)*side,(k//3)*(side+30)
        img=render_body(i,side)
        p.paste(img,(x,y+23),img.getchannel("A"))
        d.text((x+4,y),f"{i:02}",font=ft,fill='#162f43')
        for index in range(1,10):
            xy=round(index*side/10)
            d.line((x+xy,y+23,x+xy,y+23+side),fill="#8fadc0",width=1)
            d.line((x,y+23+xy,x+side,y+23+xy),fill="#8fadc0",width=1)
            d.text((x+xy-4,y+3),str(index),font=ft,fill="#516079")
        d.rectangle((x,y+23,x+side-1,y+side+22),outline="#435c6a")
    p.save(ROOT/f"surface-{tag}.png")


src=np.load(ROOT/"realistic.npz")
v,n,t=src["v"],src["n"],src["t"]
centers=v[t].mean(1)
if __name__=="__main__":
    overview(list(range(2,11)),1)
    overview(list(range(11,20)),2)
