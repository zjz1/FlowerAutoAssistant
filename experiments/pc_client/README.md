# PC 微端实验区

> 状态：实验性（不进入主体、不进入发行包）
> 日期：2026-12-06
> 最终方案：[PC_CLIENT_PLAN.md](./PC_CLIENT_PLAN.md)
> 预研报告：[PC_CLIENT_FEASIBILITY.md](./PC_CLIENT_FEASIBILITY.md)

本目录用于「小花仙 PC 微端」的预研、探测与实验实现。**P0 通过前不修改主体项目**
（`flows/`、`ocr_engine/`、`config/`、`webui/`、`webui.html`、`daily.json` 等）。

## 目录

```text
experiments/pc_client/
├── PC_CLIENT_FEASIBILITY.md   预研报告（外部侧边对话产出，已审阅/修正）
├── PC_CLIENT_PLAN.md          最终执行方案（P0-P5、门槛、文件影响）
├── probe/                     P0 只读探测脚本（如 pc_probe.py）
└── evidence/                  P0 截图 / OCR / 探测输出（先脱敏）
```

## 规则

1. 实验代码不得被主体 import；不得直接改主体流程或配置。
2. P0 只读；任何无害点击须用户明确确认后执行。
3. P0 的 Q1/Q2/Q3/Q5 不过则停止，不进入 P1。
4. 只有用户确认 P0/P1 通过后，才把稳定部分以独立提交合并进主体。
5. 不写死 hWnd/绝对坐标；窗口按 exe/类名/标题配置匹配。
6. 不提交本机绝对路径、账号、密钥；`evidence/` 入库前先脱敏。
7. 主闸门仍会做语法检查；实验脚本保持可解析。

## 当前状态

- **P0 未开始**：等待微端 exe / 启动方式 / 窗口信息，以及用户对前台占用、无害点击、DPI 测试的确认。
- 下一步：按 `PC_CLIENT_PLAN.md` §5 执行 P0，产出 `PC_PROBE_REPORT.md` 与 `evidence/` 截图。
