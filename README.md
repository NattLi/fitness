# Natt Fitness

个人训练档案与静态网页。网页入口为 [`docs/index.html`](docs/index.html)，公开仓库为 [NattLi/fitness](https://github.com/NattLi/fitness)，域名为 `fitness.natt.cc`。历史总档案保留在 [`nanli-fitness-github.md`](nanli-fitness-github.md)；从现在起，新增记录写入 [`data/fitness.json`](data/fitness.json)，网页由脚本重新生成。

## 当前状态

- 已迁移 2026-12-09 至 12-21 的 6 次训练、6 条体重记录和 3 条睡眠记录。
- 12-21 原定 Day A，因前一天 8.71 km 户外慢跑而与 Day B 对调。下一练 Day A，随后 Day C，之后回到 A→B→C 松散循环。每周没有固定训练日。
- 网站完全公开；数据、原文档和生成的页面都会进入同一个公开仓库。不要把密码、密钥或不打算公开的内容写入项目。
- GitHub Pages 已设置为 `main` 分支的 `/docs` 目录，Cloudflare 已添加 `fitness` CNAME（DNS only）；权威 DNS 和公共解析器已返回正确记录，GitHub 已通过域名检查并开启强制 HTTPS。[公网网站](https://fitness.natt.cc/)已通过 HTTPS 验证。

## 本地生成与预览

需要 Python 3，无第三方依赖。

```sh
python3 scripts/advance_plan.py
python3 scripts/build_site.py
python3 -m http.server 8765 --directory docs
```

浏览器打开 `http://localhost:8765`。`build_site.py` 会验证训练 ID、日期、身体数据范围、下一练计划，并生成 `docs/index.html`。生成过程不会改动原始数据。

## 每次在 Codex 对话里记录

### 从网页导入训练时备注

在网站的「下一练」中点击「填写训练时备注」。展开动作后填入实际重量、组数、每组次数和体感。重量可注明负重、每侧负重、辅助或自重。每组不同的话展开「逐组调整重量和次数」，留空的项会采用统一值。有氧可填写时长、距离和平均心率，也可以添加临时动作或标记跳过。

每项可标记完成，填写中的项目也会保留。结束后点击「保存 JSON」，把下载的文件发给 Codex 即可。草稿保存在当前浏览器，换设备或清除浏览器数据后可能无法恢复。开始下一次记录时点击「清空本机草稿」载入当前计划，已下载的文件不受影响。

导出文件使用 `schema_version: 1` 和 `source: "web_session_notes"`。Codex 应读取 `date`、`plan_type`、`exercises`、`session_feeling` 和 `context`。力量动作的 `sets` 包含逐组的 `load_kg` 和 `reps`，`load_kind` 说明重量含义。空值表示未提供。动作状态分别为 `completed`、`skipped`、`partial` 和 `unrecorded`。只把确认完成的内容写成实际训练，保留部分记录和跳过原因，必要时核对实际训练类型再推进循环。网页不会自动提交数据。Codex 更新公开仓库前应按用户提供的内容整理记录。

可以直接说“今天练了腿……”“今早体重 83.8 kg……”或发送设备截图。Codex 后续按以下顺序处理：

1. 对照原话和截图，在 `data/fitness.json` 增加一条训练、体重或睡眠记录。没有提供的字段用 `null`；近似值加 `"approximate": true`。每次训练保留客观记录、主观体感、设备来源和异常说明。
2. 如果新增的是力量训练，运行 `python3 scripts/advance_plan.py`。它只在实际类型与当前计划一致时自动推进；若你临时换序，先把你确认的新顺序及原因写入 `plan`，再推进。独立跑步不改变 A/B/C 顺序。
3. 更新 `updated_through`，运行 `python3 scripts/build_site.py`，检查首页的下一练、该次训练详情和趋势图。网页中不推测未提供的数值。
4. 将数据和生成网页一起提交到 Git，推送至 `main` 分支。GitHub Pages 从 `/docs` 发布。

训练记录的 `id` 建议为 `YYYY-MM-DD-a`、`YYYY-MM-DD-b`、`YYYY-MM-DD-c`、`YYYY-MM-DD-run`；同日多次可在尾部加序号。`telemetry` 为各设备各一条；`heart_rate` 只写展示主值并说明来源。`exercises` 记录实际每组内容，不把模板当成已完成。`feeling` 保留体感原意，`context` 记录换序、天气、器械等背景。

`plan.sequence_before_regular_cycle` 表示回到普通循环前仍待完成的模块。当前为 `["A", "C"]`；完成 A 后变为 `["C"]`，完成 C 后清空并回到 A。常规循环之后按 A→B→C 逐次推进，不按星期排课。

## GitHub Pages 与域名

当前仓库为 **Public**，Pages 发布源是 `main` / `/docs`，自定义域名为 `fitness.natt.cc`。Cloudflare 已添加：

```text
类型    主机名     目标
CNAME   fitness    NattLi.github.io
```

GitHub 的[自定义域名文档](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)说明，子域名 CNAME 应指向 `<user>.github.io`，不包含仓库名。GitHub Pages 的 TLS 证书已获批准，Enforce HTTPS 已开启；[公网网站](https://fitness.natt.cc/)返回 HTTP 200。

## 数据说明

体重图与 7 日均值排除标有 `approximate` 的测量。图表只展示已有记录；设备估算的体脂、热量、恢复时间等不用于自动作训练或医疗判断。既有原档案中的训练目标与康复原则仍可查阅，但后续若要改变训练安排，以你明确提供的新信息为准。
