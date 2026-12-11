<div align="center">

# 🎬 cine-sleuth

**一个面向影迷的 Agent Skill：从一张电影剧照出发，定位拍摄地点与机位角度、生成今昔对比与打卡卡——基于 [geo-sleuth](https://github.com/Oldcircle/geo-sleuth) 构建。**

<p align="center">
  <a href="README.md"><img alt="English" src="https://img.shields.io/badge/English-dbeafe?style=flat-square"></a>
  <a href="README.zh-CN.md"><img alt="简体中文" src="https://img.shields.io/badge/%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-1f6feb?style=flat-square"></a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-yellow.svg"></a>
  <a href="https://www.python.org/downloads/"><img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-blue.svg"></a>
  <a href="https://agentskills.io"><img alt="Agent Skill: SKILL.md" src="https://img.shields.io/badge/Agent%20Skill-SKILL.md-8A2BE2.svg"></a>
  <a href="https://github.com/Oldcircle/geo-sleuth"><img alt="Built on: geo-sleuth" src="https://img.shields.io/badge/Built%20on-Oldcircle%2Fgeo--sleuth-f29441.svg"></a>
  <a href="CONTRIBUTING.md"><img alt="PRs welcome" src="https://img.shields.io/badge/PRs-welcome-brightgreen.svg"></a>
</p>

<p align="center">
  <b>适用于</b><br>
  <a href="https://code.claude.com/docs/en/skills"><img alt="Claude Code" src="https://img.shields.io/badge/Claude%20Code-D97757?style=for-the-badge&logo=claude&logoColor=white"></a>
  <a href="https://developers.openai.com/codex/skills"><img alt="Codex" src="https://img.shields.io/badge/Codex-000000?style=for-the-badge"></a>
  <a href="https://cursor.com/docs/skills"><img alt="Cursor" src="https://img.shields.io/badge/Cursor-000000?style=for-the-badge&logo=cursor&logoColor=white"></a>
  <a href="https://geminicli.com/docs/cli/skills/"><img alt="Gemini CLI" src="https://img.shields.io/badge/Gemini%20CLI-1A73E8?style=for-the-badge&logo=googlegemini&logoColor=white"></a>
  <a href="https://opencode.ai/docs/skills/"><img alt="OpenCode" src="https://img.shields.io/badge/OpenCode-211E1E?style=for-the-badge&logo=opencode&logoColor=white"></a>
  <a href="https://docs.github.com/en/copilot/concepts/agents/about-agent-skills"><img alt="GitHub Copilot" src="https://img.shields.io/badge/GitHub%20Copilot-000000?style=for-the-badge&logo=githubcopilot&logoColor=white"></a>
  <br><sub>……以及 MiniMax Code、DeepSeek Harness 等任何能读取 <code>SKILL.md</code> 并运行命令行脚本的 Agent。</sub>
</p>

<img src="docs/hero.png" width="880" alt="从画面到匹配街景机位与卫星视野扇形">

*清洗剧照 · 查证影片拍摄史实 · 本地重投影 Google/百度全景瓦片（RootSIFT + 按需 DINOv2）· 实景/棚拍闸门 · 双语打卡卡 · 零 API Key。*

</div>

---

## 快速开始

把 `cine-sleuth` 文件夹放入你使用的 Agent 技能目录（见[安装](#安装)），先跑一次环境自检与离线测试：

```bash
uv run scripts/doctor.py --network     # 检查本地工具、浏览器与 Wikipedia/Wikidata/GSV/百度/Esri 连通性
uv run tests/test_cine_sleuth.py       # 22 项离线单元测试（无需联网）
```

然后把你截图的电影画面交给 Agent，直接说：

> 帮我查一下这幕电影是在哪拍的、机位怎么站，顺便和现在的实景对比一下

Agent 会读取 `SKILL.md` 并串联全部脚本，返回精确坐标（WGS84）、朝向、俯仰、等效焦段、今昔对比拼图、复现光线的最佳时段和一张可保存的打卡卡（`card.jpg`）；如果该镜头属于摄影棚搭景、纯特效或街景未覆盖的步行区，也会如实说明并拒给伪造坐标。

## 为什么做 cine-sleuth

- **一张剧照，一张经得起核对的打卡卡。** 给出站位建议、朝向、35 mm 等效焦段、日出日落与黄金时刻、卫星图视野扇形与导航链接。
- **站在 [`Oldcircle/geo-sleuth`](https://github.com/Oldcircle/geo-sleuth) 的肩膀上。** 原版 `geo-sleuth` 以零修改方式完整保存在 `vendor/geo-sleuth/` 中，直接继承其证据盘、OSM 路网走廊、DEM 山脊天际线、三维控点反解（`pose.py`）、卫星瓦片和地区包能力，在其上叠加专门面向电影剧照的推理与打卡工作流。
- **先过实景/棚拍闸门，再谈打卡。** 电影画面天然存在搭景、外景片场、绘景与数字扩展；`setgate.py` 综合影片制作记录、画面线索与今日几何，区分实景、棚拍、特效与混合镜头，避免把影迷导去早已被拆的片场。
- **跨越年代、调色、涂鸦与国内外双街景体系。** Google 街景（自动裁剪 2008–2013 老式相机黑边并降级空层级）与百度全景（升级为 `qt=pdata` 本地瓦片拼接 + 过滤地下隧道）均本地重投影；常规场景靠 RootSIFT + 闭式单应性秒级锁定，跨年代、黄昏、雪景或涂鸦改造场景自动拉起按需 DINOv2 稠密 Patch 几何对齐。
- **无街景区域诚实兜底。** 遇到台阶、庭院、花园或观景台时，绝不硬凑马路坐标：无缝衔接 vendored `pose.py` 三维控点反解，或用 `thennow.py --now-photo` 与现代实拍图做对比。
- **每个数字都指向具体文件。** 零 API key、零账号、零付费服务，支持中英文双语打卡卡（`--lang auto|en|zh`）。

## 案例展示

遵守版权纪律（见 `SKILL.md` 硬规则 7），仓库 `docs/` 中公开展示的案例均使用 Wikimedia Commons 上的**公版经典电影原片帧**与 **Creative Commons 授权实拍图**；我们在 10 部现代商业电影剧照上的真实压测数据全部完整记录在[基准测试](#基准测试)与 [`VALIDATION.md`](VALIDATION.md) 中，不分发受版权保护的剧照。

<table>
<tr>
<td width="33%" align="center"><a href="#1-美国-us-163-纪念碑谷完整机位求解与双语打卡卡"><img src="docs/cases/01-monument-thumb.jpg" alt="通向纪念碑谷孤峰的 US-163 笔直公路"></a></td>
<td width="33%" align="center"><a href="#2-谜中谜1963公版巴黎皇家宫殿柱廊"><img src="docs/cases/02-charade-thumb.jpg" alt="1963 年公版电影谜中谜中赫本站在巴黎皇家宫殿柱廊下"></a></td>
<td width="33%" align="center"><a href="#3-安全至下1923公版洛杉矶南百老汇-908-号"><img src="docs/cases/03-safety-last-thumb.jpg" alt="1923 年公版电影安全至下中哈罗德·劳埃德悬在百老汇时钟上"></a></td>
</tr>
<tr>
<td><b>1 · US-163 纪念碑谷</b><br><sub>完整街景机位解算 + 卫星扇形 + 中英双语打卡卡。</sub></td>
<td><b>2 · 谜中谜（1963，公版）</b><br><sub>夜间步行庭院 → 如实判定 <code>uncovered</code> + 实拍图对比。</sub></td>
<td><b>3 · 安全至下（1923，公版）</b><br><sub>1.37 黑白老片 → 维基屋顶搭景记录 → <code>hybrid</code> 判定。</sub></td>
</tr>
<tr>
<td align="center"><b>231° / 74 mm · 37 内点</b><br><sub>美国犹他州（20.1 s）</sub></td>
<td align="center"><b>实景 · 街景未覆盖（29.6 m）</b><br><sub>法国巴黎皇家宫殿</sub></td>
<td align="center"><b>混合（屋顶搭景 + 真实街景）</b><br><sub>美国洛杉矶市中心</sub></td>
</tr>
</table>

### 1. 美国 US-163 纪念碑谷（完整机位求解与双语打卡卡）

使用 Wikimedia Commons 开源授权的「阿甘点」公路实景照（`File:Forrest Gump Point, Monument Valley, Utah.jpg`，CC BY-SA 4.0，Christian David）替代商业片源，完整演示 8 步求解与中英双语制卡链路。

**画面 → `still.py` → `film.py`（16 条拍摄句）→ `reframe.py`（20.1 s，37 内点）→ `setgate.py`（实景）→ `card.py`（英/中双卡）**

| 步骤 | 执行与产出 | 结果 |
|---|---|---|
| **清洗读帧** | `still.py clean` — 1280×720、16:9、彩色、轻颗粒（`sigma 2.97`） | 干净主帧 |
| **影片史实** | `film.py id --title "Forrest Gump" --title "阿甘正传" --year 1994` | `Q134773`、IMDb `tt0109830`、16 条拍摄句（中英双语一致） |
| **机位求解** | `reframe.py align --at 37.101468,-109.990844 --radius 150 --panos 8` | **20.1 s**，**37 RootSIFT 内点**，`37.101235, -109.991216`，朝向 **231°**，俯仰 **+1°**，视角 **28°**（**等效 74 mm**），缩放 **1.00**，抓拍 `2025-09` |
| **实景闸门** | `setgate.py --access public` | `location`（`geometry: agrees`，可打卡） |
| **光线与卡片** | `lightmatch.py --pose align.json --tz America/Denver` + `card.py --lang en / zh` | 日出日落、清晨与傍晚黄金时刻、双语打卡卡 |

<div align="center">
<img src="docs/cases/01-monument-align.jpg" width="840" alt="对齐验证表：原图、最佳匹配街景、50/50 叠图与周边候选全景"><br>
<sub>机位对齐拼图（<code>align.jpg</code>）：原画面、2025-09 最佳街景、50/50 融合叠图与周边不同全景候选。</sub><br><br>
<img src="docs/cases/01-monument-card-en.jpg" width="420" alt="US-163 纪念碑谷英文打卡卡"> <img src="docs/cases/01-monument-card-zh.jpg" width="420" alt="US-163 纪念碑谷中文打卡卡"><br>
<sub>同一套 JSON 产物直接输出原生英文（<code>--lang en</code>）与简体中文（<code>--lang zh</code>）两版打卡卡。</sub>
</div>

### 2. 谜中谜（1963，公版）：巴黎皇家宫殿柱廊

取自 Wikimedia Commons 的 **公版** 1963 年原片夜戏帧（`File:Charade 1963 Audrey Hepburn.jpg`，Public Domain）：奥黛丽·赫本站在巴黎皇家宫殿柱廊下。

- `still.py` 自动裁掉上下黑边（`20 px / 22 px`），测出准确的 **1.85 宽银幕**画幅。
- `film.py` 命中 `Charade (1963 film)`（`Q496266`，导演 Stanley Donen，IMDb `tt0056923`），抽取 17 条拍摄句确认巴黎实景与布洛涅摄影棚结合拍摄。
- `reframe.py` 检出最近街景车停在庭院外 **29.6 m**（步行庭院内部无街景车），仅得 6 内点；`setgate.py` 据 `nearest_pano_dist_m` 判为 **`uncovered`**（未覆盖，不误判矛盾）并保持实景结论，`thennow.py --now-photo` 配对 Wikimedia Commons 现代柱廊实拍图，`card.py` 如实不标街景坐标。

<div align="center">
<img src="docs/cases/02-charade-card.jpg" width="660" alt="谜中谜 1963 巴黎皇家宫殿打卡卡"><br>
<sub>步行庭院诚实交付：不编造马路坐标，保留可达性、光照时间与现代柱廊实拍对照。</sub>
</div>

### 3. 安全至下（1923，公版）：洛杉矶南百老汇 908 号

取自 Wikimedia Commons 的 **公版** 1923 年无声片经典帧（`File:Safety Last (1923) sceenshot.jpg`，Public Domain）：哈罗德·劳埃德悬在巨钟上，十层楼下是真实的 1923 年洛杉矶南百老汇车流。

- `still.py` 裁去左侧黑边（`48 px`），读出 **Academy 1.37**、**黑白**与**强胶片颗粒**（`sigma 7.22`）。
- `film.py` 命中 `Safety Last! (1923)`（`Q778755`），原句摘出维基百科制作记录：时钟场景系在百老汇多栋建筑屋顶搭建仿主楼立面布景拍摄，下方街景为真实市区道路。
- `setgate.py` 综合屋顶布景与真实下方街道判为 **`hybrid`**（混合），打卡卡明确告知屋顶布景早已拆除，并指引影迷在公共人行道观赏历史建筑立面。

<div align="center">
<img src="docs/cases/03-safety-last-card.jpg" width="660" alt="安全至下 1923 混合场景打卡卡"><br>
<sub>闸门拦截「屋顶搭景 + 真实背景」混合镜头，避免误导影迷去寻找不存在的时钟机位。</sub>
</div>

---

## 安装

### 手动安装（兼容所有支持 Agent Skill 的工具）

```bash
git clone https://github.com/DonkeyKing01/cine-sleuth cine-sleuth
mkdir -p ~/.agents/skills ~/.claude/skills
cp -r cine-sleuth ~/.agents/skills/cine-sleuth
ln -s ~/.agents/skills/cine-sleuth ~/.claude/skills/cine-sleuth    # Claude Code
```

请保留完整 `cine-sleuth/` 目录（包含 `vendor/geo-sleuth/`、`scripts/`、`references/` 和 `tests/`）。

| Agent | 用户级技能目录 | 项目级技能目录 |
|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` | `.claude/skills/` |
| [Codex](https://developers.openai.com/codex/skills) | `~/.agents/skills/` | `.agents/skills/` |
| [Cursor](https://cursor.com/docs/skills) | `~/.cursor/skills/` 或 `~/.agents/skills/` | `.cursor/skills/` 或 `.agents/skills/` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `~/.gemini/skills/` 或 `~/.agents/skills/` | `.gemini/skills/` 或 `.agents/skills/` |
| [OpenCode](https://opencode.ai/docs/skills/) | `~/.config/opencode/skills/` 或 `~/.agents/skills/` | `.opencode/skills/` 或 `.agents/skills/` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) | `~/.copilot/skills/` 或 `~/.agents/skills/` | `.github/skills/` 或 `.agents/skills/` |
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/skill-filesystem/README.md) | `~/.dsh/skills/` 或 `~/.agents/skills/` | `.dsh/skills/` 或 `.agents/skills/` |
| MiniMax Code | `~/.minimax/skills/` | — |

## 它怎么工作

`cine-sleuth` 在 `geo-sleuth` 的三层分工之上增加了电影剧照专属层：脚本负责清洗、取证、重投影与排序，模型负责读图、核对前几名拼图并作出最终判断。

```mermaid
flowchart LR
  A["电影剧照"] --> B["still.py<br/>裁黑/白边 · 字幕水印掩码 · 画幅颗粒"]
  B --> C["intake.py (geo-sleuth) + film.py<br/>反搜 · OCR · Wikipedia &amp; Wikidata"]
  C --> D["geo-sleuth 核心<br/>board.py · poi.py · osm.py · tiles.py · sat_scan.py"]
  D --> E{"街景是否覆盖？"}
  E -->|是| F["reframe.py (+ 按需 _dino.py)<br/>Google / 百度本地瓦片 · RootSIFT + DINOv2"]
  E -->|否| G["pose.py / terrain.py (geo-sleuth)<br/>三维控点反解 · DEM 山脊天际线"]
  F --> H["setgate.py<br/>实景 · 混合 · 棚拍 · 特效"]
  G --> H
  H --> I["thennow.py<br/>历史 vs 最新街景 · 或 --now-photo 实拍对比"]
  I --> J["lightmatch.py · card.py · route.py<br/>黄金时刻 · 中英双语打卡卡 · 步行行程"]
```

| 层 | 谁做 | 工具 |
|---|---|---|
| **读帧清洗**：黑/白边裁切、字幕与台标掩码、画幅与胶片颗粒 | 脚本测量，模型读图 | `still.py` |
| **影片史实**：消歧直查、Wikidata 外部 ID 与 P915/P840、跨语种拍摄句补全 | 脚本 | `film.py` |
| **候选定位**：证据盘、OCR、反搜、OSM、卫星 CLIP 扫描、DEM 天际线 | vendored `geo-sleuth` 排序，模型判断 | `vendor/geo-sleuth/scripts/*` |
| **机位求解**：Google/百度全景本地重投影，或三维控点反解（`pose.py`） | 脚本搜索，模型目视复核 | `reframe.py`、`_dino.py`、`vendor/.../pose.py` |
| **实景/棚拍闸门**：综合影片记录、画面线索与街景覆盖度 | 脚本加权，模型填线索 | `setgate.py` |
| **今昔对比与交付**：历史街景对比、光照时间窗、双语打卡卡、多剧照行程 | 脚本 | `thennow.py`、`lightmatch.py`、`card.py`、`route.py` |

## 工具箱

### 电影层脚本（`scripts/`）

| 能做什么 | 脚本 |
|---|---|
| 本地与全端点健康自检（工具、浏览器、Wikipedia、Wikidata、GSV、百度、Esri、DINOv2 缓存） | `doctor.py` |
| 裁黑/白截图边、字幕带检测与关闭（`--no-sub`）、画幅/色彩/颗粒读数、整步长像素网格 | `still.py` |
| 影片消歧识别、Wikidata 结构化事实、跨语种维基拍摄句自动补全、`films-at` 周边电影检索 | `film.py` |
| Google 与百度全景本地瓦片重投影（含老街景黑边裁剪、百度隧道过滤）、RootSIFT + 单应性闭式反解、`--focus`、`--film-year` | `reframe.py` |
| 按需加载的 DINOv2（`facebook/dinov2-small`）全局检索 + 稠密 Patch RANSAC 对齐 | `_dino.py` |
| 实景 / 棚拍 / 特效 / 混合闸门（按 `nearest_pano_dist_m` 区分无覆盖与矛盾，输出 `visitable_status`） | `setgate.py` |
| 历史 vs 最新街景同机位对比与变化热图（含 DINOv2 对齐兜底）+ 步行区 `--now-photo` 模式 | `thennow.py` |
| 复现光线的日期窗口、日出日落、清晨与傍晚黄金时刻（支持直读 `align.json` 或 `pose.py` JSON） | `lightmatch.py` |
| 双栏杂志 Bento 中英双语打卡卡（`--lang auto|en|zh`）：3× 矢量罗盘仪、24 小时日光条、色阶置信度徽章、扫码导航二维码（中国大陆支持高德 + Google 双码，海外支持 Google） | `card.py` |
| 多剧照步行行程规划（过滤未验证位姿、自适应视野扇形、谷歌 + 高德导航链接） | `route.py` |
| 一键串跑脚本（`tools/run_case.sh`）与种子随机抽帧验证工具（`tools/random_stills.py`） | `tools/` |

### 内置上游 `geo-sleuth` 核心（`vendor/geo-sleuth/`）

完整零修改内置 [`Oldcircle/geo-sleuth`](https://github.com/Oldcircle/geo-sleuth)（`commit 4f62919`），提供 20 余个通用地理定位脚本：`intake.py`、`ocr.py`、`revimg.py`、`board.py`、`clues.py`、`regions.py`、`poi.py`、`gazetteer.py`、`osm.py`、`tiles.py`、`sat_scan.py`、`gsv.py`、`baidu_pano.py`、`match.py`、`sun.py`、`terrain.py`、`pose.py`、`geo.py`、`evidence.py`。

## 基准测试

### 1. 10 组真实电影外景剧照压测（受版权保护的测试剧照仅在本地运行，不入库）

升级前纯 RootSIFT 在 4 组街景可达的真实外景电影上仅解出 **1/4**；引入按需 DINOv2 语义几何融合、老式 GSV 黑边裁剪和百度地下隧道过滤后，**4/4 全部精准解出**，且所有负样本与遮挡场景保持 **0 误报**（详录见 [`VALIDATION.md`](VALIDATION.md)）：

| # | 真实电影剧照 | 核心挑战 | 纯 RootSIFT | 混合引擎（RootSIFT + 按需 DINOv2） |
|---|---|---|---|---|
| 1 | 《黑暗骑士》(2008) 芝加哥 | 18 年跨度、2008 老街景、前景人物 | 222 s，无 2008 今昔图 | **24 s（9.3× 提速）**，SIFT 锁定 + **2008→2026 变化热图（19%）** |
| 2 | 《阿甘正传》(1994) 纪念碑谷 | 31 年跨度、双语字幕、白边、荒漠地形 | 13 内点（被拒） | 白边自动裁切；**解出（`232° / +2° / 40°`，sim 0.84 / 43 块）+ 2008→2025 变化热图（8%）** |
| 3 | 《爱在黎明破晓前》(1995) 维也纳 | 30 年跨度、双人前景遮挡 | 6 内点（错大楼） | **解出（`130° / 0°`，精准对齐 Zollamtssteg 绿铁桥与石狮，sim 0.69 / 20 块）** |
| 4 | 《小丑》(2019) 布朗克斯阶梯 | +28° 大仰角、**阶梯新绘彩虹涂鸦** | 4 内点（错砖墙） | **解出（`278° / +28° / 89°`，穿透涂鸦锁定 Trekker 阶梯，sim 0.70 / 36 块）** |
| 5 | 《盗梦空间》(2010) 巴黎折叠街 | 上半幅 55% 为折叠特效天空 | 7 内点，204 s | **准确将 Rue Bouchut 排第 1**（`--focus` 52 s）；因奥斯曼街区高重复性保守标为未锁定 |
| 6 | 《罗马假日》(1953) `--now-photo` | 71 年跨度、上色颗粒 vs 2024 游客照 | 0 内点 | **确认同一地标（sim 0.75 / 44 块）**；视差保护保持无畸变并排对照 |
| 7 | 《罗马假日》(1953) GSV*（负样本）* | 步行阶梯无街景车覆盖 | 未锁定 | **未锁定（`semantic_locked=False`）—— 零误报** |
| 8 | 《爱乐之城》(2016) 帕萨迪纳大桥 | 黄昏弱光 + 2016 后加装铁丝护网 | 未锁定 | **如实判未锁定（sim 0.43）** |
| 9 | 上海外白渡桥*（百度引擎）* | 百度全景、滨江步道偏移 | 7 内点 + 混入隧道 | **过滤地下隧道，精准将外白渡桥排第 1**，因视差如实判未锁定 |
| 10 | 《疯狂的石头》(2006)*（百度，重庆）* | 百度全景、重庆地下环道隧道 | 6/6 全落入地下隧道 | **6/6 均为罗汉寺外地面街道**，因非该街道如实判未锁定 |

### 2. 算子与回归验证

| 验证项 | 范围 | 结果 |
|---|---|---|
| 百度本地瓦片求解（`qt=pdata`） | 上海北苏州路真值 `100°/0°/60°` 与 `250°/+5°/45°` | 恢复 **`100°/0°/60°`**（1,347 内点，28.7 s）与 **`251°/+4°/45°`**（1,432 内点，30.8 s） |
| 老式 2008 GSV 黑边裁剪 | 2008-05 芝加哥全景 `240w8twzjMypFFbNHBIYUQ`（`3328×1664` 填于 `4096×2048`） | 正北校准内点 **242 → 1,646**（6.8×），彻底消除 `zoom=4` 黑图 |
| 离线单元测试 | 隔离目录单命令 `uv run tests/test_cine_sleuth.py` | **22 / 22 通过**（~1.1 s，零网络） |
| 南半球负坐标与双引擎渲染 | 悉尼 `-33.8568,151.2153`（`lightmatch.py`、`film.py films-at`）、`reframe.py render`（GSV + 百度） | 全部通过 |

## 环境要求

- **Python 3.10+**、[`uv`](https://docs.astral.sh/uv/) 与 **`curl`**。各脚本在 PEP 723 头声明最小依赖（`film.py` 与 `setgate.py` 零三方依赖秒开；`lightmatch.py` 在 Windows 自动安装 `tzdata`；`still.py` 内置 `pillow-heif` 支持手机 HEIC/AVIF 截图）。
- **以图搜图**：优先使用本机 Google Chrome，失败自动回退 Playwright Chromium（`uvx playwright install chromium`；Linux 加 `--with-deps`）。
- **DINOv2 兜底（`_dino.py`）**：自动选用 CUDA → MPS → CPU（`GEO_DEVICE=cpu|cuda|mps` 可指定）。仅在 RootSIFT 低于 15 内点时按需加载，传 `--matcher sift` 可全程零 PyTorch 运行；权重与 vendored `match.py` 共用 `~/.cache/huggingface`。

在 `cine-sleuth/` 目录内运行自检与测试：

```bash
uv run scripts/doctor.py
uv run scripts/doctor.py --network
uv run tests/test_cine_sleuth.py
```

### 常见排错

| 现象 | 处理方式 |
|---|---|
| 提示找不到 `uv` 或 `curl` | 安装缺失工具，重开终端后再跑 `scripts/doctor.py`。 |
| Wikipedia / Wikidata 限流 | 响应默认缓存 7 天在 `.cine-cache/wikipedia/`；可加 `--langs en` 减少请求数或稍后重试。 |
| 中国大陆无 Google 街景 | `--engine auto` 在中国大陆自动切换百度全景，也可显式传 `--engine baidu`。 |
| 立体城市抓到地下隧道全景 | 百度引擎默认过滤含 `隧道` 的路名，仅在隧道镜头下传 `--include-tunnels`。 |
| 步行阶梯/广场/公园街景解不出 | 查看 `align.json` 的 `nearest_pano_dist_m`；改用 vendored `pose.py` / `terrain.py` 求坐标，或用 `thennow.py --now-photo` 做实拍对比。 |
| 前景演员或特效天空占画面过半 | 对照 `still/frame_grid.jpg` 传 `--focus x0,y0,x1,y1`（全帧聚焦掩码）或 `--skip x0,y0,x1,y1`。 |
| 打卡卡卫星图返回黑块 | `card.py` 与 `route.py` 检测到空画布后自动切换 Esri World Imagery 兜底。 |

## 路线图

- [ ] 在 Linux、macOS 和 Windows 上配置 `tests/test_cine_sleuth.py` CI 矩阵
- [ ] 支持从用户本地电影片段自动抽选无遮挡外景候选帧
- [ ] 构建多城市公版电影盲测集并给出端到端盲测准确率

## 参与贡献

欢迎提交 Issue 和 Pull Request，详规见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。请保持 `vendor/geo-sleuth/` 零修改（上游通用能力改进请优先提交给 [Oldcircle/geo-sleuth](https://github.com/Oldcircle/geo-sleuth)），切勿在仓库提交受版权保护的电影剧照，提交前确保 `uv run tests/test_cine_sleuth.py` 全部通过。

## 致谢

- **特别致谢 [`Oldcircle/geo-sleuth`](https://github.com/Oldcircle/geo-sleuth)**（MIT 许可证，Copyright © 2026 Oldcircle）—— `cine-sleuth` 的底层基座。原项目完整的地理定位核心（`board.py`、`intake.py`、`gsv.py`、`baidu_pano.py`、`tiles.py`、`sun.py`、`terrain.py`、`pose.py`、`osm.py`、`sat_scan.py`、`match.py` 及地区包）均以未修改副本内置于 `vendor/geo-sleuth/`。详见 [`NOTICE.md`](NOTICE.md)。
- **Wikipedia 与 Wikidata** 贡献者（CC BY-SA 4.0 / CC0）提供的电影制作与取景地开放数据。
- **OpenStreetMap** 贡献者（ODbL）与 **Esri World Imagery** 提供的地理要素与兜底卫星底图。
- **Meta AI（DINOv2）** 与 **OpenAI（CLIP）** 提供的开源视觉模型。
- **文档展示配图来源（`docs/`）**：
  - `File:Forrest Gump Point, Monument Valley, Utah.jpg` — Christian David，Wikimedia Commons（[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)）。
  - `File:Charade 1963 Audrey Hepburn.jpg` — 《谜中谜》(1963)，Wikimedia Commons（**Public Domain 公版**）。
  - `File:Colonnade du Palais Royal.jpg` — Stockholm，Wikimedia Commons（[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)）。
  - `File:Safety Last (1923) sceenshot.jpg` — 《安全至下》(1923)，Wikimedia Commons（**Public Domain 公版**）。

## 许可证

MIT 许可证，详见 [`LICENSE`](LICENSE) 与 [`NOTICE.md`](NOTICE.md)（完整保留 `Oldcircle` 与 `cine-sleuth` 两份版权声明）。

<sub>**负责任地使用：** 电影剧照版权归片方所有，请仅在本地分析并勿公开二次分发；实地打卡时请遵守私人领地边界与现场拍摄规定。</sub>
