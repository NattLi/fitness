#!/usr/bin/env python3
"""Validate the fitness ledger and build a dependency-free GitHub Pages site."""

from __future__ import annotations

import html
import json
from datetime import date, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "fitness.json"
OUT = ROOT / "docs"
YING_DATA = ROOT / "data" / "ying.json"

EXERCISE_ALIASES = {
    "史密斯架深蹲": ("史密斯架深蹲", "史密斯深蹲"),
    "辅助引体向上": ("辅助引体向上", "辅助引体"),
    "坐姿推胸 / 微上斜推胸": ("坐姿推胸", "微上斜推胸"),
    "正向蝴蝶机夹胸": ("正向蝴蝶机夹胸", "正向夹胸"),
    "哑铃侧平举": ("哑铃侧平举", "侧平举"),
    "反向蝴蝶机飞鸟": ("反向蝴蝶机飞鸟", "反向飞鸟"),
    "坐姿髋内收 / 髋外展": ("髋内收", "髋外展"),
    "核心 + 提踵": ("核心", "提踵"),
}


def h(value):
    return html.escape(str(value), quote=True)


def previous_reference(exercise, workout):
    if not workout:
        return "暂无同类训练记录"
    name = exercise["name"]
    aliases = EXERCISE_ALIASES.get(name, (name,))
    matches = [actual for actual in workout.get("exercises", [])
               if any(alias in actual for alias in aliases)]
    if matches:
        return "；".join(matches)
    if any(term in name for term in ("有氧", "跑步机", "坡度快走")):
        return workout.get("cardio") or "上次未记录有氧内容"
    return "上次未记录对应动作"


def validate(data):
    assert data["schema_version"] == 1
    assert data["cycle"] == ["A", "B", "C"]
    assert data["plan"]["next"] in data["templates"]
    pending = data["plan"]["sequence_before_regular_cycle"]
    if pending:
        assert pending[0] == data["plan"]["next"]
    seen = set()
    for workout in data["workouts"]:
        assert workout["id"] not in seen, f"Duplicate workout: {workout['id']}"
        seen.add(workout["id"])
        date.fromisoformat(workout["date"])
        assert workout["type"] in {*data["cycle"], "RUN", "OTHER"}
        assert workout["title"]
        for reading in workout["telemetry"]:
            assert reading["device"]
    for collection in ("body", "sleep"):
        for item in data[collection]:
            date.fromisoformat(item["date"])
            assert item["source"]
    for item in data["body"]:
        if item["weight_kg"] is not None:
            assert 20 <= item["weight_kg"] <= 300
        if item["body_fat_pct"] is not None:
            assert 0 <= item["body_fat_pct"] <= 100
    assert len({(x["date"], x.get("time")) for x in data["body"]}) == len(data["body"])
    latest_date = max([x["date"] for x in data["workouts"] + data["body"] + data["sleep"]])
    assert data["updated_through"] >= latest_date, "updated_through is older than the latest record"


def metric(value, suffix="", decimals=0):
    if value is None:
        return "—"
    return f"{value:.{decimals}f}{suffix}" if isinstance(value, (int, float)) else f"{value}{suffix}"


def profile_switch(active):
    return '<nav class="profile-switch" aria-label="切换训练档案"><span>训练档案</span>' + "".join(
        f'<a href="{url}"{" aria-current=page" if name == active else ""}>{name}</a>'
        for name, url in (("Natt", "index.html"), ("Ying", "ying.html"))
    ) + '</nav>'


def chart_svg(points, key, title, suffix, color):
    if not points:
        return f'<div class="empty-chart">{h(title)}：尚无数据</div>'
    left, right, top, bottom = 45, 660, 24, 182
    low = min(v for _, v, _ in points)
    high = max(v for _, v, _ in points)
    pad = max((high - low) * .22, .15 if key == "weight_kg" else .1)
    low, high = low - pad, high + pad
    first, last = points[0][0], points[-1][0]
    span = max((last - first).days, 1)
    xcoord = lambda d: (left + right) / 2 if first == last else left + (d - first).days / span * (right - left)
    ycoord = lambda v: bottom - (v - low) / (high - low) * (bottom - top)
    line = " ".join(f"{xcoord(d):.1f},{ycoord(v):.1f}" for d, v, _ in points)
    grid = "".join(
        f'<line x1="{left}" x2="{right}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/>'
        f'<text x="4" y="{y+4:.1f}" class="axis">{h(metric(high-(high-low)*i/3, "", 1))}</text>'
        for i, y in enumerate([top, top + (bottom-top)/3, top + 2*(bottom-top)/3, bottom])
    )
    dots = []
    for i, (d, v, time) in enumerate(points):
        label = f'{d.isoformat()}{(" " + time) if time else ""} · {metric(v, suffix, 2 if key == "weight_kg" else 1)}'
        dots.append(
            f'<g class="chart-point" tabindex="0" role="button" aria-label="{h(label)}" '
            f'data-label="{h(label)}" data-x="{xcoord(d):.1f}" data-y="{ycoord(v):.1f}">'
            f'<circle class="point-hit" cx="{xcoord(d):.1f}" cy="{ycoord(v):.1f}" r="14"/>'
            f'<circle class="point-dot" cx="{xcoord(d):.1f}" cy="{ycoord(v):.1f}" r="5" fill="{color}"/>'
            f'<title>{h(label)}</title></g>'
        )
    labels = (f'<text x="{left}" y="207" class="axis">{h(first.strftime("%m/%d"))}</text>'
              f'<text x="{right}" y="207" text-anchor="end" class="axis">{h(last.strftime("%m/%d"))}</text>') if first != last else (
              f'<text x="{(left + right) / 2}" y="207" text-anchor="middle" class="axis">{h(first.strftime("%m/%d"))}</text>')
    return (f'<svg viewBox="0 0 680 220" role="group" aria-label="{h(title)}，{len(points)} 个数据点">'
            f'{grid}<polyline points="{line}" fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<line class="chart-guide" y1="{top}" y2="{bottom}"/>{"".join(dots)}{labels}</svg>')


def line_chart(items, key, title, suffix, color, end, *, skip_approx=False):
    points = [(date.fromisoformat(x["date"]), x[key], x.get("time") or "") for x in items
              if x.get(key) is not None and (not skip_approx or not x.get("approximate"))]
    points.sort(key=lambda point: (point[0], point[2]))
    if not points:
        return f'<div class="empty-chart">{h(title)}：尚无数据</div>'
    ranges = [("all", "全部", None), ("30", "近 30 天", 30), ("7", "近 7 天", 7)]
    buttons = "".join(
        f'<button type="button" data-range="{value}" aria-pressed="{str(value == "all").lower()}">{label}</button>'
        for value, label, _ in ranges
    )
    views = []
    for value, _, days in ranges:
        selected = points if days is None else [p for p in points if end - timedelta(days=days - 1) <= p[0] <= end]
        views.append(f'<div class="chart-view" data-view="{value}"{" hidden" if value != "all" else ""}>'
                     f'{chart_svg(selected, key, title, suffix, color)}</div>')
    return (f'<div class="chart-interactive"><div class="chart-ranges" hidden aria-label="{h(title)}时间范围">{buttons}</div>'
            f'<div class="chart-wrap">{"".join(views)}</div>'
            f'<p class="chart-readout" hidden></p></div>')


def workout_card(item):
    kind = item["type"]
    label = "户外跑" if kind == "RUN" else f"DAY {kind}"
    tags = [f'{item["strength_sets"]} 组力量' if item["strength_sets"] is not None else None,
            item["cardio"],
            f'{item["distance_km"]:.2f} km' if item["distance_km"] is not None else None]
    tag_html = "".join(f'<span class="mini-tag">{h(t)}</span>' for t in tags if t)
    exercises = "".join(f'<li>{h(x)}</li>' for x in item.get("exercises", []))
    splits = "".join(f'<li>{h(x)}</li>' for x in item.get("splits", []))
    telemetry = "".join(
        '<div class="device-row"><strong>' + h(t["device"]) + '</strong><span>' +
        ' · '.join(h(v) for v in [t.get("duration"),
                  f'{t["hr_avg"]}/{t["hr_max"]} bpm' if t.get("hr_avg") is not None and t.get("hr_max") is not None else None,
                  f'{t["load"]} TL' if t.get("load") is not None else None,
                  f'有氧效果 {t["aerobic_effect"]}' if t.get("aerobic_effect") is not None else None,
                  f'无氧效果 {t["anaerobic_effect"]}' if t.get("anaerobic_effect") is not None else None,
                  f'设备建议恢复 {t["recovery_h"]} 小时' if t.get("recovery_h") is not None else None,
                  f'{t["energy_kcal"]} kcal' if t.get("energy_kcal") is not None else None,
                  f'活动 {t["active_kcal"]} / 总计 {t["total_kcal"]} kcal' if t.get("active_kcal") is not None and t.get("total_kcal") is not None else None] if v) +
        '</span>' + (f'<small>{h(t["note"])}</small>' if t.get("note") else '') + '</div>'
        for t in item["telemetry"]
    )
    return f'''<details class="workout-card" data-type="{h(kind)}" id="{h(item['id'])}">
      <summary><span class="date-block"><b>{h(item['date'][5:])}</b><small>{h(item['date'][:4])}</small></span>
        <span class="workout-heading"><span class="eyebrow">{h(label)}</span><strong>{h(item['title'])}</strong><span class="tag-row">{tag_html}</span></span>
        <span class="open-mark" aria-hidden="true">＋</span></summary>
      <div class="workout-detail"><div><h4>训练内容</h4>{f'<ul>{exercises}</ul>' if exercises else '<p>独立有氧训练</p>'}
        {f'<h4>分段</h4><ul class="split-list">{splits}</ul>' if splits else ''}</div>
        <div><h4>设备记录</h4>{telemetry or '<p>未记录</p>'}
        <h4>体感与背景</h4><p>{h(item.get('feeling') or '未记录')}</p><p class="muted">{h(item.get('context') or '')}</p></div></div>
    </details>'''


def build(data):
    OUT.mkdir(exist_ok=True)
    workouts = sorted(data["workouts"], key=lambda x: (x["date"], x.get("start") or ""), reverse=True)
    body = sorted(data["body"], key=lambda x: x["date"])
    latest_weight = next((x for x in reversed(body) if x.get("weight_kg") is not None and not x.get("approximate")), None)
    latest_fat = next((x for x in reversed(body) if x.get("body_fat_pct") is not None), None)
    end = date.fromisoformat(data["updated_through"])
    week = [x["weight_kg"] for x in body if x.get("weight_kg") is not None and not x.get("approximate")
            and end - timedelta(days=6) <= date.fromisoformat(x["date"]) <= end]
    week_avg = sum(week) / len(week) if week else None
    strength_week = sum(1 for x in workouts if x["type"] in data["cycle"] and end - timedelta(days=6) <= date.fromisoformat(x["date"]) <= end)
    next_kind = data["plan"]["next"]
    next_template = data["templates"][next_kind]
    notes_fields = "".join(
        f'<label class="note-field"><span>{h(x["name"])}</span>'
        f'<textarea data-name="{h(x["name"])}" rows="2" placeholder="填写实际重量、组数、次数或体感"></textarea></label>'
        for x in next_template["exercises"]
    )
    latest_run = next((x for x in workouts if x["type"] == "RUN" and x.get("distance_km") is not None), None)
    if latest_run:
        run_device = next((t for t in latest_run["telemetry"] if t.get("pace")), {})
        run_hr = (latest_run.get("heart_rate") or {}).get("avg")
        run_stats = "".join(
            f'<span><b>{h(value)}</b><small>{h(label)}</small></span>'
            for value, label in [
                (run_device.get("pace") or "—", "平均配速"),
                (f"{run_hr} bpm" if run_hr is not None else "—", "平均心率"),
                (run_device.get("duration") or "—", "用时"),
            ]
        )
        hero_metric = f'''<a class="feature-card" href="#{h(latest_run['id'])}" aria-label="查看 {h(latest_run['date'])} 的户外跑记录">
          <span class="feature-top"><span>最近户外跑</span><span aria-hidden="true">↗</span></span>
          <span class="feature-distance">{latest_run['distance_km']:.2f}<small>km</small></span>
          <span class="feature-stats">{run_stats}</span><span class="feature-date">{h(latest_run['date'])}</span></a>'''
    else:
        hero_metric = f'''<a class="feature-card" href="#next"><span class="feature-top"><span>下一练</span><span aria-hidden="true">↗</span></span>
          <span class="feature-distance">{h(next_kind)}</span><span class="feature-date">{h(next_template['title'])}</span></a>'''
    last_same = next((x for x in workouts if x["type"] == next_kind), None)
    previous_label = f'上次 {last_same["date"][5:]}' if last_same else "无上次记录"
    pending = data["plan"]["sequence_before_regular_cycle"]
    upcoming = " → ".join("Day " + x for x in pending) + " → 常规循环" if pending else "Day A → Day B → Day C · 松散循环"
    plan_rows = "".join(
        f'<li><span class="plan-number">{i:02d}</span><span class="plan-exercise"><strong>{h(x["name"])}</strong>'
        f'<small>{h(x["cue"])}</small><small class="last-reference">{h(previous_label)}'
        f' · {h(previous_reference(x, last_same))}</small></span><b>{h(x["target"])}</b></li>'
        for i, x in enumerate(next_template["exercises"], 1)
    )
    last_reference = "；".join(last_same["exercises"]) if last_same else "暂无同类训练记录"
    body_rows = "".join(
        f'<tr><td>{h(x["date"][5:])}</td><td><strong>{"约 " if x.get("approximate") else ""}{x["weight_kg"]:.2f}</strong></td>'
        f'<td>{metric(x.get("body_fat_pct"), "%", 1)}</td><td>{metric(x.get("muscle_kg"), " kg", 1)}</td><td>{h(x["source"])}</td></tr>'
        for x in reversed(body)
    )
    sleep_rows = "".join(
        f'<tr><td>{h(x["date"][5:])}</td><td>{x["duration_min"]//60} 小时 {x["duration_min"]%60:02d} 分</td><td>{h(x["score"])}</td><td>{h(x["source"])}</td></tr>'
        for x in reversed(data["sleep"])
    )
    site = f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <meta name="description" content="个人健身训练记录、下一练计划与身体趋势"><meta name="theme-color" content="#111211">
    <title>Natt Fitness · 训练档案</title><link rel="stylesheet" href="styles.css"></head><body>
    <header class="topbar"><a class="brand" href="#top"><span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 36 36"><path d="M5 27 12 9h6l-7 18zm10 0L22 9h6l-7 18zm10 0 5-13h5l-5 13z"/></svg></span><span>NATT <b>FITNESS</b></span></a>
      <nav aria-label="主导航"><a href="#next">下一练</a><a href="#history">训练记录</a><a href="#trends">身体趋势</a></nav>
      <span class="updated">记录更新至 {h(data['updated_through'])}</span></header>
    {profile_switch("Natt")}
    <main id="top"><section class="hero"><div class="hero-copy"><span class="section-kicker"><span class="live-dot"></span> YOUR TRAINING JOURNAL</span>
      <h1>每一次训练，<br><em>都有迹可循。</em></h1><p>看清下一步，回顾每一步。力量、有氧、体感和身体数据，放在同一份持续更新的档案里。</p>
      <div class="hero-actions"><a class="button primary" href="#next">查看下一练 <span>↗</span></a><a class="button ghost" href="#history">回看训练记录</a></div></div>
      <div class="hero-visual"><img src="track-hero.webp" alt="" fetchpriority="high" width="1736" height="2320">{hero_metric}<span class="visual-credit" aria-hidden="true">NATT / FIELD NOTES</span></div></section>
    <section class="stat-strip" aria-label="近期概况"><div><span>最近一次训练</span><strong>{h(workouts[0]['date'][5:])}</strong><small>{h(workouts[0]['title'])}</small></div>
      <div><span>近 7 天力量训练</span><strong>{strength_week}<small>次</small></strong><small>截至档案更新日</small></div>
      <div><span>最新准确体重</span><strong>{latest_weight['weight_kg']:.2f}<small>kg</small></strong><small>{h(latest_weight['date'])}</small></div>
      <div><span>近 7 天体重均值</span><strong>{metric(week_avg, '', 2)}<small>kg</small></strong><small>{len(week)} 次有效测量</small></div></section>
    <section class="content-section next-section" id="next"><div class="section-heading"><div><span class="section-kicker">01 / NEXT SESSION</span><h2>下一练</h2></div><p>按 A → B → C 松散循环，临时调整会写明原因。</p></div>
      <div class="next-grid"><article class="next-card" data-day="{h(next_kind)}"><div class="next-top"><span class="status-pill">{h(data['plan']['status'])}</span><span>{h('计划 ' + data['plan']['date']) if data['plan'].get('date') else '日期待定'}</span></div>
        <div class="next-title"><span>DAY {h(next_kind)}</span><h3>{h(next_template['title'])}</h3><p>{h(next_template['subtitle'])}</p></div>
        <div class="sequence"><span>后续顺序</span><strong>{h(upcoming)}</strong></div><p class="reason">{h(data['plan']['reason'])}</p></article>
        <article class="plan-card"><div class="card-title"><h3>训练清单</h3><span>计划目标 · 上次实练</span></div><ol>{plan_rows}</ol>
        <details class="reference"><summary>查看上次 Day {h(next_kind)} 的实际记录</summary><p>{h(last_same['date'] if last_same else '')} · {h(last_reference)}</p></details>
        <a class="notes-link" href="#session-notes">填写训练时备注 <span aria-hidden="true">↓</span></a></article></div>
      <section class="session-notes" id="session-notes" aria-labelledby="notes-heading">
        <div class="notes-heading"><span class="section-kicker">SESSION NOTES</span><h3 id="notes-heading">训练时备注</h3></div>
        <p class="notes-intro">直接填写每个动作的实际情况和感受，练完保存 JSON。</p>
        <noscript><p>填写和下载需要启用 JavaScript。</p></noscript>
        <form id="notes-form" data-plan-type="{h(next_kind)}" data-plan-title="{h(next_template['title'])}" hidden>
          <div class="notes-fields">{notes_fields}</div>
          <div class="notes-actions"><button class="notes-save" type="submit">保存 JSON ↓</button>
            <button class="notes-reset" type="button" id="notes-reset">清空备注</button></div>
          <p class="notes-status" id="notes-status" role="status"></p>
        </form>
      </section>
    </section>
    <section class="content-section" id="history"><div class="section-heading"><div><span class="section-kicker">02 / TRAINING LOG</span><h2>训练记录</h2></div><p>每次训练的客观数据和主观感受都保留在这里。</p></div>
      <div class="filter-row" role="group" aria-label="筛选训练"><button class="filter active" data-filter="ALL" aria-pressed="true">全部 <span>{len(workouts)}</span></button>
      <button class="filter" data-filter="A" aria-pressed="false">Day A</button><button class="filter" data-filter="B" aria-pressed="false">Day B</button><button class="filter" data-filter="C" aria-pressed="false">Day C</button><button class="filter" data-filter="RUN" aria-pressed="false">跑步</button></div>
      <div class="workout-list">{''.join(workout_card(x) for x in workouts)}</div></section>
    <section class="content-section" id="trends"><div class="section-heading"><div><span class="section-kicker">03 / BODY & RECOVERY</span><h2>身体趋势</h2></div><p>先看连续记录，再看单次起伏。近似值不进入体重趋势计算。</p></div>
      <div class="chart-grid"><article class="panel"><div class="panel-heading"><div><span>体重</span><h3>{latest_weight['weight_kg']:.2f} <small>kg</small></h3></div><span class="badge">{len([x for x in body if not x.get('approximate')])} 次有效测量</span></div>
        {line_chart(body, 'weight_kg', '体重趋势', ' kg', '#197e74', end, skip_approx=True)}<p class="chart-note">12-21 约 85 kg 为穿袜测量，仅保留在记录表，不参与曲线和均值。</p></article>
      <article class="panel"><div class="panel-heading"><div><span>体脂秤体脂率</span><h3>{latest_fat['body_fat_pct']:.1f}<small>%</small></h3></div><span class="badge">Keep 体脂秤</span></div>
        {line_chart(body, 'body_fat_pct', '体脂秤体脂率趋势', '%', '#b8795c', end)}<p class="chart-note">体脂秤数值受水分等因素影响；此图展示测量记录，不判断短期脂肪变化。</p></article></div>
      <div class="table-grid"><article class="panel table-panel"><div class="table-heading"><h3>体成分记录</h3><span>腰围尚无数据</span></div><div class="table-scroll"><table><thead><tr><th>日期</th><th>体重 kg</th><th>体脂</th><th>肌肉量</th><th>来源</th></tr></thead><tbody>{body_rows}</tbody></table></div></article>
      <article class="panel table-panel"><div class="table-heading"><h3>睡眠记录</h3><span>历史基线</span></div><div class="table-scroll"><table><thead><tr><th>日期</th><th>时长</th><th>评分</th><th>设备</th></tr></thead><tbody>{sleep_rows}</tbody></table></div>
      <div class="empty-metric"><span>下一步可补充</span><strong>腰围 · 静息心率 · HRV</strong><p>目前原档案缺少可连续绘图的数据，新增后会显示趋势。</p></div></article></div></section>
    <section class="closing"><span class="section-kicker">KEEP SHOWING UP</span><p>记录不是为了完美，<br>是为了看见自己的变化。</p><a href="#top">返回顶部 ↑</a></section></main>
    <footer><span>NATT FITNESS / PERSONAL TRAINING LOG</span><span>数据截至 {h(data['updated_through'])} · 内容由个人训练档案整理</span></footer>
    <script src="app.js" defer></script><script src="body-charts.js" defer></script><script src="session-notes.js" defer></script></body></html>'''
    (OUT / "index.html").write_text(site, encoding="utf-8")
    (OUT / "CNAME").write_text("fitness.natt.cc\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")


def build_ying(data):
    workouts = sorted(data["workouts"], key=lambda x: (x["date"], x.get("start") or ""), reverse=True)
    kind = data["plan"]["next"]
    template = data["templates"][kind]
    previous = next((x for x in workouts if x["type"] == kind), None)
    label = f'上次 {previous["date"][5:]}' if previous else "暂无同类训练记录"
    rows = "".join(
        f'<li><span class="plan-number">{i:02d}</span><span class="plan-exercise"><strong>{h(x["name"])}</strong>'
        f'<small>{h(x["cue"])}</small><small class="last-reference">{h(label)} · {h(previous_reference(x, previous))}</small></span>'
        f'<b>{h(x["target"])}</b></li>' for i, x in enumerate(template["exercises"], 1)
    )
    fields = "".join(
        f'<label class="note-field"><span>{h(x["name"])}</span><textarea data-name="{h(x["name"])}" rows="2" '
        f'placeholder="填写实际重量、组数、次数或体感"></textarea></label>' for x in template["exercises"]
    )
    pending = data["plan"]["sequence_before_regular_cycle"]
    sequence = " → ".join("Day " + x for x in pending) + " → 常规循环" if pending else "Day A → Day B → Day C · 松散循环"
    page = f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <meta name="theme-color" content="#111211"><title>Ying · Natt Fitness</title><link rel="stylesheet" href="styles.css"></head><body>
    <header class="topbar"><a class="brand" href="index.html"><span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 36 36"><path d="M5 27 12 9h6l-7 18zm10 0L22 9h6l-7 18zm10 0 5-13h5l-5 13z"/></svg></span><span>NATT <b>FITNESS</b></span></a>
    <nav aria-label="主导航"><a href="#next">下一练</a><a href="#history">训练记录</a></nav><span class="updated">记录更新至 {h(data["updated_through"])}</span></header>
    {profile_switch("Ying")}
    <main id="top"><section class="profile-hero"><span class="section-kicker">YOUR TRAINING JOURNAL</span><h1>Ying</h1>
    <p>记录每一次练习，按自己的节奏建立力量。</p><div class="hero-actions"><a class="button primary" href="#next">查看下一练 ↗</a><a class="button ghost" href="#history">回看训练记录</a></div></section>
    <section class="content-section" id="next"><div class="section-heading"><div><span class="section-kicker">01 / NEXT SESSION</span><h2>下一练</h2></div><p>入门安排可按体感减量，训练日之间留出恢复时间。</p></div>
    <div class="next-grid"><article class="next-card" data-day="{h(kind)}"><div class="next-top"><span class="status-pill">{h(data["plan"]["status"])}</span><span>日期待定</span></div>
    <div class="next-title"><span>DAY {h(kind)}</span><h3>{h(template["title"])}</h3><p>{h(template["subtitle"])}</p></div>
    <div class="sequence"><span>后续顺序</span><strong>{h(sequence)}</strong></div><p class="reason">{h(data["plan"]["reason"])}</p></article>
    <article class="plan-card"><div class="card-title"><h3>训练清单</h3><span>计划目标 · 上次实练</span></div><ol>{rows}</ol>
    <a class="notes-link" href="#session-notes">填写训练时备注 ↓</a></article></div>
    <section class="session-notes" id="session-notes"><div class="notes-heading"><span class="section-kicker">SESSION NOTES</span><h3>训练时备注</h3></div>
    <p class="notes-intro">直接填写每个动作的实际情况和感受，练完保存 JSON。</p>
    <form id="notes-form" data-profile="Ying" data-plan-type="{h(kind)}" data-plan-title="{h(template["title"])}" hidden>
    <div class="notes-fields">{fields}</div><div class="notes-actions"><button class="notes-save" type="submit">保存 JSON ↓</button>
    <button class="notes-reset" type="button" id="notes-reset">清空备注</button></div><p class="notes-status" id="notes-status" role="status"></p></form></section></section>
    <section class="content-section" id="history"><div class="section-heading"><div><span class="section-kicker">02 / TRAINING LOG</span><h2>训练记录</h2></div></div>
    <div class="filter-row" role="group" aria-label="筛选训练"><button class="filter active" data-filter="ALL" aria-pressed="true">全部</button>
    <button class="filter" data-filter="A" aria-pressed="false">Day A</button><button class="filter" data-filter="B" aria-pressed="false">Day B</button>
    <button class="filter" data-filter="C" aria-pressed="false">Day C</button><button class="filter" data-filter="RUN" aria-pressed="false">跑步</button></div>
    <div class="workout-list">{"".join(workout_card(x) for x in workouts)}</div></section></main>
    <footer><span>NATT FITNESS / YING</span><span>数据截至 {h(data["updated_through"])}</span></footer>
    <script src="app.js" defer></script><script src="session-notes.js" defer></script></body></html>'''
    (OUT / "ying.html").write_text(page, encoding="utf-8")


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    validate(data)
    build(data)
    ying = json.loads(YING_DATA.read_text(encoding="utf-8"))
    validate(ying)
    build_ying(ying)
    print(f"Validated {len(data['workouts'])} workouts, {len(data['body'])} body records, {len(data['sleep'])} sleep records; built {OUT / 'index.html'}")


if __name__ == "__main__":
    main()
