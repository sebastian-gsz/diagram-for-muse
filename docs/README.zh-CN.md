# diagram-for-muse

[![License](https://img.shields.io/github/license/sebastian-gsz/diagram-for-muse)](../LICENSE)

[English](README.en.md) | [Español](README.es.md) | [日本語](README.ja.md) | **简体中文** | [한국어](README.ko.md)

使用真实品牌徽标、带标签的分组框和正交箭头绘制云架构 / 技术栈 / 系统 / 基础设施图——改编自 [caru-ini/stack-diagram](https://github.com/caru-ini/stack-diagram)（MIT），适用于 Muse。

> **仓库结构。** 技能位于 [`diagram-for-muse/`](../diagram-for-muse/SKILL.md) 子目录中（`SKILL.md`、`scripts/`、`assets/` 和 `references/` 都在其中）；仓库根目录包含本 README、`CHANGELOG.md`、`CONTRIBUTING.md`、`LICENSE`、按语言存放完整版 README 的 `docs/` 目录，以及用技能本身绘制的图表示例所在的 `examples/` 目录。安装技能时，仅复制该子目录，具体方法见下文。

## 与 stack-diagram 相比的变化

| 方面 | 原版 | 本改编版 |
|---|---|---|
| 主要交付形式 | 自包含 HTML，通过本地渲染得到 PNG | **HTML 本身，作为 Muse 的 artifact/widget**——用户直接查看图表，无需 PNG |
| PNG | 需要 Playwright + Chromium 的 `render_png.py`（必需） | 使用 **Muse 自身的浏览器**对构建好的 HTML 截图（主要方式）；`render_png.py` 仅为**可选的备用方案** |
| SVG | ——（不存在） | **`diagram-for-muse/scripts/to_svg.py`** 将构建好的 HTML 转换为独立的 SVG（浅色主题，仅使用标准库） |
| 安装要求 | Python 3.9+ **以及 Playwright + Chromium**（约 700 MB） | `build.py` / `fetch_icons.py` / `share.py` 仅需 **Python 3.9+，标准库** |
| draw.io | 需要 Playwright 的 `to_drawio.py` | 同一脚本，**可选，在 Muse 路径中未经测试**，仅在使用时需要 Playwright |
| 图标 | svgl → devicon → gilbarbara（jsDelivr） | 同样的链路，另有镜像：Lucide 使用 **unpkg**（`unpkg.com/lucide-static/...`），gilbarbara/logos 使用 **raw.githubusercontent.com**，因为某些主机无法访问 jsDelivr |
| 删除内容 | —— | 未删除任何脚本；`render_png.py`、`to_drawio.py` 和 `share.py` 予以保留并标记为可选 |

## 无需改动、直接可用的部分

- `diagram-for-muse/scripts/build.py`——将字体和图标以 data URI 形式嵌入 HTML
- `diagram-for-muse/scripts/fetch_icons.py`——下载官方徽标（svgl → devicon → gilbarbara，以及 AWS/GCP/Azure/K8s/CNCF/Databricks/Tencent/Alibaba 的官方包）
- `diagram-for-muse/scripts/to_svg.py`——将构建好的 HTML 转换为独立的 SVG（浅色主题，仅使用标准库，无需浏览器或 Playwright）
- `diagram-for-muse/assets/template.html`、`diagram-for-muse/assets/fonts/`、`diagram-for-muse/assets/generic/`——模板、Geist / JetBrains Mono（SIL OFL 1.1）、通用象形图
- `diagram-for-muse/references/geometry.md`、`diagram-for-muse/references/tsx.md`——布局规则、React/TSX 转换

## 安装（适用于任何 Muse 智能体）

```bash
git clone https://github.com/sebastian-gsz/diagram-for-muse.git
cp -r diagram-for-muse/diagram-for-muse ~/workspace/custom-skills/diagram-for-muse
ls ~/workspace/custom-skills/diagram-for-muse/
# 应包含：SKILL.md、assets/、references/、scripts/
python3 --version   # 3.9 或更高版本；无需 pip install，无需 Playwright 或 Chromium
```

然后阅读 `SKILL.md` 并遵循其中的工作流程。该技能的名称为 `diagram-for-muse`。

## 测试（构建测试无需浏览器）

```bash
python3 -m py_compile diagram-for-muse/scripts/*.py
mkdir -p /tmp/diagram-test/icons
python3 diagram-for-muse/scripts/fetch_icons.py /tmp/diagram-test/icons python github
# 应生成 .svg 文件和 manifest.json
python3 diagram-for-muse/scripts/build.py <your-diagram-draft.html> /tmp/diagram-test/icons /tmp/diagram-test/out.html --fonts diagram-for-muse/assets/fonts
# 如有未解析的 %%ICON_...%% / %%FONT_...%% 令牌，构建会明确报错
```

浏览器检查（浅色和深色主题下的 artifact/widget，或使用 Muse 自身浏览器截取 PNG）是 `SKILL.md` 的第 5 步，由 Muse 智能体在构建后完成，不属于安装的一部分。在目视检查之前，先运行几何验证：

```bash
python3 diagram-for-muse/scripts/check_diagram.py <your-diagram-draft.html> /tmp/diagram-test/out.html
# 检查箭头不穿过节点图块、节点文字或分组标签；每个箭头端点都接触节点边缘；
# 没有未解析的 %%...%% 令牌；没有节点超出画布或横跨分组边界。如有问题会指明相关箭头并失败。
```

## 输出格式

- **HTML**（默认，Muse 中的主要格式）：构建好的文件本身。自包含，可离线使用。
- **PNG**：使用 Muse 自身的浏览器对构建好的 HTML 截图（浅色和深色主题）。
- **SVG**：从构建好的 HTML 派生的独立矢量文件。SVG 图标以内嵌 SVG（带有 `viewBox` 和标记）的形式内联嵌入，而不是 data URI 的 `<image>`：这样它们也能在 Windows 查看器（照片、资源管理器预览、Office、Inkscape）中显示，这些查看器不加载 data URI 的 SVG 图像。只有光栅图标（PNG、WebP、JPEG）仍保留为 data URI 的 `<image>`，所有查看器都会显示它们。仅浅色主题；字体不嵌入（如果查看器安装了 Geist 和 JetBrains Mono 则使用它们，否则使用系统通用无衬线 / 等宽字体）。

```bash
python3 diagram-for-muse/scripts/to_svg.py out.html diagrama.svg
# 从构建好的 HTML 生成 diagrama.svg；如有未解析的
# %%...%% 令牌，或没有任何节点或图层条，则会失败
```

## 示例

使用技能本身绘制的图表（每个文件夹都包含可复现的 `gen.py`、`mi-diagrama.html`、`out.html` 和 `diagrama.svg`）：

### Muse 部署到生产环境

![Muse 部署到生产环境](../examples/muse-despliega-a-produccion/diagrama.svg)

用户 → Muse → GitHub（拉取请求）→ 人工审核 → 测试 → 部署 → 生产环境，测试还以虚线重试箭头回到 Muse。Muse 是“从不睡觉的实习生”；生产环境则是“星期五不要碰”。

### Muse，值班系统管理员

![Muse，值班系统管理员](../examples/muse-sysadmin/diagrama.svg)

Muse 通过 Tailscale（VPN）连接，管理 Web 服务器、数据库和备份，同时 Grafana 进行监控，只在情况严重时发出警报。所有服务器均为通用服务器，没有主机名或真实数据。

## 维护

本仓库由其所有者（Lux Sovereign）维护。此后，所有者将持续更新和改进；贡献遵循与原项目相同的规则：仅使用官方徽标，绝不重新着色徽标，以单一自包含 HTML 文件作为唯一事实来源。请参阅 [`CONTRIBUTING.md`](../CONTRIBUTING.md) 和 [`CHANGELOG.md`](../CHANGELOG.md) 中的历史记录。

## 归属

基于 caru-ini 的 [stack-diagram](https://github.com/caru-ini/stack-diagram)，MIT 许可证（见 [`LICENSE`](../LICENSE)）。捆绑字体为 SIL OFL 1.1。品牌徽标仍为其各自所有者的商标；图标来源根据图标目录的 `manifest.json` 在每个图表的页脚中注明。
