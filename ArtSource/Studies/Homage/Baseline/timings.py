"""Summarise a single HOP PresentMon capture. Prints CSV, excluding process identifiers."""
import argparse
import csv
import math
import statistics
import sys

args = argparse.ArgumentParser()
args.add_argument("capture")
args.add_argument("--delay", type=float, default=8, help="PresentMon lead-in in seconds")
options = args.parse_args()
with open(options.capture, encoding="utf-8-sig", newline="") as source:
    frames = list(csv.DictReader(source))
if not frames or {r["Application"].lower() for r in frames} != {"hop.exe"}:
    raise ValueError("Expected a HOP-only capture")
if len({(r["ProcessID"],r["SwapChainAddress"]) for r in frames}) != 1:
    raise ValueError("Separate swap chains before comparing")


def percentile(values, q):
    return round(values[math.ceil(len(values)*q)-1], 3) if values else ""


def summary(label, rows):
    def samples(key):
        return sorted(float(r[key]) for r in rows if r[key] not in ("", "NA"))
    intervals = samples("MsBetweenPresents")
    gpu = samples("MsGPUBusy")
    if not intervals:
        raise ValueError("Empty interval")
    writer.writerow([label,len(intervals),round(1000/statistics.mean(intervals),3),
                     *[percentile(intervals,q) for q in (.50,.95,.99,1)],
                     sum(v>1000/60 for v in intervals),percentile(gpu,.50),percentile(gpu,.95)])


writer = csv.writer(sys.stdout,lineterminator="\n")
writer.writerow("seconds frames fps median_ms p95_ms p99_ms max_ms over_16_67ms gpu_busy_median_ms gpu_busy_p95_ms".split())
summary("overall",frames)
seconds = [float(r["TimeInMs"])/1000-options.delay for r in frames]
if abs(seconds[0])>.5 or abs(seconds[-1]-90)>.5:
    raise ValueError("Expected 90 seconds of data. Check the lead-in and capture duration.")
for start in (0,30,60):
    summary(f"{start}-{start+30}",[r for t,r in zip(seconds,frames) if start<=t<start+30])
