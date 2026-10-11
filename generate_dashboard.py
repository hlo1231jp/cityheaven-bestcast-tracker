"""data/results.csv を読み込み、集計結果を dashboard/index.html に書き出す。"""
import csv
import html
import json
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RESULTS_FILE = BASE_DIR / "data" / "results.csv"
OUTPUT_FILE = BASE_DIR / "dashboard" / "index.html"

PAGE_TEMPLATE = """<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<title>最高キャスト選出人数 ダッシュボード</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 2rem; background: #fafafa; color: #222; }}
  h1 {{ font-size: 1.4rem; }}
  table {{ border-collapse: collapse; width: 100%; margin-bottom: 2rem; background: #fff; }}
  th, td {{ border: 1px solid #ddd; padding: 0.5rem 0.75rem; text-align: left; font-size: 0.9rem; }}
  th {{ background: #f0f0f0; }}
  .chart-box {{ background: #fff; border: 1px solid #ddd; border-radius: 8px; padding: 1rem; margin-bottom: 2rem; max-width: 800px; }}
  .updated {{ color: #666; font-size: 0.85rem; }}
</style>
</head>
<body>
<h1>最高キャスト選出人数 ダッシュボード</h1>
<p class="updated">生成日時: {generated_at}</p>

<h2>最新状況</h2>
<table>
  <thead><tr><th>ラベル</th><th>タイトル</th><th>最新人数</th><th>最終確認</th></tr></thead>
  <tbody>
    {summary_rows}
  </tbody>
</table>

<h2>推移グラフ</h2>
{chart_boxes}

<script>
const chartData = {chart_data_json};
Object.entries(chartData).forEach(([label, data], idx) => {{
  const canvas = document.getElementById('chart-' + idx);
  new Chart(canvas, {{
    type: 'line',
    data: {{
      labels: data.timestamps,
      datasets: [{{
        label: label,
        data: data.counts,
        borderColor: '#3366cc',
        backgroundColor: 'rgba(51,102,204,0.1)',
        spanGaps: true,
        tension: 0.2,
      }}]
    }},
    options: {{
      scales: {{ y: {{ beginAtZero: true }} }}
    }}
  }});
}});
</script>
</body>
</html>
"""


def load_rows():
    if not RESULTS_FILE.exists():
        return []
    with RESULTS_FILE.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build(rows):
    by_label = defaultdict(list)
    for row in rows:
        by_label[row["label"]].append(row)

    summary_rows = []
    chart_boxes = []
    chart_data = {}

    for idx, (label, entries) in enumerate(sorted(by_label.items())):
        entries.sort(key=lambda r: r["checked_at"])
        latest = entries[-1]
        summary_rows.append(
            "<tr><td>{label}</td><td>{title}</td><td>{count}</td><td>{checked_at}</td></tr>".format(
                label=html.escape(label),
                title=html.escape(latest["title"]),
                count=html.escape(latest["count"] or "-"),
                checked_at=html.escape(latest["checked_at"]),
            )
        )
        chart_boxes.append(
            '<div class="chart-box"><canvas id="chart-{idx}"></canvas></div>'.format(idx=idx)
        )
        chart_data[label] = {
            "timestamps": [e["checked_at"] for e in entries],
            "counts": [int(e["count"]) if e["count"] else None for e in entries],
        }

    return summary_rows, chart_boxes, chart_data


def main():
    rows = load_rows()
    summary_rows, chart_boxes, chart_data = build(rows)

    from datetime import datetime, timezone, timedelta

    jst = timezone(timedelta(hours=9))
    generated_at = datetime.now(jst).strftime("%Y-%m-%d %H:%M:%S JST")

    page = PAGE_TEMPLATE.format(
        generated_at=generated_at,
        summary_rows="\n    ".join(summary_rows) or "<tr><td colspan=4>データがありません</td></tr>",
        chart_boxes="\n".join(chart_boxes),
        chart_data_json=json.dumps(chart_data, ensure_ascii=False),
    )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(page, encoding="utf-8")
    print(f"wrote {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
