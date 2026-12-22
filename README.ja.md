# Body Retopology

[English](README.md) · [한국어](README.ko.md) · **日本語** · [简体中文](README.zh-CN.md)

Blenderでキャラクターの体形に合わせてエッジフローを設計し、シルエットやハイライトの流れ、関節を曲げたときの変形を比較できるツールです。

<table>
  <tr><th width="50%">v8 · アーティストが設計し、AIが補助</th><th width="50%">v10 · AIが設計し、アーティストが確認・修正</th></tr>
  <tr>
    <td><img src="docs/cards/planv8.png" alt="v8 · 肩甲骨から腰、骨盤にかけてのエッジフローを斜め後ろから見た図" width="100%"></td>
    <td><img src="docs/cards/planv10.png" alt="v10 · 肩甲骨から腰、骨盤にかけてのエッジフローを斜め後ろから見た図" width="100%"></td>
  </tr>
</table>

<sub>Torso Retopology R&amp;D · 6.3 Astra · 同じ素体を斜め後ろから見た図です。肩甲骨から脇腹、骨盤へと続くエッジを比べてください。</sub>

## このツールを使う理由

関節の曲がり方や体のボリュームを考慮したトポロジーの組み方には、多くのアーティストが培ってきた定石があります。それでも体形が変わるたびに、エッジをどこで曲げ、どのくらいの間隔でつなぐかを調整する作業には時間がかかります。

Body Retopology は、素体の曲率や断面、複数の角度から見たシルエットを解析し、3D空間上にエッジフローの候補を生成します。計算中は別の作業を進められます。結果が出たら、体の構造やシェーディング、リグで動かしたときの変形を見ながら、採用するラインを選んで整えます。

## 2通りの始め方

**スカルプトから解析する**  
ハイポリの素体だけで始められます。体の幅が変わる位置や表面の起伏、斜めから見たときに現れる輪郭をたどって候補を探します。3Dガイドを自分で描くこともできます。

**アーティストの作例を使う**  
理想のエッジフローを持つメッシュやガイドカーブを指定します。分岐や合流のつながりを保ちながら、新しい素体の表面に沿うように調整します。移動量が大きい箇所や、近くの別の面に移った可能性のある箇所を優先して確認できます。

## 腰から臀部にかけてのハイライト

同じカメラと照明で、腰から臀部の上部へと続く明るい帯を見比べてください。v10では、帯の下半分で細かなうねりが減っています。

<table>
  <tr><th width="50%">v8</th><th width="50%">v10</th></tr>
  <tr>
    <td><img src="docs/cards/studio_v8.png" alt="v8 · 同じ照明のもとで見た腰から臀部上部にかけてのハイライト" width="100%"></td>
    <td><img src="docs/cards/studio_v10.png" alt="v10 · 同じ照明のもとで見た腰から臀部上部にかけてのハイライト" width="100%"></td>
  </tr>
</table>

<sub>Blender EEVEE · 斜め後方143° · 原型に対する局所的な輝度誤差（RMS）は2.82から2.19に低下。測定範囲の下半分では誤差が減り、上半分では増えました。</sub>

## 面の密度をどう変えたか

胸と背中上部の面数を減らし、肋骨の下から骨盤にかけてのつながりを細かくしました。正面から見た胸郭の下のカーブと、下腹部から両脚へ分かれるエッジの流れにご注目ください。

<table>
  <tr><th width="50%">v8</th><th width="50%">v10</th></tr>
  <tr>
    <td><img src="docs/cards/facev8.png" alt="v8 · トルソーを正面から見たワイヤーフレームと主なエッジの流れ" width="100%"></td>
    <td><img src="docs/cards/facev10.png" alt="v10 · トルソーを正面から見たワイヤーフレームと主なエッジの流れ" width="100%"></td>
  </tr>
</table>

<sub>トルソーの総面数 2,686 → 2,942 · 8方向の平均シルエット誤差 0.1345 → 0.0781 mm · 全身の三角形換算数 12,660 → 13,056</sub>

<details>
<summary>比較時の測定条件と元データ</summary>

トルソーの研究開発を紹介した投稿シリーズで使用した画像と測定値です。v8ではアーティストがAIを活用しながらエッジフローを設計しました。v10ではAIの設計案をアーティストが確認し、修正方針を指示しました。この比較は当時の2つの作例を対象としています。本ツールの2つの入力方式の性能差を測ったものではありません。

いずれも静止したTポーズです。トルソーの面数は、面の中心が正中線から左右90 mm以内、高さ535～805 mmの範囲にあるものを集計しました。v10のトルソーは四角面2,926枚と三角面16枚です。輪郭は、腕が重ならない421か所の高さで8方向から測定しました。

ハイライトは両モデルの同じ範囲で比較しました。全体の輝度誤差は法線の設定によって変わります。保存時の設定では、法線を転送したv8の8方向の平均絶対誤差は1.04、メッシュの標準法線を使ったv10は1.47でした。両方とも標準法線にそろえると、それぞれ1.61と1.47でした。この作例では、リグによる変形やGPU負荷は測定していません。

[v8の局所ヒートマップ](docs/cards/ripple_v8.png) · [v10の局所ヒートマップ](docs/cards/ripple_v10.png) · [全32項目の測定表](docs/cards/measurements.ja.csv)

</details>

## 使い方

[表面解剖学図鑑](body-retopology/references/anatomy/index.html)では、[Blender公式の素体](https://www.blender.org/download/demo-files/)の表面に直接描いた3Dカーブを確認できます。[編集用のBlenderファイル](body-retopology/references/anatomy/Body-Surface-Atlas.blend)でシーンを選ぶと、部位ごとのカメラとベジエカーブが表示されます。[PDF版](body-retopology/references/anatomy/Body-Retopology-Atlas.pdf) · [出典とクレジット](body-retopology/references/anatomy/Sources.md)

設計と検証は[Body Retopology スキル](body-retopology/SKILL.md)で行います。[内蔵のQuadLoomフォーク](body-retopology/vendor/quadloom/GUIDE.md)が、エッジ列の移動や面を一列ずつつなぐ編集を補助します。形状の解析、作例のフィッティング、設計、部位ごとの検証は個別に実行できます。

[導入と実行手順](body-retopology/references/run.md) · [入力方式](body-retopology/references/proposals.md) · [解剖・シェーディング・変形のチェック](body-retopology/references/edge-flow.md) · [QuadLoomのMITライセンス](body-retopology/vendor/quadloom/LICENSE)

## 今後の目標

衣装のカットラインに沿って必要な部分だけを組み直す、局所的なリトポロジーに対応する予定です。同じ素体をさまざまな衣装に合わせる際の繰り返し作業を減らすことを目指しています。
