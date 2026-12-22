"""3D 표면에 놓은 경로를 벡터로 다시 투영한 인쇄용 해부 도감."""
from layout import *
from notes import TEXT,NAMES
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab import rl_config
from PIL import Image
import json,math
from pypdf import PdfReader

rl_config.useA85=0
BASE=ROOT.parent
PDF=BASE/"output/pdf/Body-Retopology-Atlas.pdf"
PDF.parent.mkdir(exist_ok=True,parents=True)
for style,file in [("serif","georgiab.ttf"),("regular","segoeui.ttf"),("strong","seguisb.ttf")]:
    fm.registerFont(TTFont(style,str(Path("C:/Windows/Fonts")/file)))
W,H=720,900
paper="#F9F6EF"
ink="#202F39"
mute="#57656B"
rule="#B8C0B9"
tone="#8A482E"
color=["#AE3F30","#006F68","#935C13"]
c=Canvas(str(PDF),pagesize=(W,H),pageCompression=1)
c.setTitle("Surface Anatomy for Edge Flow Design")
c.setAuthor("Body Retopology")
c.setSubject("BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International. Blender Human Base Meshes v1.4.1 / Dan Ulrich, CC0. Orthographic illustrations and independent 3D curves.")
curves=json.loads(VECTORS.read_text(encoding="utf8"))


def font(s):return fm.getFont(s)
def text(x,y,label,size,face="regular",tint=ink,end=False,limit=640):
    assert fm.stringWidth(label,face,size)<=limit+.25,(label,fm.stringWidth(label,face,size),limit)
    c.setFillColor(HexColor(tint))
    c.setFont(face,size)
    (c.drawRightString if end else c.drawString)(x,H-y,label)


def para(x,y,label,width,size,lead,face="regular",tint=ink):
    chunks=[]
    for word in label.split():
        if not chunks or fm.stringWidth(chunks[-1]+" "+word,face,size)>width:
            chunks.append(word)
        else:
            chunks[-1]+=" "+word
    for k,line_ in enumerate(chunks):
        text(x,y+k*lead,line_,size,face,tint,limit=width)
    return len(chunks)


def line(a,b,width=.55,tint=rule):
    c.setStrokeColor(HexColor(tint));c.setLineWidth(width)
    c.line(a[0],H-a[1],b[0],H-b[1])


def dot(x,y,r,tint):
    c.setFillColor(HexColor(tint))
    c.circle(x,H-y,r,stroke=0,fill=1)


def tag(x,y,k,r=8.8):
    dot(x,y,r+1,paper)
    dot(x,y,r,color[k])
    s=str(k+1)
    text(x-fm.stringWidth(s,"Helvetica-Bold",r*1.13)/2,y+r*.397,s,r*1.13,"Helvetica-Bold","#FFFFFF")


def vector(points,thickness,tint):
    p=c.beginPath()
    p.moveTo(points[0,0],H-points[0,1])
    # 인접 표본의 접선을 이용해 베지어 제어점을 배치한다.
    for j,(a,b) in enumerate(zip(points,points[1:])):
        prev=points[j-1] if j else 2*a-b
        nxt=points[j+2] if j+2<len(points) else 2*b-a
        left=a+(b-prev)/6
        right=b-(nxt-a)/6
        p.curveTo(left[0],H-left[1],right[0],H-right[1],b[0],H-b[1])
    c.setLineCap(1);c.setLineJoin(1)
    c.setStrokeColor(HexColor(tint));c.setLineWidth(thickness)
    c.drawPath(p,stroke=1,fill=0)


def image(path,x,y,width,height):
    im=ImageReader(str(path))
    w,h=im.getSize()
    scale=min(width/w,height/h)
    c.drawImage(im,x+(width-w*scale)/2,H-y-(height+h*scale)/2,w*scale,h*scale,mask="auto")


def overlay(i,bx,by,side):
    def conv(data):
        return np.array(data)*side/1000+[bx,by]
    labels=[]
    for k,entry in enumerate(curves[str(i)]):
        routes=[]
        for path in entry["paths"]:
            xyz=np.asarray(path["world"])
            center,scale,rot=matrix(i)
            screen=((xyz-center)@rot.T)[:,:2]*1000/scale+500
            assert np.max(np.abs(screen-path["screen"]))<.002
            curve=conv(screen)
            pts=curve[np.unique(np.r_[np.arange(0,len(curve),4),len(curve)-1])]
            vector(pts,2.7,"#F4EFE3")
            vector(pts,1.65,color[k])
            routes.append(curve)
        p=conv(entry["label"])
        side_sign=1 if entry["label"][0]>500 else -1
        anchor=np.array([bx+side+11 if side_sign>0 else bx-11,p[1]])
        # 선분 끝 근처의 표지점을 고르고 양쪽 바깥 여백까지 인출한다.
        pool=np.concatenate([r[1:-1] for r in routes if len(r)>2])
        d=np.linalg.norm(pool-p,axis=1)+.5*np.abs(pool[:,1]-p[1])
        tip=pool[d.argmin()]
        labels.append([anchor,tip,k,side_sign])
    for sign in (-1,1):
        last=by+3
        for a,b,k,side_key in sorted(labels,key=lambda row:row[0][1]):
            if side_key==sign:
                a[1]=max(a[1],last)
                last=a[1]+28
    for a,b,k,sg in labels:
        l=np.array([a[0]-sg*16,a[1]])
        end=np.array([b[0]+sg*10,b[1]])
        for w,cl in [(2.2,paper),(.78,color[k])]:
            line(a,l,w,cl);line(l,end,w,cl);line(end,b,w,cl)
        dot(b[0],b[1],3.1,paper);dot(b[0],b[1],1.95,color[k])
        tag(a[0],a[1],k)


def plate(i):
    name,eng,angle,abstract,read,design,move=TEXT[i]
    section=eng
    c.setFillColor(HexColor(paper))
    c.rect(0,0,W,H,stroke=0,fill=1)
    label=f"plate{i}"
    c.bookmarkPage(label)
    c.addOutlineEntry(f"{i-1:02}   {name}",label,level=0)
    text(41,39,"SURFACE ANATOMY",11,"Helvetica-Bold",tone)
    text(175,39,"A guide to edge flow design",10.3,"strong",mute)
    text(679,39,f"{section}     /     {i-1:02}   ·   18",10.5,"strong",tone,True)
    line((41,53),(679,53),.8,ink)
    text(39,111,name,36,"serif",ink,limit=418)
    text(679,108,f"Plate {i-1:02}",16,"Times-Italic",tone,True,180)
    count=para(42,143,abstract,638,13.3,19,tint=mute)
    assert count<=2
    text(43,191,"A",12,"Helvetica-Bold",tone)
    text(60,191,"Anatomical structures",12,"strong")
    text(308,191,"B",12,"Helvetica-Bold",tone)
    text(325,191,"Surface guides",12,"strong")
    text(677,191,angle,10,"regular",mute,True)
    image(OUT/f"human-{i:02}.png",41,207,232,351)
    image(OUT/f"body-{i:02}.png",308,206,352,352)
    overlay(i,308,206,352)
    line((41,577),(679,577),.5)
    for j,s in enumerate(NAMES[i]):
        u=54+214*j
        tag(u,602,j,9.25)
        text(u+17,607,s,13.3,"strong",ink,limit=175)
    line((41,626),(679,626),.8,ink)
    for j,s in enumerate((read,design,move)):
        y0=[657,713,788][j]
        text(43,y0,("Observation","Edge flow design","Pose check")[j],12.1,"strong",tone,limit=113)
        rows=para(167,y0,s,507,12.9,19.5,"regular",ink)
        assert rows<=([2,3,2][j]),(i,j,rows)
    line((41,836),(679,836),.55)
    text(42,854,"A  BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International",8.1,"Helvetica",mute)
    text(42,869,"B  Blender Studio · Human Base Meshes 1.4.1 · Body Female - Realistic · Dan Ulrich · CC0",8.1,"Helvetica",mute)
    text(678,862,"Curves indicate surface direction.",8.4,"regular",mute,True,220)
    c.linkURL("https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html",(41,41,453,55),relative=0)
    c.linkURL("https://www.blender.org/download/demo-files/",(41,25,451,41),relative=0)
    c.showPage()


for page in range(2,20):
    plate(page)
c.save()
book=PdfReader(str(PDF))
assert len(book.pages)==18 and len(book.outline)==18
for i,page in enumerate(book.pages,2):
    body=page.extract_text()
    assert TEXT[i][0] in body and "Edge flow design" in body
    assert len(page.get_contents().get_data().split(b" c\n"))>10
print("인쇄용 18장 · 본문, 목차, 벡터 경로 확인",PDF)
