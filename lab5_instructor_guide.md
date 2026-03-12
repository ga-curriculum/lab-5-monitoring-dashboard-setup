# Instructor Guide: Lab 5 — Monitoring Dashboard Setup
**Course:** AI Systems Engineering & Reliability  
**Week:** 3, Class 5 | **Lab Time:** 60 minutes  

> **Internal document — do not distribute to students.**

---

## Lab Purpose

This lab is where observability becomes tangible. Students run a real Prometheus +
Grafana stack, see live metrics from an instrumented API, and write PromQL. The
notebook component then shows what metrics alone miss — teaching the complementary
role of logs through three concrete anomalies in the NovaMart log data.

The lab also establishes the tooling students will use through Week 6 (Security) —
Prometheus and Grafana reappear in later labs. Getting the stack running solidly here
pays forward.

---

## Pre-Lab Checklist

- [ ] Run `docker compose up --build` from `starter/` and confirm all four containers start healthy (may take 2–3 minutes on first run due to image pulls)
- [ ] Visit http://localhost:8000/metrics and verify Counter, Histogram, and Gauge metrics are present
- [ ] Confirm Prometheus Targets page shows `novamart_ml_api` as UP
- [ ] Confirm Grafana loads at localhost:3000 with the NovaMart dashboard auto-provisioned
- [ ] Run the solutions notebook end-to-end and confirm clean output
- [ ] Have screenshots ready as a fallback if students have Docker networking issues

---

## Suggested Lab Pacing (60 minutes)

| Time | Activity | Notes |
|------|----------|-------|
| 0:00–0:05 | Orientation + `docker compose up` | Students start the build while you introduce the lab. The image pull takes 2–3 min — use this time to explain what each container does. |
| 0:05–0:15 | Task 1 — Prometheus targets | Students confirm the ML API target is UP. Direct them to read the raw `/metrics` endpoint in a browser first — seeing Counter and Histogram output directly demystifies PromQL. |
| 0:15–0:20 | Task 2 — Add second scrape job | Low-stakes YAML edit. Good practice with the service-name-not-localhost lesson. |
| 0:20–0:30 | Task 3 — Explore starter dashboard | Students read the pre-built PromQL queries. Do not skip this — understanding the existing panels scaffolds Task 4. |
| 0:30–0:45 | Task 4 — Add two custom panels | The Confidence Gauge (Panel A) is the priority — it connects directly to the confidence drift anomaly in the notebook. |
| 0:45–0:58 | Notebook — Parts 1–3 | Most students will complete Parts 1 and 2 in this window. Part 3 (alerting rules) runs long. |
| 0:58–0:60 | Debrief | Use the questions below. |

---

## Teaching Notes

### Task 1 — Prometheus Targets

Encourage students to visit `http://localhost:8000/metrics` in a browser **before**
opening Grafana. Seeing raw Prometheus output like:

```
# HELP novamart_requests_total Total HTTP requests to the NovaMart ML API
# TYPE novamart_requests_total counter
novamart_requests_total{endpoint="/recommend",method="GET",status="200"} 147.0
```

...is the most effective way to demystify what Prometheus actually collects. The PromQL
queries in Grafana become readable once students have seen the underlying metric names.

### Task 2 — prometheus.yml

The YAML indentation in `prometheus.yml` is strict — a misaligned space causes a parse
error and Prometheus won't start. If a student sees `prometheus exited with code 1`,
have them run `docker compose logs prometheus` and look for a YAML parse error. The fix
is almost always indentation.

After the edit, remind students to run `docker compose restart prometheus`, not
`docker compose up` (which would try to recreate all containers).

### Task 4 — Custom Panels

**Panel A (Confidence Gauge):** The `novamart_prediction_confidence` metric is a Gauge
that the load generator gradually populates. In the first 2–3 minutes of the stack
running, it may show `No data`. Tell students to wait — by the time they reach Task 4,
the gauge should have values. If not, have them query `novamart_prediction_confidence`
in the Prometheus UI first to confirm the metric exists.

**Threshold colouring:** Students sometimes get confused by Grafana's threshold ordering
(thresholds apply from the *base* value upward). For a confidence score:
- Base: Red (below 0.70 is critical)
- Threshold 1: Yellow at 0.70
- Threshold 2: Green at 0.80

This is counterintuitive to students who expect "set a red zone at the bottom." Walk
through the Grafana threshold UI once on your screen.

---

## Notebook Teaching Notes

### Part 1.3 — Mean vs. p99 Latency

The expected result on Day 3: mean latency ~490ms, p99 ~1,050ms. The gap reveals that
the distribution is bimodal — most requests are fast (Redis hits, ~80ms) while the
~22% that encountered Redis timeouts waited the full 750ms before failing. Mean hides
this entirely. This is the quantitative version of the "averages vs. percentiles"
concept from the lecture — let this slide connect naturally.

### Part 2.2 — Traffic Drop (Silent Failure)

Day 5's 90% traffic drop is the most important teaching moment in the notebook. The
key question to ask: *"How many ERROR log entries do you see on Day 5?"* The answer
is: very few — because almost no requests arrived. HTTP 200, near-zero errors, but
near-zero utility. This is undetectable from logs alone. The metric `request_rate` is
the only signal — which is why the Grafana "Request Rate by Endpoint" panel exists.

### Part 2.3 — Confidence Drift

The model version change from `v1.0` to `v1.1` on Day 4 is visible in the log data's
`model_version` field. Confidence drops significantly from Day 5. Students who connect
these two facts — new model version, followed by confidence degradation — are
demonstrating exactly the kind of cross-signal reasoning that distinguishes good SRE
work. Probe this: *"Is the new model version definitely the cause, or is it correlated?
What else changed on Day 5?"* (Traffic dropped too — so the user population shifted.)

### Part 3.1 — Alert Rules

The alert rule evaluator is the most technically demanding problem in the notebook.
Common mistakes:
- Not filtering the time window correctly (using all data instead of the last N hours)
- Dividing by zero when no data exists in the window
- Returning alerts for ALL rules instead of only triggered ones

The expected output against the last 24 hours of data: "Low Confidence" should trigger
(mean confidence ~0.63 < threshold 0.80); "Traffic Volume Drop" may trigger depending
on the exact data window. "High Error Rate" should NOT trigger (Day 3 was earlier).

---

## Debrief Questions (5 minutes)

1. *"Visit http://localhost:8000/metrics. Find the `novamart_inference_latency_seconds_bucket` metric. What do the `le` labels represent?"*  
   Looking for: `le` = "less than or equal" — each bucket counts how many requests had latency ≤ that threshold. This is what enables PromQL's `histogram_quantile` to compute p99.

2. *"The traffic on Day 5 dropped 90%. There were almost no error logs. How would you know something was wrong without Prometheus?"*  
   Looking for: you wouldn't — until a customer reported that recommendations stopped appearing. This is why request rate is a first-class metric, not an afterthought.

3. *"Which of the three observability pillars caught each anomaly in today's notebook?"*  
   Looking for: errors → metrics (rate gauge) confirmed by logs (message field); traffic drop → metrics only (logs show nothing); confidence drift → logs (model_version + confidence_score fields), later surfaceable as a metric gauge.

---

## Common Issues

| Issue | Likely Cause | Fix |
|-------|-------------|-----|
| Prometheus target shows DOWN | ML API not healthy yet | Wait 15s for health check to pass; check `docker compose logs novamart_ml_api` |
| No data in Grafana panels | Stack just started; metrics not yet populated | Wait 60–90s for load generator to produce enough data |
| `prometheus exited with code 1` | YAML indentation error in prometheus.yml | Check `docker compose logs prometheus`; fix indentation |
| Grafana confidence gauge shows No data | Metric not yet scraped | Query `novamart_prediction_confidence` in Prometheus UI to confirm; if missing, wait 30s |
| Port 3000 or 9090 in use | Another service on those ports | Change host ports in docker-compose.yml: `"3001:3000"` |
| Notebook `ValueError: Invalid frequency` | pandas 2.x requires `"h"` not `"H"` | Use `dt.floor("h")` — the provided notebooks use the correct syntax |

---

## Grading Notes

Minimum for a passing grade:

- [ ] Screenshot of Prometheus Targets page showing `novamart_ml_api` as UP
- [ ] Task 2 completed: second scrape job added to prometheus.yml
- [ ] Screenshot of Grafana dashboard with all 5 panels visible (3 starter + 2 custom)
- [ ] Notebook Parts 1.1–1.3, 2.1–2.3 completed with correct outputs
- [ ] Part 2.2 correctly identifies Day 5 as the traffic drop (silent failure)
- [ ] Part 2.3 names logs as the best pillar for confidence drift diagnosis

Stretch problems are not required. Stretch 4.2 (three-pillar table) is the best
conceptual synthesis exercise in Unit 2 and directly previews Lab 6 (Incident Response).
