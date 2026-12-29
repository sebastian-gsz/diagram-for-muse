# diagram-for-muse

[![License](https://img.shields.io/github/license/sebastian-gsz/diagram-for-muse)](../LICENSE)

[English](README.en.md) | [Español](README.es.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | **한국어**

실제 브랜드 로고, 레이블이 있는 그룹 상자, 직교 화살표를 사용한 클라우드 아키텍처 / 스택 / 시스템 / 인프라 다이어그램 — [caru-ini/stack-diagram](https://github.com/caru-ini/stack-diagram)(MIT)을 Muse용으로 개작한 것입니다.

> **저장소 구조.** 스킬은 [`diagram-for-muse/`](../diagram-for-muse/SKILL.md) 하위 디렉터리에 있습니다(`SKILL.md`, `scripts/`, `assets/`, `references/`가 그곳에 있습니다). 저장소 루트에는 이 README, `CHANGELOG.md`, `CONTRIBUTING.md`, `LICENSE`, 언어별 전체 README가 있는 `docs/` 디렉터리, 그리고 스킬 자체로 만든 다이어그램이 있는 `examples/` 디렉터리가 있습니다. 스킬을 설치하려면 아래 설명대로 해당 하위 디렉터리만 복사하세요.

## stack-diagram과 비교한 변경 사항

| 영역 | 원본 | 이 개작판 |
|---|---|---|
| 주요 제공 형식 | 자체 완결형 HTML, 로컬 렌더링을 통한 PNG | **HTML 자체를 Muse artifact/widget으로** — PNG 없이 사용자가 다이어그램을 직접 봅니다 |
| PNG | Playwright + Chromium가 필수인 `render_png.py` | **Muse 자체 브라우저**로 빌드된 HTML의 스크린샷(주요 방법). `render_png.py`는 **선택적 대체 수단**일 뿐입니다 |
| SVG | —(없었음) | **`diagram-for-muse/scripts/to_svg.py`** 가 빌드된 HTML을 독립형 SVG로 변환합니다(라이트 테마, 표준 라이브러리만 사용) |
| 설치 요구 사항 | Python 3.9+ **및 Playwright + Chromium**(약 700MB) | `build.py` / `fetch_icons.py` / `share.py`에는 **Python 3.9+만, 표준 라이브러리**로 충분합니다 |
| draw.io | Playwright가 필요한 `to_drawio.py` | 동일한 스크립트. **선택 사항이며 Muse 경로에서는 테스트되지 않았습니다.** 사용할 경우에만 Playwright가 필요합니다 |
| 아이콘 | svgl → devicon → gilbarbara(jsDelivr) | 동일한 체인에 미러가 추가되었습니다. Lucide용 **unpkg**(`unpkg.com/lucide-static/...`)와 gilbarbara/logos용 **raw.githubusercontent.com**. 일부 호스트에서 jsDelivr가 차단되기 때문입니다 |
| 삭제된 항목 | — | 삭제된 스크립트는 없습니다. `render_png.py`, `to_drawio.py`, `share.py`는 유지되며 선택 사항으로 표시됩니다 |

## 그대로 사용할 수 있는 부분(개작 불필요)

- `diagram-for-muse/scripts/build.py` — 글꼴과 아이콘을 data URI로 HTML에 삽입합니다
- `diagram-for-muse/scripts/fetch_icons.py` — 공식 로고를 다운로드합니다(svgl → devicon → gilbarbara, 그리고 AWS/GCP/Azure/K8s/CNCF/Databricks/Tencent/Alibaba 공식 패키지)
- `diagram-for-muse/scripts/to_svg.py` — 빌드된 HTML을 독립형 SVG로 변환합니다(라이트 테마, 표준 라이브러리만 사용, 브라우저나 Playwright 불필요)
- `diagram-for-muse/assets/template.html`, `diagram-for-muse/assets/fonts/`, `diagram-for-muse/assets/generic/` — 템플릿, Geist / JetBrains Mono(SIL OFL 1.1), 일반 픽토그램
- `diagram-for-muse/references/geometry.md`, `diagram-for-muse/references/tsx.md` — 레이아웃 규칙, React/TSX 변환

## 설치(모든 Muse 에이전트용)

```bash
git clone https://github.com/sebastian-gsz/diagram-for-muse.git
cp -r diagram-for-muse/diagram-for-muse ~/workspace/custom-skills/diagram-for-muse
ls ~/workspace/custom-skills/diagram-for-muse/
# 포함되어야 합니다: SKILL.md, assets/, references/, scripts/
python3 --version   # 3.9 이상. pip install, Playwright, Chromium 불필요
```

그런 다음 `SKILL.md`를 읽고 해당 워크플로를 따르세요. 스킬 이름은 `diagram-for-muse`입니다.

## 테스트(빌드 테스트에는 브라우저가 필요 없습니다)

```bash
python3 -m py_compile diagram-for-muse/scripts/*.py
mkdir -p /tmp/diagram-test/icons
python3 diagram-for-muse/scripts/fetch_icons.py /tmp/diagram-test/icons python github
# .svg 파일과 manifest.json이 생성되어야 합니다
python3 diagram-for-muse/scripts/build.py <your-diagram-draft.html> /tmp/diagram-test/icons /tmp/diagram-test/out.html --fonts diagram-for-muse/assets/fonts
# 해결되지 않은 %%ICON_...%% / %%FONT_...%% 토큰이 있으면 빌드가 명시적으로 실패합니다
```

브라우저 확인(라이트 및 다크 테마의 artifact/widget, 또는 Muse 자체 브라우저를 이용한 PNG 스크린샷)은 `SKILL.md`의 5단계이며, 빌드 후 Muse 에이전트가 수행합니다. 설치의 일부가 아닙니다. 육안 확인 전에 지오메트리 검증을 실행합니다.

```bash
python3 diagram-for-muse/scripts/check_diagram.py <your-diagram-draft.html> /tmp/diagram-test/out.html
# 화살표가 노드 타일이나 텍스트, 그룹 레이블을 가로지르지 않고, 모든 화살표 끝이 노드 경계에
# 닿으며, 미해결 %%...%% 토큰이 없고, 노드가 캔버스나 그룹 경계를 벗어나지 않았는지 확인합니다.
# 문제가 있으면 해당 화살표를 알려주며 실패합니다.
```

## 출력 형식

- **HTML**(기본, Muse에서의 주요 형식): 빌드된 파일 자체. 자체 완결형이며 오프라인에서 동작합니다.
- **PNG**: Muse 자체 브라우저로 빌드된 HTML의 스크린샷(라이트 및 다크 테마).
- **SVG**: 빌드된 HTML에서 파생된 독립형 벡터 파일. SVG 아이콘은 data URI의 `<image>`가 아니라 중첩 SVG로 인라인 삽입됩니다(`viewBox`와 마크업 포함). 따라서 data URI의 SVG 이미지를 로드하지 않는 Windows 뷰어(사진, 탐색기 미리 보기, Office, Inkscape)에서도 표시됩니다. 래스터 아이콘(PNG, WebP, JPEG)만 data URI의 `<image>`로 남으며, 모든 뷰어에서 표시됩니다. 라이트 테마만 지원합니다. 글꼴은 삽입되지 않습니다(뷰어에 Geist와 JetBrains Mono가 설치되어 있으면 사용하고, 그렇지 않으면 시스템의 일반 sans-serif / monospace 글꼴을 사용합니다).

```bash
python3 diagram-for-muse/scripts/to_svg.py out.html diagrama.svg
# 빌드된 HTML에서 diagrama.svg를 생성합니다. 해결되지 않은
# %%...%% 토큰이 남아 있거나 노드나 레이어 막대가 없으면 실패합니다
```

## 예시

스킬 자체로 만든 다이어그램입니다(각 폴더에는 재현 가능한 `gen.py`, `mi-diagrama.html`, `out.html`, `diagrama.svg`가 있습니다).

### Muse의 프로덕션 배포

![Muse의 프로덕션 배포](../examples/muse-despliega-a-produccion/diagrama.svg)

사용자 → Muse → GitHub(풀 리퀘스트) → 사람의 검토 → 테스트 → 배포 → 프로덕션. 테스트에서 Muse로 돌아가는 점선 재시도 화살표가 있습니다. Muse는 "잠들지 않는 인턴"이고, 프로덕션은 "금요일에는 건드리지 마세요"입니다.

### Muse, 대기 중인 시스템 관리자

![Muse, 대기 중인 시스템 관리자](../examples/muse-sysadmin/diagrama.svg)

Muse는 Tailscale(VPN)을 통해 연결하여 웹 서버, 데이터베이스, 백업을 관리하고, Grafana가 감시하다가 심각한 경우에만 알림을 보냅니다. 모든 서버는 일반 서버이며 호스트 이름이나 실제 데이터가 없습니다.

## 유지 관리

이 저장소는 소유자(Lux Sovereign)가 유지 관리합니다. 앞으로도 소유자가 업데이트하고 개선합니다. 기여는 원본 프로젝트와 동일한 규칙을 따릅니다. 공식 로고만 사용하고, 로고를 다시 칠하지 않으며, 단일 자체 완결형 HTML 파일을 유일한 진실의 원천으로 삼습니다. [`CONTRIBUTING.md`](../CONTRIBUTING.md)와 [`CHANGELOG.md`](../CHANGELOG.md)의 기록을 참조하세요.

## 출처

caru-ini의 [stack-diagram](https://github.com/caru-ini/stack-diagram)(MIT 라이선스, [`LICENSE`](../LICENSE) 참조)을 기반으로 합니다. 번들 글꼴은 SIL OFL 1.1입니다. 브랜드 로고는 각 소유자의 상표로 남습니다. 아이콘 출처는 아이콘 디렉터리의 `manifest.json`을 기준으로 각 다이어그램의 바닥글에 명시되어 있습니다.
