# 健身记录与静态网页执行规划（实施版）

> 依据：[`nanli-fitness-github.md`](./nanli-fitness-github.md) 与 2026-12-22 的补充说明。实施入口见 [`README.md`](./README.md)。

## 已确定的使用方式

- **公开网页：** 使用 GitHub Pages，目标域名 `fitness.natt.cc`。仓库及网页完全公开。
- **更新入口：** 你在 Codex 对话中输入训练、体重、设备截图或主观感受。Codex 核对、整理数据，重新生成网页并提交 Git。
- **训练节奏：** Day A → Day B → Day C 松散循环，每周不固定日期；独立跑步不推进力量训练循环。机动变化由你说明，Codex 记录原计划、实际内容、原因及新顺序。
- **当前换序：** 12-20 跑了 8.71 km，12-21 原定 Day A 与 Day B 对调，当日实际完成 Day B。下一练 Day A（日期待定），随后 Day C，再回到常规 A→B→C。

## 网页要解决的问题

| 需求 | 第一版实现 |
| --- | --- |
| 客观记录过程 | 每次训练显示动作、组数、负重、距离、时长和设备心率；缺失项保留为空 |
| 主观记录感受 | 每次训练显示体感与当日背景；未来输入可继续补充 RPE、RIR、疼痛程度和恢复感受 |
| 回看过往练习 | 训练记录按日期倒序，可按 A/B/C/跑步筛选并展开详情 |
| 看清下一练 | 首页显示当前 Day、动作清单、换序原因、后续顺序和上次同类训练参考 |
| 身体趋势 | 体重、体脂秤体脂率、体成分表和睡眠基线；近似体重不参与曲线或均值 |
| 持续维护 | JSON 原始数据、校验与静态网页生成脚本，Git 保存每次修改历史 |

## 数据与项目结构

```text
data/fitness.json          训练、体重、睡眠、下一练计划与训练模板的唯一结构化数据源
nanli-fitness-github.md    迁移前总档案，保留原文供追溯
scripts/advance_plan.py   按实际完成的力量训练推进松散循环
scripts/build_site.py     校验数据并生成页面
docs/index.html            GitHub Pages 的网页入口
docs/styles.css            页面样式
docs/app.js                训练类型筛选
docs/CNAME                 目标域名
README.md                  更新与发布操作说明
```

第一版使用 JSON，因为一次训练包含不同数量的动作、设备记录和跑步分段，嵌套结构便于完整保留原始含义。新记录从现在起写入 JSON；旧总档案只作为迁移来源，不再追加日志，以免出现两份不一致的数据。网页是生成结果，可以随时重建。

**数据口径：** 所有记录保留日期和来源。近似测量显式标记；不同设备的读数分别保留；疑似心率伪影标注原因。未知的重量、次数、RIR 或腰围不推测填充。体脂秤及手表估算值用于观察趋势，不自动决定训练或医疗行动。

## 日常更新流程

1. 你在对话中说明当天发生的事，可以只发一条体重，也可以发完整训练和设备截图。
2. Codex 将确定的事实写入 `data/fitness.json`，把体感和换序背景保留在相应训练中；模糊字段保持空白，并在回复中指出。
3. 新增力量训练后运行循环推进脚本。若实际类型与计划不同，先依据你的说明修改后续顺序，再推进；跑步和休息日不改变下一练类型。
4. 运行网页生成脚本，检查新记录、下一练和趋势图，提交并推送至 `main`。GitHub Pages 随后更新公网网页。

## 发布步骤与状态

| 步骤 | 状态 | 验收点 |
| --- | --- | --- |
| 迁移既有记录 | 已完成 | 6 次训练、6 条体重、3 条睡眠记录，包含 12-21 换序原因 |
| 构建静态网页 | 已完成本地版 | 下一练、历史筛选、趋势与手机布局可查看 |
| 建立公开 GitHub 仓库 | 已完成 | [NattLi/fitness](https://github.com/NattLi/fitness) 包含源数据与 `/docs`；Pages 发布源为 `main` / `/docs` |
| 配置自定义域名 | 已完成 | Pages 已通过 `fitness.natt.cc` 的 DNS 检查；Cloudflare 的 `fitness` CNAME 指向 `NattLi.github.io` |
| 验证公网访问 | 已完成 | TLS 证书已获批准，已开启强制 HTTPS；[公网网站](https://fitness.natt.cc/)返回 HTTP 200，页面包含下一练计划 |

GitHub Pages 已从 `/docs` 成功构建，域名 DNS 检查和 HTTPS 验证均已通过。[GitHub 官方说明](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)要求子域名 CNAME 指向用户的 `<user>.github.io`，不包含仓库名。

## 后续迭代

连续使用一段时间后，再看是否值得加腰围、静息心率、HRV 趋势、周复盘、照片对比或设备数据导入。以实际记录习惯为准，不为尚无数据的指标先做复杂功能。
