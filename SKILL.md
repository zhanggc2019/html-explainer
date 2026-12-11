---
name: html-explainer
version: 2.0.11
description: 把主题、文章或文档制作成科普、教学、产品讲解视频，交付 MP4、配音、词级字幕与封面。适用于 HTML 讲解视频、explainer video、MG 视频、单独制作封面，或修复现有 html-explainer 项目的画面、字幕与音画节拍。使用 HTML、CSS 和 GSAP 逐帧渲染。
agent_created: true
---

# html-explainer

制作可逐帧定位的原创讲解视频。每个场景使用独立 HTML，画面节拍和硬字幕共用配音词级时间戳。内置 23 个风格规范，使用本地 GSAP、模板和动效库。

## 选择任务入口

| 用户要做什么 | 从哪里开始 |
|---|---|
| 从主题、文章或定稿文案做成视频 | 走下面的「新片」。已有文案、素材、画幅或音色时直接沿用明确选择。 |
| 单独做封面 | 读 [封面指南](references/cover-guide.md)。新建项目壳或沿用已有项目，按实际画幅构图。只运行 `cover_build.mjs`、`check_cover.mjs`，用 `--only` 指定规格。参考 [封面模板](assets/cover-template.html)。 |
| 修现有视频、场景或字幕 | 先读项目的 `project.json`, `layout.json` 和当前产物。给了时间点就用 `frame_at.py --project <项目> --at 1:23` 定位。读 [流程指南](references/workflow-guide.md#修订现有项目)。 |
| 做宣传片或动效展示 | 读 [宣传片指南](references/showcase-mode.md) 或 [动作库展示指南](references/library-showcase.md)。 |

## 运行环境

Python 最低支持 3.9，Windows 上的 3.12 和 3.13 都可使用。优先用指定的 `PY` 或已激活的虚拟环境。在 WorkBuddy 沿用其托管 Python，先自检再决定是否补装依赖。其他依赖为 Node 20+、Chrome/Edge 或 Playwright Chromium，以及 FFmpeg。Bash 可运行 `bash setup_env.sh`。PowerShell 示例从 Skill 根目录执行。

```powershell
$skill = (Get-Location).Path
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

看到「环境就绪」即可使用。仅在自检报缺项时考虑加 `--install`。需要单独隔离依赖时再建 `.venv`，并将 `PY` 指向它。

常规自检只覆盖公共依赖。选用 Edge 配音时，可给 `setup_env.py` 加 `--provider edge` 检查，缺项时再加 `--install`。火山配音使用公共依赖，凭据由火山接口读取。引擎用 `--provider volcano` 或项目的 `provider` 字段指定。

渲染工具在 Skill 目录，`--project` 或 Node 命令的位置参数指向视频项目目录。PowerShell 用 `&` 调用有空格的可执行路径。

## 新片

1. **定交付范围并建项目。** 一次收齐缺少的时长、语言、视频画幅、封面规格和视觉方向。用户明确说「你决定」时，记下自己据此选的值。配色和风格可给少量相关候选。按已确认的画幅、语言和目标帧率创建项目。
2. **解说词、配音与时间轴。** 涉及事实和数据时先核对来源，写入 `research/调研.md`。将定稿写入 `narration.json`，并让 `project.json.order` 与场景 ID 一致。用 `|` 切字幕块，中文通常每块不超过 16 字。**先确认音色再试音或合成。** 用户尚未指定音色或授权代选时，运行 `tts_setup.py --list-voices --provider <引擎>`，在对话中提供相关候选并等待用户选择。将选定的引擎和音色 ID 记入 `consent.json` 的 `voice`，再传入 `--provider` 和 `--voice`。选择火山时先读 [火山 TTS 指南](references/volcano-tts.md)，由用户本人在 `tts.env` 填密钥。收到 `NEXT_ACTION=fill_env` 后暂停该步骤，继续处理独立的内容工作。
3. **分镜、场景和静态验证。** 将配色、风格、形态、音色、时长、封面规格记入 `consent.json`，先跑 `--phase scenes`。按 [风格目录](references/style-catalog.md) 和 [场景契约](references/frame-contract.md) 从 `frames/_template.html` 构建场景。需要自动编排时运行 `style_director.py`，用 `--allow <风格ID>` 限定用户选定的候选池。渲染前运行节拍检查、静态 lint 和布局检查。
4. **确认通道后打样。** 将已确定的通道写入 `consent.json` 的 `render_channel`，再跑 `--phase render` 和预览。纯图形通常选 `png-fast`，满幅照片或重合成可选 `jpeg q95`，精细 PNG 用 `png`，快速样片可用 `jpeg q82`。渲染器从确认记录读取通道。换通道时更新对应记录。分辨率、帧率和快门按交付要求选择，默认选择见 [渲染档位](references/render-profiles.md)。需要局部运动模糊时用 `--shutter-only <场景ID>`。
5. **终稿、QC 和封面。** 需要用户审样时先交付 `out/preview.mp4`。按约定输出终稿，运行 `qc_check.py` 并看抽帧，检查字幕遮挡、事实数字和关键节拍。封面按实际画幅独立排版、生成并检查。常用规格为横版 1920×1080、主页 1440×1080、竖版 1080×1920。

### PowerShell 流水线

```powershell
$project = 'D:/Videos/my-video'
$py = $env:PY
$provider = '<已选引擎 edge 或 volcano>'
$voice = '<已选音色 ID>'
& $py "$skill/scripts/new_project.py" $project my-video --topic "主题" --fps 30
# 写入已确认的解说词、场景顺序，以及 consent.json 中的引擎和音色
& $py "$skill/scripts/tts_setup.py" --project $project --provider $provider --voice $voice
& $py "$skill/scripts/tts_build.py" --project $project --provider $provider
& $py "$skill/scripts/timeline_build.py" --project $project
& $py "$skill/scripts/subs.py" --project $project
# 填写用户已确认的场景制作选项
& $py "$skill/scripts/gate_check.py" --project $project --phase scenes
# 完成分镜及 frames/<场景ID>.html 后运行
& $py "$skill/scripts/check_beats_refs.py" --project $project
& $py "$skill/scripts/lint_frames.py" --project $project
node "$skill/scripts/check_layout.mjs" $project
# 将选定的渲染通道写入 consent.json 后运行
& $py "$skill/scripts/gate_check.py" --project $project --phase render
node "$skill/scripts/render_video.mjs" $project --profile draft --preview 30
# 样片通过后输出终稿并核对
node "$skill/scripts/render_video.mjs" $project
& $py "$skill/scripts/qc_check.py" --project $project
# 完成约定画幅的封面 HTML 后生成并检查，例如横版与主页封面
node "$skill/scripts/cover_build.mjs" $project --only '169,34'
node "$skill/scripts/check_cover.mjs" $project --only '169,34'
```

每步检查退出码再继续。建项目时会生成空白确认记录，已有项目可用 `gate_check.py --init` 补建。七个记录字段及阶段关系见 [确认记录与渲染](references/workflow-guide.md#确认记录与渲染)。

## 画面与交付要点

- HTML 时间轴暴露为 `window.__tl`，用本地资源。旁白切块的动画锚点用 `B('块文本前缀')` 和 `Be(...)`。把视觉重点留在字幕带外。
- 先用 `peek_frame.mjs <项目> <场景ID> --at-sec 1,3` 看关键帧。需要判断对齐时加 `--guides`。亮底帧按 [场景契约](references/frame-contract.md) 检查字幕对比度。
- 预览帧在 `render/preview/`，正式帧在 `render/frames/`。同一组输入中断可用 `--resume`。只改场景 HTML 或该场的字幕时用 `--only <场景ID>`，共享素材或时间轴变化后完整重渲。
- 输出成片、需要的封面和 `out/<slug>.srt/.vtt`。复核 `out/qc_report.md`、`out/qc_sheet.jpg` 和封面检查结果。保留关键事实出处。

动效写法见 [动效库](references/motion-library.md)，风格改编见 [模板指南](references/template-guide.md)，渲染排障见 [经验索引](references/lessons.md)。跨 Agent 安装与发布见 [README](README.md)。
