# html-explainer

[English](README.en.md) · [变更记录](CHANGELOG.md) · [MIT 许可证](LICENSE)

**把主题、文章或定稿解说词做成可继续编辑的讲解视频。** 这是一个供 Agent 使用的 Skill。Agent 按 [SKILL.md](SKILL.md) 组织分镜、配音和交付，脚本负责时间轴、字幕、逐帧渲染与成片检查。画面由本地 HTML、CSS 和 GSAP 编排，可以定位到具体场景与帧。

| 你想做什么 | 可以交付什么 |
|---|---|
| 从主题或已有文案做一期讲解 | MP4、词级时间戳驱动的硬字幕、SRT/VTT，以及所需规格的封面 |
| 给现有视频单独做封面 | 独立排版的 16:9、3:4 或 9:16 封面 |
| 修一个已有项目 | 按时间点找到对应的 HTML 场景，修正画面、字幕位置或音画节拍 |

## 安装

### 1. 选择 Skill 目录

为了让 Codex 在多个项目中都能发现它，安装到用户目录下的 `.agents/skills/html-explainer`。只想让某个项目使用时，可以把完整目录放在该项目的 `.agents/skills/html-explainer`。只在当前检出目录试用时，可直接让 Agent 读取仓库根目录的 `SKILL.md`，或从终端调用脚本。 [Codex 官方文档](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)

- **从 Git 安装**时使用当前维护仓库 `zhanggc2019/html-explainer`，选择包含 `scripts/setup_env.py` 的 2.0.11 或更新版本。
- **已有检出或 ZIP** 时，直接定位到含有 `SKILL.md` 和 `scripts/` 的 `html-explainer` 目录。要让其他 Agent 自动发现，按该工具的约定放置这个完整目录。

若远端分支还没有 `scripts/setup_env.py`，可从包含该脚本的本地检出运行，或先在该检出中打包再安装。

### 2. 准备运行环境

| 依赖 | 要求 |
|---|---|
| Python | 最低 3.9。Windows 离线回归已验证 3.12 和 3.13，可直接使用已有虚拟环境 |
| Node.js | 20 或更高版本，安装运行依赖需要 npm |
| Chromium 浏览器 | 使用本机 Chrome 或 Edge。安装脚本可在需要时安装 Playwright Chromium |
| FFmpeg | 优先使用可用的本机 FFmpeg，也可用 Python 依赖 `imageio-ffmpeg` 提供的可执行文件 |

**Windows PowerShell**

下面是首次从 Git 安装的示例。已有检出或解压目录时，将 `$skill` 设为该目录，再运行环境自检。若 WorkBuddy 已安装此 Skill，使用 `$env:USERPROFILE/.workbuddy/skills/html-explainer` 下的现有目录。自检会优先使用 `PY` 或已激活的虚拟环境，也会复用 WorkBuddy 托管的 Python。

```powershell
$skill = Join-Path $env:USERPROFILE '.agents/skills/html-explainer'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $skill) | Out-Null
git clone https://github.com/zhanggc2019/html-explainer.git "$skill"

$workBuddyPython = Join-Path $env:USERPROFILE '.workbuddy/binaries/python/envs/default/Scripts/python.exe'
if (-not $env:PY) {
    $env:PY = if ($env:VIRTUAL_ENV -or -not (Test-Path -LiteralPath $workBuddyPython -PathType Leaf)) {
        (Get-Command python).Source
    } else {
        $workBuddyPython
    }
}
$env:PYTHONUTF8 = '1'
& $env:PY "$skill/scripts/setup_env.py"
```

**macOS、Linux（Bash）**

```bash
skill="$HOME/.agents/skills/html-explainer"
mkdir -p "$(dirname "$skill")"
git clone https://github.com/zhanggc2019/html-explainer.git "$skill"

bash "$skill/setup_env.sh"
```

自检会实际启动 Chromium。看到「环境就绪」即可使用。自检报缺项时，可用同一解释器加 `--install` 补装。需要为 Skill 隔离依赖时，再用 `python -m venv` 建环境并将 `PY` 指向它。

默认只检查和安装公共依赖。选择 Edge 配音时，用 `setup_env.py --install --provider edge` 补装对应的 Python 包。选择火山配音时，用 `tts_setup.py --provider volcano` 配置引擎和音色，API Key 写在本地 `tts.env`。 [火山 TTS 配置](references/volcano-tts.md)

视频渲染使用本地字体、脚本和素材。生成配音时需要访问所选的语音服务。

## 第一次运行

### 先试跑一个离线预览

以下 PowerShell 命令使用合成画面验证浏览器和 FFmpeg。它会打印实际项目目录，预览保存在该目录的 `out/draft.mp4`，无需连接语音服务。

```powershell
$sample = Join-Path ([IO.Path]::GetTempPath()) 'html-explainer-smoke'
& $env:PY "$skill/scripts/bench_render.py" --out "$sample" --configs draft --scenes 1 --sec 0.5 --preview 0.5 --width 640 --height 360
```

### 交给 Agent 做一条视频

选中已安装的 `html-explainer` Skill，或请 Agent 读取本地的 `SKILL.md`。可以直接给出主题、目标受众、时长、画幅和交付目录。已经定稿的文案、封面规格和音色也可以一起提供。Agent 若在另一个终端执行，请同时提供已配置的 Python 解释器路径。

> 用 html-explainer 做一条约 60 秒的中文横版视频，向新手解释「为什么月亮有时白天也看得见」。交付 MP4、SRT 和一张 16:9 封面。先给我解说词和 10 秒样片。

常用交付文件位于**视频项目**的 `out/`。

| 文件 | 用途 |
|---|---|
| `preview.mp4` | 样片 |
| `<slug>.mp4`、`<slug>.srt`、`<slug>.vtt` | 成片和外挂字幕 |
| `cover_169.png`、`cover_34.png`、`cover_916.png` | 按需交付的封面 |
| `qc_report.md`、`qc_sheet.jpg` | 质量报告和抽帧速览 |

手动制作时，用 `new_project.py` 创建项目，填写 `narration.json` 和 `project.json`，再制作 `frames/` 里的场景。从建项、配置渲染通道到交付的命令见 [PowerShell 流水线](SKILL.md#powershell-流水线)。

## 升级与已有项目

- 使用当前维护仓库的版本更新 Skill 目录，再跑一次环境自检。已有视频项目继续使用原来的独立目录。
- 渲染器从项目的 `consent.json` 读取已确认的 `render_channel`。旧项目缺少记录时，用 `gate_check.py --init` 建模板，再记录实际选用的通道，例如 `{"render_channel":{"choice":"png-fast","decided_by":"user"}}`。
- 首次迁移旧中间帧时完整渲染一次，建立新的缓存记录。之后，输入与设置一致的任务可用 `--resume`；只改了个别场景且时间轴和共享素材一致时可用 `--only`。预览和终稿使用不同缓存。

具体修订步骤见 [流程指南](references/workflow-guide.md#修订现有项目)。画质、帧率和截图通道见 [渲染档位](references/render-profiles.md)。

## 常见问题

| 现象 | 怎么处理 |
|---|---|
| Codex 找不到 Skill | 确认 `SKILL.md` 位于 `~/.agents/skills/html-explainer/` 或项目中的对应路径。更新未出现时重启 Codex |
| 自检报 Chromium 启动失败 | 先检查本机 Chrome 或 Edge。自定义安装位置可用 `BROWSER_PATH` 指定可执行文件 |
| pip 下载报 `IncompleteRead` | 下载提前中断。先用已有 Python 环境自检，确认确实缺包时再补装 |
| 渲染报 `consent.json` 缺失或通道不一致 | 用 `gate_check.py --project <视频项目> --show` 查看记录，补填已选通道或让渲染命令直接沿用记录 |
| 配音返回 `NEXT_ACTION=fill_env` | 在本机生成的 `tts.env` 中填好凭据，再用已选的引擎和音色继续 |

## 打包

在**源码仓库**根目录用当前 Python 运行 `python package_skill.py`，ZIP 默认生成在 `dist/`。加 `--with-deps` 可带上已安装的 `playwright-core`。目标机器仍需 Python、Node.js、浏览器和 FFmpeg。归档会附带锁文件、许可证及第三方声明。

## 来源与许可

本仓库基于 Moh 的 [上游 html-explainer](https://github.com/OneMoh/html-explainer)。原项目的版权与 MIT 许可证随仓库保留。风格目录和 GSAP 等第三方内容的出处及适用条款见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
