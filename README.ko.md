# Body Retopology

[English](README.md) · **한국어** · [日本語](README.ja.md) · [简体中文](README.zh-CN.md)

Blender에서 캐릭터의 체형에 맞춰 엣지 플로우를 설계하고, 실루엣과 반사광의 흐름, 관절을 구부렸을 때의 변형을 비교하는 도구입니다.

<table>
  <tr><th width="50%">v8 · 아티스트 설계 + AI 보조</th><th width="50%">v10 · AI 설계 + 아티스트 검토·보정</th></tr>
  <tr>
    <td><img src="docs/cards/planv8.png" alt="v8의 견갑골과 옆구리, 골반을 지나는 엣지 플로우를 뒤 사선에서 본 모습" width="100%"></td>
    <td><img src="docs/cards/planv10.png" alt="v10의 견갑골과 옆구리, 골반을 지나는 엣지 플로우를 뒤 사선에서 본 모습" width="100%"></td>
  </tr>
</table>

<sub>Torso Retopology R&amp;D · 6.3 Astra · 같은 소체에서 견갑골 아래부터 옆구리와 골반으로 이어지는 엣지 흐름을 비교해 보세요.</sub>

## 왜 이 도구를 사용하나요?

많은 아티스트의 경험과 연구를 통해 관절이 자연스럽게 접히고 몸의 볼륨이 유지되도록 토폴로지를 설계하는 방법은 상당 부분 정립됐습니다. 그래도 체형이 달라질 때마다 엣지가 어느 지점에서 방향을 바꾸고, 어떤 간격으로 이어져야 할지 조정하는 데는 여전히 시간이 많이 듭니다.

Body Retopology는 소체의 곡률과 단면, 여러 각도에서 본 실루엣을 분석해 3D 엣지 플로우 후보를 제안합니다. 계산이 진행되는 동안 아티스트는 다른 작업에 집중할 수 있습니다. 결과가 나오면 캐릭터의 해부학적 특징과 셰이딩, 리깅 시 예상되는 변형을 고려해 경로를 고르고 다듬습니다.

## 두 가지 시작 방법

**원형에서 시작하기**  
하이폴 소체만 있으면 됩니다. 몸의 폭이 달라지는 지점, 표면의 능선과 골, 비스듬히 볼 때 드러나는 윤곽을 따라 경로를 찾습니다. 직접 3D 가이드를 그려 설계할 수도 있습니다.

**아티스트의 샘플에서 시작하기**  
원하는 엣지 플로우가 있다면 메시나 가이드 곡선을 샘플로 지정합니다. 경로가 갈라지고 다시 만나는 구조를 유지하면서 새 소체의 표면에 맞춥니다. 이동 거리가 크거나 가까운 다른 면에 붙었을 가능성이 있는 지점은 따로 표시합니다.

## 허리에서 둔부로 이어지는 반사광

카메라와 조명을 고정하고 허리 아래에서 둔부 위쪽으로 이어지는 밝은 띠를 비교했습니다. v10에서는 띠의 아래쪽에서 보이던 셰이딩의 우글거림이 줄었습니다.

<table>
  <tr><th width="50%">v8</th><th width="50%">v10</th></tr>
  <tr>
    <td><img src="docs/cards/studio_v8.png" alt="같은 조명에서 본 v8 허리 아래와 둔부 위쪽의 반사광" width="100%"></td>
    <td><img src="docs/cards/studio_v10.png" alt="같은 조명에서 본 v10 허리 아래와 둔부 위쪽의 반사광" width="100%"></td>
  </tr>
</table>

<sub>Blender EEVEE · 뒤 사선 143° · 하이폴 대비 국소 밝기 오차(RMS) 2.82 → 2.19 · 측정 영역의 아래쪽에서는 오차가 줄고 위쪽에서는 늘었습니다.</sub>

## 면을 더한 곳과 덜어낸 곳

가슴과 등 상부의 면을 줄이고 늑골 아래부터 골반까지는 엣지를 더 촘촘히 배치했습니다. 정면에서 흉곽 아래를 감싸는 곡선과 하복부에서 양쪽 다리로 갈라지는 흐름을 살펴보세요.

<table>
  <tr><th width="50%">v8</th><th width="50%">v10</th></tr>
  <tr>
    <td><img src="docs/cards/facev8.png" alt="정면에서 본 v8 토르소의 면 구성과 주요 엣지 경로" width="100%"></td>
    <td><img src="docs/cards/facev10.png" alt="정면에서 본 v10 토르소의 면 구성과 주요 엣지 경로" width="100%"></td>
  </tr>
</table>

<sub>토르소 면 수 2,686 → 2,942 · 8방향 평균 실루엣 오차 0.1345 → 0.0781 mm · 전신 삼각형 환산 12,660 → 13,056</sub>

<details>
<summary>카드뉴스의 측정 조건과 원자료 보기</summary>

토르소 R&amp;D 카드뉴스에 사용한 원본 렌더와 측정값입니다. v8은 아티스트가 엣지 플로우를 설계하고 AI의 도움을 받았습니다. v10은 AI가 설계안을 만들고 아티스트가 검토해 보정 방향을 정했습니다. 이 비교는 당시 두 작업본의 차이를 보여 줍니다. 도구의 두 가지 입력 방식에 따른 성능 차이는 별도로 측정하지 않았습니다.

두 모델 모두 정지 상태의 T 포즈에서 측정했습니다. 토르소는 면의 중심이 정중선에서 좌우 90 mm 이내이고 높이가 535~805 mm인 영역으로 정했습니다. v10 토르소에는 쿼드 2,926개와 삼각형 16개가 들어갑니다. 실루엣은 팔에 가리지 않는 421개 높이에서 8방향으로 측정했습니다.

반사광은 두 모델의 같은 영역에서 비교했습니다. 전체 밝기 오차는 법선 설정에 따라 달라집니다. 저장본에서 전사 법선을 사용한 v8의 8방향 평균 절대 오차는 1.04, 기본 법선을 사용한 v10은 1.47이었습니다. 두 모델 모두 기본 법선으로 맞췄을 때는 각각 1.61과 1.47이었습니다. 이 사례에서는 리깅 후 변형이나 GPU 부하를 측정하지 않았습니다.

[v8 국소 히트맵](docs/cards/ripple_v8.png) · [v10 국소 히트맵](docs/cards/ripple_v10.png) · [전체 측정표 32개 항목](docs/cards/measurements.ko.csv)

</details>

## 사용 방법

[표면 해부학 도감](body-retopology/references/anatomy/index.html)에서 [Blender 공식 바디 모델](https://www.blender.org/download/demo-files/)의 표면을 따라 그린 3D 곡선을 살펴볼 수 있습니다. [편집용 Blender 도감](body-retopology/references/anatomy/Body-Surface-Atlas.blend)에서 장면을 고르면 해당 부위의 카메라와 베지어 곡선이 표시됩니다. [PDF로 읽기](body-retopology/references/anatomy/Body-Retopology-Atlas.pdf) · [자료 출처](body-retopology/references/anatomy/Sources.md)

[Body Retopology 스킬](body-retopology/SKILL.md)이 설계와 검수를 맡습니다. [내장 QuadLoom 포크](body-retopology/vendor/quadloom/GUIDE.md)는 엣지 경로를 옮기거나 면을 한 줄씩 잇는 편집을 보조합니다. 원형 분석, 샘플을 새 표면에 맞추는 작업, 엣지 플로우 설계, 부위별 검수는 각각 따로 실행할 수 있습니다.

[시작 및 실행 방법](body-retopology/references/run.md) · [두 가지 분석 방법](body-retopology/references/proposals.md) · [해부학·셰이딩·변형 검수 기준](body-retopology/references/edge-flow.md) · [QuadLoom MIT 라이선스](body-retopology/vendor/quadloom/LICENSE)

## 다음 목표

의상의 커팅 라인에 맞춰 필요한 부위만 다시 연결하는 국소 리토폴로지로 확장할 계획입니다. 하나의 베이스 바디를 여러 의상에 맞게 재구성할 때 반복되는 작업을 줄이는 것이 목표입니다.
