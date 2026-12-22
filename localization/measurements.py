"""측정값 문자열은 보존하고 필드명과 단위만 현지화한다."""
from pathlib import Path
import csv

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/"docs/cards"
SOURCE=FOLDER/"measurements.ko.csv"
labels="""범위|Region|対象範囲|范围
항목|Metric|測定項目|测量项目
단위|Unit|単位|单位
차이 (v10 - v8)|Change (v10 - v8)|差分（v10 - v8）|差值（v10 - v8）
v8 대비 변화 (%)|Change from v8 (%)|v8比の変化率（%）|相对 v8 的变化（%）
추가 토르소 100면당 차이|Change per 100 added torso faces|トルソー100面追加あたりの差分|躯干每增加 100 个面的变化
추가 전신 100트라이당 차이|Change per 100 added full-body triangle equivalents|全身の三角形換算数100増加あたりの差分|全身每增加 100 个等效三角面的变化
전신|Full body|全身|全身
토르소|Torso|トルソー|躯干
개|count|個|个
정점|Vertices|頂点数|顶点数
엣지|Edges|辺数|边数
사각면|Quads|四角面数|四边面数
삼각면|Triangles|三角面数|三角面数
전체 면|Total faces|総面数|总面数
삼각형 환산|Triangle equivalents|三角形換算数|折合三角面数
가슴과 등 상단 면 수|Chest and upper back faces|胸部と背中上部の面数|胸部与上背部面数
갈비와 허리 면 수|Ribs and waist faces|肋骨周辺と腰部の面数|肋骨周围与腰部面数
복부와 골반 면 수|Abdomen and pelvis faces|腹部と骨盤の面数|腹部与骨盆面数
8방향 합산|Eight directions combined|8方向の全サンプル|8 个方向合计
실루엣 오차 평균|Mean silhouette error|平均シルエット誤差|平均轮廓误差
실루엣 오차 95백분위|95th percentile silhouette error|シルエット誤差の95パーセンタイル|轮廓误差第 95 百分位数
윤곽 정면 0°|Front outline 0°|正面の輪郭 0°|正面轮廓 0°
윤곽 앞 사선 45°|Front three-quarter outline 45°|斜め前の輪郭 45°|前侧斜视轮廓 45°
윤곽 측면 90°|Side outline 90°|側面の輪郭 90°|侧面轮廓 90°
윤곽 뒤 사선 135°|Rear three-quarter outline 135°|斜め後ろの輪郭 135°|后侧斜视轮廓 135°
밝기 평균 절대 오차|Mean absolute brightness error|輝度の平均絶対誤差|亮度平均绝对误差
8방향 평균|Eight-view mean|8方向平均|8 个视角的平均值
저장 법선 밝기 평균 절대 오차|Mean absolute brightness error with saved normals|保存時の法線での輝度の平均絶対誤差|使用保存法线时的亮度平均绝对误差
기본 법선 밝기 평균 절대 오차|Mean absolute brightness error with mesh normals|標準法線での輝度の平均絶対誤差|使用默认法线时的亮度平均绝对误差
반사광 표시 영역|Highlight sample|ハイライト測定範囲|高光采样区域
반사광 상반부|Upper half of highlight sample|ハイライト測定範囲の上半分|高光采样区域上半部
반사광 하반부|Lower half of highlight sample|ハイライト測定範囲の下半分|高光采样区域下半部
하이폴 대비 국소 밝기 오차 RMS|Local brightness error against the high-poly reference (RMS)|ハイポリとの差に基づく局所輝度誤差（RMS）|相对于高模的局部亮度误差（RMS）"""

def build():
    with SOURCE.open("r",encoding="utf-8-sig",newline="") as f:
        source=list(csv.reader(f))
    assert len(source)==33
    for idx,code in enumerate(("","ja.","zh-CN."),1):
        trans={row[0]:row[idx] for row in [s.split("|") for s in labels.splitlines()]}
        result=[[trans.get(c,c) for c in row] for row in source]
        assert all(row[3:]==original[3:] for row,original in zip(result[1:],source[1:]))
        assert not any('가'<=x<='힣' for row in result for word in row for x in word)
        dest=FOLDER/("measurements."+code+"csv")
        with dest.open("w",encoding="utf-8-sig",newline="") as f:
            csv.writer(f).writerows(result)
        print("측정값 대조 완료",dest.name,len(result)-1)

if __name__=="__main__":
    build()
