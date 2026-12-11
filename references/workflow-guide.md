# 流程指南

[Skill 入口](../SKILL.md)有完整的调用顺序。这里说明制作约束、确认记录和已有项目修订。

## 调研与解说词

- 围绕用户提供的原文、事实和目标受众写。数据在 `research/调研.md` 记录指标、时间范围、单位、统计主体和一手出处。更新时效性数据后再定稿，旁白、画面和封面沿用同一口径。
- 解说词使用 `narration.json` 的 `[{ "id": "intro", "text": "第一块|第二块" }]` 格式。每个场景一个稳定 ID，`project.json.order` 指定播放顺序。可用 `chapters: [{ "title": "原理", "startSegment": "mechanism" }]` 加进度节点。
- 在对话里确认引擎和音色，再将选择写入 `consent.json`。候选可用 `tts_setup.py --list-voices --provider <引擎>` 查看。配置时传入 `--provider <已选引擎> --voice <已选音色>`。项目里已有的设置可用 `--status` 查询。火山的 `--check` 会发出一次合成请求，安排在音色确认后。 [火山 TTS 指南](volcano-tts.md)
- 如果实际时长偏离目标，优先删减或扩展解说词。修改后重新运行配音、时间轴和字幕，配音缓存会复用原样保留的段落。

## 分镜与场景

在 `script/storyboard.md` 为每场记录画面重点、尺寸、动画意图和旁白锚点。长片可先做少量代表场景，用单帧速览检查统一的配色、字体和布局，再批量制作。

| 场景 | 视觉表达 | 节拍 |
|---|---|---|
| hook | 双卡展示同一指标的两个值，数值为视觉重点 | 右卡从 `B('右边卡片')` 起播，结论跟随 `B('结果')` |

- 从项目内 `frames/_template.html` 改出各场景，选用本地 [风格目录](style-catalog.md) 中明确的布局、字号和动效规范。需要混用风格时，用已确定的候选 ID 收窄 `style_director.py --allow <id>` 的范围。
- `B()` 和 `Be()` 采用前缀匹配，引用该场 `frames/<id>.beats.js` 中实际存在的字幕块。运动跨场复用时共享主题变量和写法。字幕占用区以及亮底的变量覆盖见 [场景契约](frame-contract.md)。
- 依序运行 `check_beats_refs.py`、`lint_frames.py` 和 `check_layout.mjs`，然后通过 `peek_frame.mjs --at-sec` 检查关键时刻。完整视频渲染前确认所有 `order` 中的场景都已写好。

## 确认记录与渲染

用户已经给出值时直接记录。缺少会影响交付的选择时集中询问。用 `gate_check.py --init` 建空白 `consent.json`。每项使用 `{"choice": 已确定的值, "decided_by": "user"}`。

| 阶段 | 字段 |
|---|---|
| `--phase scenes` | `theme`、`style`、`form`、`voice`、`duration_sec`、`cover` |
| `--phase render` | `render_channel` |

配音时，配置和合成脚本会检查已记录的引擎与音色是否匹配。场景开工前用 `--phase scenes` 检查制作选项，视频渲染时用 `--phase render` 检查通道。记录用户确认或明确授权后实际采用的选项。

```json
{
  "voice": {
    "choice": { "provider": "volcano", "voice": "zh_male_m191_uranus_bigtts" },
    "decided_by": "user"
  },
  "render_channel": { "choice": "png-fast", "decided_by": "user" }
}
```

`--preview 30` 输出 `out/preview.mp4`。预览和终稿使用独立的工作目录。预览需要保留中间帧时加 `--keep-frames`。画质、通道、帧率和快门的权衡见 [渲染档位](render-profiles.md)。

## 修订现有项目

1. 用户给了时间点时，运行 `frame_at.py --project <项目> --at 1:23`。有渲染元数据时按实际成片帧率定位。
2. 只修改场景的视觉或局部字幕且时间轴和共用素材保持一致时，沿用原设置，运行 `render_video.mjs <项目> --only <id,id>`。若影响长度、场景起点、画质、帧率或共用资产，则完整重渲。
3. 旁白和语速变化时重跑 `tts_build.py` → `timeline_build.py` → `subs.py`，检查被改动的 `B()` 或 `Be()` 引用。
4. 同一轮渲染中断后用相同输入和设置加 `--resume`。需要从已验证的帧重新编码时用 `--mux-only`。旧项目首次使用新缓存校验时，先完整渲染建立帧缓存记录。

## 验收与交付

- 读取 `out/qc_report.md`，确认帧数、时长与音轨对齐，并打开 `out/qc_sheet.jpg` 检查场景重点、字体、字幕安全区和关键画面。
- 按用户所需画幅生成封面，再用 `check_cover.mjs` 检查。排版和安全区见 [封面指南](cover-guide.md)。
- 交付 MP4、指定封面及 SRT/VTT；按需附事实来源、音色和要向发布方交代的设置。
