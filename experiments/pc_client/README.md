# PC / 网页端适配实验区（暂不开发）

> 状态：**暂不开发（2026-12-07 评估结论）**
> 最终报告：[FINAL_REPORT.md](./FINAL_REPORT.md)
> 技术预案：[PC_CLIENT_PLAN.md](./PC_CLIENT_PLAN.md)

本目录归档「小花仙 PC 微端 / 网页端」的预研、补充分析与执行预案。项目评估后决定
**暂不开发**；主体继续使用 MuMu + ADB。本目录内容不进入主体 import，也不进入发行包。

## 目录

```text
experiments/pc_client/
├── FINAL_REPORT.md                最终评估报告（结论、依据、重启条件）
├── PC_CLIENT_FEASIBILITY.md       PC 微端预研（原始报告）
├── PC_CLIENT_MAA_SUPPLEMENT.md    MAA 输入模式补充 + 审阅修正
├── WEB_CLIENT_FEASIBILITY.md      网页端预研 + 审阅修正
├── PC_CLIENT_PLAN.md              P0-P5 执行方案（技术预案，未执行）
├── probe/                         P0 探测脚本（空）
└── evidence/                      P0 证据（空）
```

## 规则

1. 实验代码/文档不进入主体 import、不进入发行包。
2. 未来重启时先读 `FINAL_REPORT.md` §6 的重启条件与 §8 的未验证清单。
3. P0 只读；任何无害点击须用户明确确认后执行。
4. 只有 P0/P1 通过并经用户确认，才把稳定部分以独立提交合并进主体。
5. 不写死 hWnd/绝对坐标；窗口按 exe/类名/标题配置匹配。
6. 不提交本机绝对路径、账号、密钥；`evidence/` 入库前先脱敏。

## 当前状态

- **暂不开发**：P0 未执行，`probe/`、`evidence/` 为空。
- 主体无运行代码改动；ADB/MuMu 保持默认。
- 重启条件：MuMu/ADB 不可用、接受前台占用、放宽注入红线、或具备专用机/虚拟机等；详见最终报告。
