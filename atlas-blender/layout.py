"""공식 바디를 직교 투영한다. 도해에 필요한 부위만 카메라에서 분리하고 원본은 바꾸지 않는다."""
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'plates'
PROJECT=ROOT.parents[1]/"video-pipeline/projects/body-atlas"
VECTORS=ROOT/"curves.json"
CAMS={
    2:((0,-22,888),1570,0,0,0),
    3:((0,-19,1362),268,23,0,0),
    4:((0,-51,1324),393,0,14,0),
    5:((158,12,1282),267,27,16,0),
    6:((155,6,1209),240,35,-22,0),
    7:((0,-57,1212),378,8,2,0),
    8:((0,23,1244),433,180,0,0),
    9:((0,-70,1031),369,0,0,0),
   10:((60,-36,1000),348,64,0,0),
   11:((0,-36,878),422,19,0,0),
   12:((0,41,851),434,166,0,0),
   13:((204,17,1199),264,5,0,18),
   14:((234,26,1060),195,172,0,-24),
   15:((290,-3,959),263,12,0,26),
   16:((101,-5,591),324,-19,0,0),
   17:((104,-5,499),258,0,0,0),
   18:((105,1,492),256,180,0,0),
   19:((119,17,325),345,149,0,0)}


def rotation(az,el=0,roll=0):
    a,b,c=np.radians([az,el,roll])
    ca,cb,cc=np.cos([a,b,c])
    sa,sb,sc=np.sin([a,b,c])
    return np.array([[cc,-sc,0],[sc,cc,0],[0,0,1]])@np.array([[ca,sa,0],[sa*sb,-ca*sb,-cb],[sa*cb,-ca*cb,sb]])


def select(i,center):
    x,y,z=center.T
    return np.ones(len(x),bool)


def matrix(i):
    pos,scale,*angles=CAMS[i]
    return np.asarray(pos,dtype=float),scale,rotation(*angles)
