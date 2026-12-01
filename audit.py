"""Make a Git activity report (git-audit-report.html) for this repository.

Run from the repository root:  python audit.py
"""

import datetime as dt
import html
import json
import subprocess
import sys
import webbrowser
from collections import Counter
from pathlib import Path

REPORT_NAME = "git-audit-report.html"
# Author and commit times further apart than this are flagged.
TIME_GAP_LIMIT = dt.timedelta(hours=24)


def git(*args: str, cwd: Path) -> str:
    result = subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8"
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return result.stdout


def find_repository() -> Path:
    try:
        return Path(git("rev-parse", "--show-toplevel", cwd=Path.cwd()).strip())
    except (RuntimeError, FileNotFoundError):
        return None


def read_commits(repo: Path) -> list[dict]:
    log = git("log", "--pretty=format:%H%x09%aI%x09%cI%x09%s", cwd=repo)
    commits = []
    for line in log.splitlines():
        sha, authored, committed, subject = line.split("\t", 3)
        commits.append({
            "sha": sha,
            "authored": dt.datetime.fromisoformat(authored),
            "committed": dt.datetime.fromisoformat(committed),
            "subject": subject,
        })
    return commits


def build_report(repo: Path) -> str:
    commits = read_commits(repo)
    if not commits:
        raise RuntimeError("커밋이 없습니다.")
    branch = git("rev-parse", "--abbrev-ref", "HEAD", cwd=repo).strip()
    now = dt.datetime.now().astimezone()
    today = now.date()

    per_day = Counter(c["authored"].date() for c in commits)
    first = min(per_day)
    last = max(today, max(per_day))
    days = [first + dt.timedelta(days=i) for i in range((last - first).days + 1)]
    period = len(days)
    total = len(commits)
    active = len(per_day)
    busiest_day, busiest_count = max(per_day.items(), key=lambda kv: (kv[1], kv[0]))
    anomalies = [
        c for c in commits
        if c["authored"] > now or c["committed"] > now
        or abs(c["committed"] - c["authored"]) > TIME_GAP_LIMIT
    ]

    series = [{"date": d.isoformat(), "count": per_day.get(d, 0)} for d in days]
    recent = sorted(commits, key=lambda c: c["authored"], reverse=True)[:12]
    recent_rows = "\n".join(
        f"<tr><td>{c['authored']:%Y-%m-%d %H:%M}</td><td><code>{c['sha'][:7]}</code></td>"
        f"<td>{html.escape(c['subject'])}</td></tr>"
        for c in recent
    )
    anomaly_class = "bad" if anomalies else "good"

    def kdate(d: dt.date) -> str:
        return f"{d.year}. {d.month}. {d.day}."

    return TEMPLATE.format(
        repo=html.escape(repo.name),
        branch=html.escape(branch),
        first=kdate(first),
        report_day=kdate(today),
        period=period,
        total=total,
        busiest=f"{busiest_day.isoformat()} · {busiest_count}회",
        active=active,
        active_share=f"{active / period * 100:.1f}",
        per_day=f"{total / period:.2f}".rstrip("0").rstrip("."),
        per_active=f"{total / active:.2f}".rstrip("0").rstrip("."),
        anomalies=len(anomalies),
        anomaly_class=anomaly_class,
        recent_rows=recent_rows,
        series=json.dumps(series),
        generated=f"{now:%Y-%m-%d %H:%M}",
    )


TEMPLATE = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Git 개발 활동 보고서</title>
<style>
:root {{
  color-scheme: light;
  --page: #eef1f7; --surface: #ffffff; --inner: #f7f8fb; --border: #e3e7ef;
  --text: #191c24; --muted: #5f6675; --faint: #9aa1ae; --grid: #e9ecf2;
  --accent: #2f5bd3; --bar: #2f6fdb; --bar-hover: #1d4fb0;
  --good: #0f8a4a; --bad: #c2372b;
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    color-scheme: dark;
    --page: #121419; --surface: #1b1e25; --inner: #22262f; --border: #2e333d;
    --text: #eef0f4; --muted: #a3aab8; --faint: #6f7785; --grid: #2a2f38;
    --accent: #7ea2ff; --bar: #4f8cf0; --bar-hover: #8fb4ff;
    --good: #3fc47e; --bad: #ff7a6b;
  }}
}}
:root[data-theme="dark"] {{
  color-scheme: dark;
  --page: #121419; --surface: #1b1e25; --inner: #22262f; --border: #2e333d;
  --text: #eef0f4; --muted: #a3aab8; --faint: #6f7785; --grid: #2a2f38;
  --accent: #7ea2ff; --bar: #4f8cf0; --bar-hover: #8fb4ff;
  --good: #3fc47e; --bad: #ff7a6b;
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0; background: var(--page); color: var(--text);
  font-family: "Pretendard", "Malgun Gothic", "Apple SD Gothic Neo", system-ui, sans-serif;
}}
main {{ max-width: 1100px; margin: 0 auto; padding: 32px 16px 48px; }}
header {{ display: flex; justify-content: space-between; align-items: flex-end; gap: 16px; flex-wrap: wrap; }}
.eyebrow {{ color: var(--accent); font-size: 12px; font-weight: 700; letter-spacing: .12em; }}
h1 {{ margin: 6px 0 4px; font-size: clamp(28px, 5vw, 40px); letter-spacing: -.02em; }}
.sub {{ color: var(--muted); font-size: 13px; }}
button {{
  border: 0; border-radius: 10px; padding: 10px 14px; cursor: pointer;
  background: var(--inner); color: var(--accent); font: inherit; font-weight: 700; font-size: 14px;
}}
.cards {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin: 24px 0 14px; }}
.card, .panel {{ background: var(--surface); border: 1px solid var(--border); border-radius: 16px; }}
.card {{ padding: 18px 20px; }}
.label {{ color: var(--muted); font-size: 13px; }}
.value {{ font-size: 28px; font-weight: 800; margin-top: 8px; font-variant-numeric: tabular-nums; }}
.value small {{ font-size: 14px; font-weight: 600; color: var(--muted); margin-left: 2px; }}
.grid {{ display: grid; grid-template-columns: 2fr 1fr; gap: 14px; }}
.panel {{ padding: 20px; }}
.panel-head {{ display: flex; justify-content: space-between; align-items: baseline; }}
h2 {{ font-size: 17px; margin: 0 0 12px; }}
.note {{ color: var(--muted); font-size: 12px; }}
#chart {{ position: relative; }}
#chart svg {{ display: block; width: 100%; height: 300px; }}
.tip {{
  position: absolute; pointer-events: none; padding: 6px 9px; border-radius: 8px; font-size: 12px;
  background: var(--text); color: var(--surface); white-space: nowrap; transform: translate(-50%, -100%);
  display: none;
}}
.stat {{ background: var(--inner); border: 1px solid var(--border); border-radius: 12px; padding: 12px 14px; margin-bottom: 10px; }}
.stat:last-child {{ margin-bottom: 0; }}
.stat b {{ display: block; font-size: 19px; margin-top: 4px; }}
.stat p {{ margin: 4px 0 0; color: var(--muted); font-size: 12px; line-height: 1.5; }}
.good {{ color: var(--good); }} .bad {{ color: var(--bad); }}
table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
th, td {{ text-align: left; padding: 8px 6px; border-bottom: 1px solid var(--border); }}
th {{ color: var(--muted); font-weight: 600; }}
td:first-child {{ white-space: nowrap; color: var(--muted); font-variant-numeric: tabular-nums; }}
code {{ color: var(--accent); }}
.recent {{ margin-top: 14px; }}
footer {{ color: var(--faint); font-size: 12px; margin-top: 18px; }}
@media (max-width: 800px) {{
  .cards {{ grid-template-columns: repeat(2, 1fr); }}
  .grid {{ grid-template-columns: 1fr; }}
}}
@media print {{ button {{ display: none; }} body {{ background: #fff; }} }}
</style>
</head>
<body>
<main>
  <header>
    <div>
      <div class="eyebrow">GIT REPOSITORY AUDIT</div>
      <h1>Git 개발 활동 보고서</h1>
      <div class="sub">{repo} · {branch} 브랜치</div>
    </div>
    <button onclick="window.print()">PDF / 인쇄</button>
  </header>

  <section class="cards">
    <div class="card"><div class="label">첫 커밋</div><div class="value">{first}</div></div>
    <div class="card"><div class="label">보고서 기준일</div><div class="value">{report_day}</div></div>
    <div class="card"><div class="label">관찰 기간</div><div class="value">{period}<small>일</small></div></div>
    <div class="card"><div class="label">전체 커밋</div><div class="value">{total}<small>회</small></div></div>
  </section>

  <section class="grid">
    <div class="panel">
      <div class="panel-head"><h2>일별 커밋 추이</h2><span class="note">0회 날짜 포함</span></div>
      <div id="chart"><div class="tip" id="tip"></div></div>
    </div>
    <div class="panel">
      <h2>활동 요약</h2>
      <div class="stat"><span class="label">가장 활발한 날</span><b>{busiest}</b></div>
      <div class="stat"><span class="label">활동일</span><b>{active}일 ({active_share}%)</b><p>전체 관찰 기간 대비</p></div>
      <div class="stat"><span class="label">하루 / 활동일 평균</span><b>{per_day} / {per_active}회</b></div>
      <div class="stat"><span class="label">시각 이상 신호</span><b class="{anomaly_class}">{anomalies}건</b>
        <p>미래 작성 또는 작성·반영 시각 24시간 이상 차이.<br>이상 신호가 곧 조작을 의미하지는 않습니다.</p></div>
    </div>
  </section>

  <section class="panel recent">
    <h2>최근 커밋</h2>
    <table><thead><tr><th>작성 시각</th><th>커밋</th><th>메시지</th></tr></thead>
    <tbody>
{recent_rows}
    </tbody></table>
  </section>
  <footer>생성 시각 {generated} · audit.py</footer>
</main>
<script>
const data = {series};
const box = document.getElementById("chart");
const tip = document.getElementById("tip");
const NS = "http://www.w3.org/2000/svg";

function el(name, attrs, parent) {{
  const node = document.createElementNS(NS, name);
  for (const k in attrs) node.setAttribute(k, attrs[k]);
  parent.appendChild(node);
  return node;
}}

function draw() {{
  box.querySelectorAll("svg").forEach(s => s.remove());
  const W = box.clientWidth, H = 300, L = 34, R = 8, T = 10, B = 26;
  const svg = el("svg", {{viewBox: `0 0 ${{W}} ${{H}}`, role: "img",
    "aria-label": "일별 커밋 수 막대 그래프"}}, box);
  const max = Math.max(1, ...data.map(d => d.count));
  const step = Math.max(1, Math.ceil(max / 4));
  const top = step * Math.ceil(max / step);
  const y = v => T + (H - T - B) * (1 - v / top);
  const css = getComputedStyle(document.documentElement);
  for (let v = 0; v <= top; v += step) {{
    el("line", {{x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: "var(--grid)"}}, svg);
    const t = el("text", {{x: L - 8, y: y(v) + 4, "text-anchor": "end", "font-size": 11,
      fill: "var(--faint)"}}, svg);
    t.textContent = v;
  }}
  const slot = (W - L - R) / data.length;
  const barW = Math.max(2, Math.min(18, slot - 2));
  data.forEach((d, i) => {{
    const cx = L + slot * (i + 0.5);
    if (d.count > 0) {{
      const h = y(0) - y(d.count);
      const r = Math.min(4, barW / 2, h);
      const x0 = cx - barW / 2, y0 = y(d.count);
      el("path", {{
        d: `M${{x0}},${{y(0)}} V${{y0 + r}} Q${{x0}},${{y0}} ${{x0 + r}},${{y0}} H${{x0 + barW - r}} ` +
           `Q${{x0 + barW}},${{y0}} ${{x0 + barW}},${{y0 + r}} V${{y(0)}} Z`,
        fill: "var(--bar)", class: "bar", "data-i": i}}, svg);
    }}
    const hit = el("rect", {{x: cx - slot / 2, y: T, width: slot, height: H - T - B,
      fill: "transparent"}}, svg);
    hit.addEventListener("mouseenter", () => {{
      tip.textContent = `${{d.date}} · ${{d.count}}회`;
      tip.style.left = cx + "px";
      tip.style.top = (y(d.count) - 6) + "px";
      tip.style.display = "block";
      svg.querySelectorAll(`.bar[data-i="${{i}}"]`).forEach(b => b.setAttribute("fill", "var(--bar-hover)"));
    }});
    hit.addEventListener("mouseleave", () => {{
      tip.style.display = "none";
      svg.querySelectorAll(".bar").forEach(b => b.setAttribute("fill", "var(--bar)"));
    }});
  }});
  const ticks = [0, Math.floor((data.length - 1) / 2), data.length - 1];
  [...new Set(ticks)].forEach((i, k) => {{
    const t = el("text", {{x: L + slot * (i + 0.5), y: H - 6, "font-size": 11, fill: "var(--faint)",
      "text-anchor": k === 0 ? "start" : (i === data.length - 1 ? "end" : "middle")}}, svg);
    t.textContent = data[i].date.slice(5);
  }});
}}
draw();
window.addEventListener("resize", draw);
</script>
</body>
</html>
"""


NOT_FOUND = """<!doctype html><html lang="ko"><head><meta charset="utf-8">
<title>Git 저장소를 찾지 못했습니다</title></head>
<body style="font-family:'Malgun Gothic',sans-serif;max-width:640px;margin:48px auto;padding:0 16px;line-height:1.7">
<h1>Git 저장소를 찾지 못했습니다</h1>
<p>현재 폴더: <code>{cwd}</code></p>
<ol>
<li>audit.py를 <b>.git 폴더가 있는</b> 프로젝트 루트에 복사했는지 확인하세요.</li>
<li>그 폴더에서 PowerShell을 열고 <code>python audit.py</code>를 다시 실행하세요.</li>
<li><code>git --version</code>으로 Git이 설치되어 있는지 확인하세요.</li>
</ol></body></html>
"""


def main() -> None:
    repo = find_repository()
    if repo is None:
        out = Path.cwd() / REPORT_NAME
        out.write_text(NOT_FOUND.format(cwd=html.escape(str(Path.cwd()))), encoding="utf-8")
        print("Git 저장소를 찾지 못했습니다. 브라우저 안내를 확인하세요.")
    else:
        out = repo / REPORT_NAME
        out.write_text(build_report(repo), encoding="utf-8")
        print(f"보고서를 만들었습니다: {out}")
    if "--no-open" not in sys.argv:
        webbrowser.open(out.as_uri())


if __name__ == "__main__":
    main()
