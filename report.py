"""Build a self-contained, print-friendly service operations report."""

import math
from html import escape


def p90(values):
    return sorted(values)[math.ceil(0.9 * len(values)) - 1] if values else None


def queue_size(records, minute):
    return sum(r.ticket.arrival <= minute < r.start for r in records)


def time_label(minute):
    day, offset = divmod(minute, 540)
    return (f"Day {day + 1} " if day else "") + f"{8 + offset // 60:02}:{offset % 60:02}"


def priority_rows(runs, targets):
    rows = []
    for priority, target in targets.items():
        a, b = ([r for r in run if r.ticket.priority == priority] for run in runs)
        scores = [f"{sum(r.met for r in group)} / {len(group)}" if group else "—" for group in (a, b)]
        waits = [f"{p90([r.wait for r in group])} min" if group else "—" for group in (a, b)]
        rows.append(f"<tr><th scope='row'>{priority}</th><td>{target} min</td><td>{scores[0]}</td>"
                    f"<td class='accent'>{scores[1]}</td><td>{waits[0]}</td><td>{waits[1]}</td></tr>")
    return "".join(rows)


def backlog_chart(runs):
    stop = max(540, max(row.start for run in runs for row in run))
    # Limit chart density when exploring very small teams or long handling times.
    step = max(30, 30 * math.ceil(stop / (30 * 19)))
    points = list(range(0, stop + 1, step))
    if points[-1] < stop:
        points.append(stop)
    all_counts = [[queue_size(run, t) for t in points] for run in runs]
    maximum = max(1, *(v for series in all_counts for v in series))
    bars, rows = [], []
    for i, t in enumerate(points):
        a, b = (series[i] for series in all_counts)
        stamp = time_label(t)
        # The last sample on the first day is the closing boundary.
        if t == 540:
            stamp = "17:00"
        label = escape(stamp)
        bars.append(f"<div class='slot'><div class='twobars'><i style='height:{100*a/maximum:.2f}%'></i>"
                    f"<i style='height:{100*b/maximum:.2f}%'></i></div>"
                    f"<span>{label if i % 2 == 0 or i == len(points)-1 else ''}</span></div>")
        rows.append(f"<tr><th scope='row'>{label}</th><td>{a}</td><td>{b}</td></tr>")
    return (f"<div class='chart' aria-hidden='true'>{''.join(bars)}</div>"
            "<details><summary>View queue counts by time</summary><div class='scroll'><table>"
            "<thead><tr><th>Local time</th><th>Arrival order</th><th>Earliest deadline</th></tr>"
            f"</thead><tbody>{''.join(rows)}</tbody></table></div></details>")


def write_report(path, runs, analysts, targets, policies, source_name):
    count = len(runs[0])
    good = [sum(row.met for row in run) for run in runs]
    delta = 100 * (good[1] - good[0]) / count
    rates = [100 * value / count for value in good]
    p3 = [[row for row in run if row.ticket.priority == "P3"] for run in runs]
    slow = [sum(not row.met for row in group) for group in p3]
    p3_change = slow[1] - slow[0]
    if p3_change > 0:
        guardrail = (f"{p3_change} more routine {'ticket missed' if p3_change == 1 else 'tickets missed'} "
                     "the two-hour target. Track the oldest routine request alongside urgent response compliance.")
    elif p3[0]:
        guardrail = f"Routine misses moved from {slow[0]} to {slow[1]}. Track the oldest routine request during a pilot."
    else:
        guardrail = "This workload contains no routine requests. Include P3 traffic before assessing that tradeoff."
    if delta > 0:
        decision = "Pilot earliest-deadline dispatch."
    elif delta < 0:
        decision = "Retain arrival-order dispatch for this workload."
    else:
        decision = "Review priority-level delays before changing dispatch."
    report = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light">
<title>Service Desk Queue Recovery Simulator</title><style>
*{{box-sizing:border-box}} :root{{--ink:#152a3b;--green:#006b59;--muted:#485e6d;--paper:#fff;--line:#cfdbdb;--base:#8496a2}}
body{{margin:0;color:var(--ink);background:#eaf0ee;font:16px/1.55 "Segoe UI",Arial,sans-serif}}
main{{max-width:1060px;padding:0 28px 42px;margin:28px auto}} article{{background:var(--paper);border:1px solid var(--line);box-shadow:0 14px 50px #263c4510}}
header{{padding:38px 45px 32px;color:white;background:#153847;border-top:7px solid #70ddbb}}
.brand,.tag{{font:700 12px/1.4 ui-monospace,Consolas,monospace;letter-spacing:.12em;text-transform:uppercase}}
.brand{{color:#a6efdb}} h1,h2,p,figure{{margin:0}} h1{{font-size:clamp(32px,5vw,56px);line-height:1.03;letter-spacing:-.045em;max-width:700px;margin:14px 0 15px}}
header p{{max-width:680px;color:#d9eceb;font-size:17px}} .wrap{{padding:28px 45px 34px}} h2{{font-size:24px;line-height:1.25;letter-spacing:-.03em;margin-bottom:8px}}
.metricgrid{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin:0 0 28px}} .metric{{padding:15px 18px;background:#f1f4f4;border-top:3px solid #8496a2}}
.metric:nth-child(2){{background:#e6f4ee;border-color:#00715b}} .metric:nth-child(3){{border-color:#153847}}
.metric strong{{display:block;font-size:clamp(22px,4vw,40px);line-height:1.3;letter-spacing:-.04em;font-variant-numeric:tabular-nums}}
.metric small,.muted,figcaption,footer{{color:var(--muted)}} .tag{{font-size:10px;letter-spacing:.08em}}
.callout{{border-left:4px solid var(--green);padding:8px 18px;margin:0 0 26px}} .callout h2{{font-size:21px}}
.scroll{{overflow-x:auto}} table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}} th,td{{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);white-space:nowrap}}
thead th{{background:#eef3f2;font-size:12px;vertical-align:bottom}} th:first-child,td:first-child{{padding-left:10px}} .accent{{color:var(--green);font-weight:700}}
.section{{margin-top:26px}} .muted,figcaption,details,footer{{font-size:14px}} .legend{{display:flex;flex-wrap:wrap;gap:18px;margin-top:12px;font-size:13px}}
.legend b{{display:inline-block;width:10px;height:10px;margin-right:6px;background:var(--base)}} .legend span+span b{{background:var(--green)}}
.chart{{display:flex;gap:3px;padding:0 0 4px;margin:8px 0}} .slot{{min-width:0;flex:1;text-align:center}} .twobars{{height:80px;display:flex;align-items:flex-end;justify-content:center;gap:2px;border-bottom:1px solid #a7b4b7}}
.twobars i{{width:35%;background:var(--base)}} .twobars i+i{{background:var(--green)}} .slot span{{font:11px ui-monospace,Consolas,monospace;color:var(--muted)}}
details{{margin-top:8px}} summary{{cursor:pointer;color:var(--green);font-weight:600}} .notes{{margin:10px 0 0;padding-left:20px;color:var(--muted);font-size:14px}}
footer{{margin-top:22px;border-top:1px solid var(--line);padding-top:12px}} a{{color:var(--green);font-weight:600}}
@media(max-width:640px){{main{{margin:0;padding:0}} .wrap,header{{padding:22px 16px}} .metricgrid{{gap:5px}} .metric{{padding:9px 7px}} .metric small{{font-size:11px}} .tag{{font-size:9px}} .slot span{{font-size:9px}} .slot:nth-child(4n+3) span{{visibility:hidden}} }}
@media print{{@page{{size:A4;margin:13mm}}body{{background:white;font-size:13px}} main{{padding:0;margin:0;max-width:none}}article{{border:0;box-shadow:none}}header,.wrap{{padding:14px 16px}}h1{{font-size:35px}} h2{{font-size:19px}}.metricgrid,.callout,.section{{margin-bottom:10px;margin-top:10px}} .metric strong{{font-size:25px}}details,footer a{{display:none}}section,figure,.callout{{break-inside:avoid}}*{{print-color-adjust:exact}}}}
</style></head><body><main><article><header><div class="brand">Service operations · Simulation lab</div>
<h1>Service Desk Queue Recovery Simulator</h1><p>Which ticket should the next available analyst take? Replay the same {count} tickets with {analysts} analysts and compare two dispatch policies.</p></header>
<div class="wrap"><div class="metricgrid">
<div class="metric"><span class="tag">{policies[0]}</span><strong>{rates[0]:.1f}%</strong><small>{good[0]} of {count} in target</small></div>
<div class="metric"><span class="tag">{policies[1]}</span><strong>{rates[1]:.1f}%</strong><small>{good[1]} of {count} in target</small></div>
<div class="metric"><span class="tag">Attainment change</span><strong>{delta:+.1f} pp</strong><small>Percentage points</small></div></div>
<div class="callout"><h2>{decision}</h2><p>{guardrail}</p></div>
<section><h2>Who gained time?</h2><p class="muted">Targets measure first substantive response. P90 is the nearest-rank 90th percentile of wait time.</p>
<div class="scroll"><table><thead><tr><th scope="col">Priority</th><th scope="col">Target</th><th scope="col">Met · arrival</th><th scope="col">Met · deadline</th><th scope="col">P90 · arrival</th><th scope="col">P90 · deadline</th></tr></thead><tbody>
{priority_rows(runs, targets)}</tbody></table></div></section>
<section class="section"><h2>How long did the queue persist?</h2><figure><figcaption>Waiting tickets at each snapshot, after dispatch. Tickets in progress are excluded.</figcaption>
<div class="legend"><span><b></b>{policies[0]}</span><span><b></b>{policies[1]}</span></div>{backlog_chart(runs)}</figure></section>
<section class="section"><h2>Model assumptions</h2><ul class="notes"><li>Business time runs 08:00–17:00. Open work pauses at close and resumes the next business day. Targets use open minutes and include a response exactly on deadline.</li>
<li>All analysts can handle every category. The first response occurs when handling starts. An analyst completes one ticket before picking another. The model excludes breaks, escalations and handoffs.</li>
<li>Arrival order picks the oldest waiting ticket. Earliest deadline picks the smallest arrival time plus target. Equal deadlines use arrival order, then ticket ID.</li>
<li>Results describe this input scenario. The bundled workload is synthetic and the pilot recommendation assumes overall response attainment is the objective.</li></ul></section>
<footer>Input: {escape(source_name)} · <a href="dispatch-trace.csv">Download the per-ticket dispatch trace</a></footer></div></article></main></body></html>"""
    path.write_text(report, encoding="utf-8")
