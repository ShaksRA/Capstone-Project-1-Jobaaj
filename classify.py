#!/usr/bin/env python3
"""Greenleaf Pantry inbox sorter (v2).

Usage:  python3 classify.py requests.csv output.csv [--folder CONNECTED_FOLDER]

Writes output.csv (request_id, category, urgent) and, next to it:
  review.csv            rows decided by a weak rule, a typo match or "Unsure"
  wholesale_followup.csv  (only with --folder) wholesale rows + price-list lookup
"""
import csv, re, sys, argparse, unicodedata, difflib, os

CATS = ["Order status", "Return or refund", "Product question", "Wholesale"]

# Strong rules, in tie-break order: refund > wholesale > order status > product.
RULES = [
    ("Return or refund", r"refund|return|send back|sent back|broken|damaged|cracked|leak|money back|rembours|retour|devol|reembols"),
    ("Wholesale",        r"trade price|reseller|resell|in bulk|wholesale|bulk|\b\d{2,} units\b|en gros|mayorista|grossiste"),
    ("Order status",     r"has not arrived|not arrived|where is my order|delivery|tracking|shipped|ou est ma commande|donde esta mi pedido|wo ist meine bestellung"),
    ("Product question", r"gluten|nuts|keep once opened|shelf life|ingredient|vegan|allergen|sans gluten"),
]
# Weak fallback: an order word on its own means the customer is asking about an order.
WEAK_ORDER = r"\b(order|commande|pedido|bestellung)\b"
# Words we also accept with a typo (single words only, 5+ letters).
FUZZY = {"Return or refund": ["refund", "return", "broken", "damaged"],
         "Wholesale": ["wholesale", "reseller"],
         "Order status": ["delivery", "arrived", "shipped", "order"]}

def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))

def urgent(text):
    # Only the exact words "urgent" or "today", any capitals. ASAP, "todya" etc. do NOT count.
    return "yes" if re.search(r"\b(urgent|today)\b", text, re.I) else "no"

def category(text):
    """returns (category, how)  how = strong | weak | typo | unsure"""
    t = norm(text)
    for cat, pat in RULES:
        if re.search(pat, t):
            return cat, "strong"
    if re.search(WEAK_ORDER, t):
        return "Order status", "weak"
    tokens = re.findall(r"[a-z]{4,}", t)
    for cat in ["Return or refund", "Wholesale", "Order status"]:
        for kw in FUZZY[cat]:
            for tok in tokens:
                if difflib.SequenceMatcher(None, tok, kw).ratio() >= 0.8:
                    return cat, "typo"
    return "Unsure", "unsure"

def load_prices(folder):
    p = os.path.join(folder, "price_list.csv")
    return list(csv.DictReader(open(p, encoding="utf-8-sig"))) if os.path.exists(p) else []

def price_lookup(text, prices):
    t = norm(text)
    for r in prices:
        word = r["item"].split()[0].lower()          # "Tea 250g" -> "tea"
        if re.search(r"\b" + word + r"\b", t):
            return r["item"], r["unit_price"], "closest match - confirm product"
    return "", "", "item not on price list"

def read_notes(folder, rows, log):
    """Read customer_note_*.txt from the connected folder (read-only) and cross-check order numbers."""
    for fn in sorted(os.listdir(folder)):
        if fn.startswith("customer_note") and fn.endswith(".txt"):
            txt = open(os.path.join(folder, fn), encoding="utf-8").read().strip()
            log.append(f"note {fn}: {txt}")
            for num in re.findall(r"\b\d{4}\b", txt):
                hits = [r["request_id"] for r in rows if re.search(r"\b" + num + r"\b", r["text"])]
                log.append(f"  order {num} appears in requests.csv rows: {', '.join(hits) if hits else 'none'}")

def run(inp, out, folder=None):
    rows = list(csv.DictReader(open(inp, encoding="utf-8-sig")))
    prices = load_prices(folder) if folder else []
    d = os.path.dirname(os.path.abspath(out))
    review, wholesale, log = [], [], []
    if folder:
        log.append("connected folder: " + os.path.abspath(folder) + " (read-only)")
        log.append("files read: " + ", ".join(sorted(os.listdir(folder))))
        log.append(f"price_list.csv: {len(prices)} items -> " + "; ".join(f"{r['item']}={r['unit_price']}" for r in prices))
        read_notes(folder, rows, log)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["request_id", "category", "urgent"])
        for r in rows:
            cat, how = category(r["text"]); u = urgent(r["text"])
            w.writerow([r["request_id"], cat, u])
            if how != "strong":
                review.append([r["request_id"], cat, u, how, r["text"]])
            if cat == "Wholesale" and folder:
                item, price, note = price_lookup(r["text"], prices)
                wholesale.append([r["request_id"], u, r["text"], item, price, note])
    with open(os.path.join(d, "review.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["request_id", "category", "urgent", "decided_by", "text"]); w.writerows(review)
    if folder:
        with open(os.path.join(d, "wholesale_followup.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["request_id", "urgent", "text", "price_list_item", "unit_price", "note"]); w.writerows(wholesale)
    if folder:
        log.append(f"wholesale rows looked up: {len(wholesale)}; with a price-list match: {sum(1 for w_ in wholesale if w_[3])}")
        open(os.path.join(d, "connector_test_log.txt"), "w", encoding="utf-8").write("\n".join(log) + "\n")
    return rows

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("input"); a.add_argument("output"); a.add_argument("--folder")
    x = a.parse_args(); run(x.input, x.output, x.folder)
