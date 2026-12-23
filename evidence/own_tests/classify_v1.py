#!/usr/bin/env python3
"""Greenleaf Pantry inbox sorter (v1: plain keywords)."""
import csv, re, sys, argparse

CATS = ["Order status", "Return or refund", "Product question", "Wholesale"]

RULES = [  # checked in this order = tie-break order
    ("Return or refund", r"refund|return|send back|broken|money back"),
    ("Wholesale",        r"trade price|reseller|resell|in bulk|wholesale|bulk"),
    ("Order status",     r"has not arrived|where is my order|delivery|tracking|shipped"),
    ("Product question", r"gluten|nuts|keep once opened|ingredient|vegan|allergen"),
]

def urgent(text):
    return "yes" if re.search(r"\b(urgent|today)\b", text, re.I) else "no"

def category(text):
    t = text.lower()
    for cat, pat in RULES:
        if re.search(pat, t):
            return cat
    return "Unsure"

def run(inp, out):
    rows = list(csv.DictReader(open(inp, encoding="utf-8-sig")))
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["request_id", "category", "urgent"])
        for r in rows:
            w.writerow([r["request_id"], category(r["text"]), urgent(r["text"])])

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("input"); a.add_argument("output")
    x = a.parse_args(); run(x.input, x.output)
