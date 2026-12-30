"""Measure the detector against the scenes' own ground truth.

A detection counts as correct when it overlaps a true shape by IoU >= 0.5 and
carries the right shape name. Writes results.json next to this file.
"""

import json
import time

import detect
import scenes

SCENES = 40
IOU = 0.5


def iou(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    x0, y0 = max(ax, bx), max(ay, by)
    x1, y1 = min(ax + aw, bx + bw), min(ay + ah, by + bh)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    inter = (x1 - x0) * (y1 - y0)
    union = aw * ah + bw * bh - inter
    return inter / float(union)


CONDITIONS = (("daylight", 1.0), ("dim", 0.55))


def run_condition(dim):
    tp = fp = fn = 0
    label_ok = label_bad = 0
    times = []
    for seed in range(1, SCENES + 1):
        pixels, truth = scenes.make(seed, dim=dim)
        t0 = time.perf_counter()
        found = detect.detect(pixels)
        times.append((time.perf_counter() - t0) * 1000.0)
        used = [False] * len(found)
        for t in truth:
            best, best_iou = -1, 0.0
            for i, f in enumerate(found):
                if used[i]:
                    continue
                v = iou(t["box"], f["box"])
                if v > best_iou:
                    best, best_iou = i, v
            if best >= 0 and best_iou >= IOU:
                used[best] = True
                tp += 1
                if found[best]["label"] == t["label"]:
                    label_ok += 1
                else:
                    label_bad += 1
            else:
                fn += 1
        fp += used.count(False)
    precision = tp / float(max(1, tp + fp))
    recall = tp / float(max(1, tp + fn))
    times.sort()
    return {
        "matched": tp, "shapes": tp + fn, "false_positives": fp, "missed": fn,
        "precision": round(precision, 4), "recall": round(recall, 4),
        "shape_accuracy": round(label_ok / float(max(1, tp)), 4),
        "mean_ms": round(sum(times) / len(times), 2),
        "p95_ms": round(times[int(len(times) * 0.95) - 1], 2),
    }


def run():
    tp = fp = fn = 0
    label_ok = label_bad = 0
    times = []
    per_class = {s: [0, 0] for s in scenes.SHAPES}
    misses = []
    conditions = {name: run_condition(dim) for name, dim in CONDITIONS}

    for seed in range(1, SCENES + 1):
        pixels, truth = scenes.make(seed)
        t0 = time.perf_counter()
        found = detect.detect(pixels)
        times.append((time.perf_counter() - t0) * 1000.0)

        used = [False] * len(found)
        for t in truth:
            best, best_iou = -1, 0.0
            for i, f in enumerate(found):
                if used[i]:
                    continue
                v = iou(t["box"], f["box"])
                if v > best_iou:
                    best, best_iou = i, v
            if best >= 0 and best_iou >= IOU:
                used[best] = True
                tp += 1
                if found[best]["label"] == t["label"]:
                    label_ok += 1
                    per_class[t["label"]][0] += 1
                else:
                    label_bad += 1
                    misses.append({"seed": seed, "true": t["label"],
                                   "said": found[best]["label"], "iou": round(best_iou, 3)})
                per_class[t["label"]][1] += 1
            else:
                fn += 1
                misses.append({"seed": seed, "true": t["label"], "said": None,
                               "iou": round(best_iou, 3)})
        fp += used.count(False)

    precision = tp / float(max(1, tp + fp))
    recall = tp / float(max(1, tp + fn))
    f1 = 2 * precision * recall / max(1e-9, precision + recall)
    times.sort()
    results = {
        "scenes": SCENES,
        "conditions": conditions,
        "shapes": tp + fn,
        "matched": tp,
        "false_positives": fp,
        "missed": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "shape_correct": label_ok,
        "shape_wrong": label_bad,
        "shape_accuracy": round(label_ok / float(max(1, tp)), 4),
        "mean_ms": round(sum(times) / len(times), 2),
        "p95_ms": round(times[int(len(times) * 0.95) - 1], 2),
        "per_class": {k: {"correct": v[0], "total": v[1]} for k, v in per_class.items()},
        "misses": misses[:12],
    }
    with open("results.json", "w") as fh:
        json.dump(results, fh, indent=2)
    print(json.dumps({k: v for k, v in results.items() if k != "misses"}, indent=2))
    print("misses", results["misses"][:6])


if __name__ == "__main__":
    run()
