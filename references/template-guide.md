# 风格改编指南

从项目的 `frames/_template.html` 起步，按 [风格目录](style-catalog.md) 的条目做成独立 HTML。风格目录提供原模板的设计规范与来源，本地场景模板提供可执行的 HTML 和时间轴。

1. **取画面骨架。** 先选对内容和时长，再挑目录里有根据的版式、字号层级、字体与时序。标为 `rich` 的风格可直接参考详细规范；只有简述的条目可作为方向，按当前内容构图，或换用细节更完整的近邻风格。
2. **适配主题及字幕。** 把强调色和幕底落入主题变量，统一用本地系统字体。底部 80–170px 的字幕带留空，文本内容使用定稿中核对过的信息。
3. **编写可定位的时间轴。** 使用 CSS `@keyframes` 或本地 GSAP 表达入场与过渡。将主时间轴注册到 `window.__tl`，需要和吐字同步的节拍用 `B()`。具体约束见 [场景契约](frame-contract.md)。
4. **检查关键状态。** 用 `peek_frame.mjs <项目> <id> --at-sec 1,3` 取样，用节拍检查、lint 和布局检查验证。

| 内容需求 | 推荐风格 |
|---|---|
| 开场、章节分隔 | `frame-bold-signal`、`frame-bold-poster` |
| 极简留白 | `frame-build-minimal` |
| 单个关键数字 | `frame-pentagram-stat`、`frame-nyt-graph` |
| 数据对比或趋势 | `frame-data-chart-nyt` |
| 概念关系或流程 | `frame-takram-organic`、`frame-decision-tree` |
| 科技氛围 | `frame-glitch-title`、`vfx-text-cursor` |
| 金句或引用 | `frame-electric-studio` |
| 品牌收尾 | `frame-logo-outro` |
| 电影感空镜 | `frame-light-leak-cinema` |

短片花 `frame-bold-signal` 适合 3–6 秒。需要更长的信息停留时，可优先考虑 Swiss Grid、Kinetic Type、NYT Graph 或 Warm Grain。
