---
name: greenleaf-inbox-sorter
description: Sorts Greenleaf Pantry customer messages (one per row in a requests.csv) into exactly one of four categories - Order status, Return or refund, Product question, Wholesale - and flags urgent ones. Use when the founder says "sort my inbox", "sort requests.csv", "triage customer messages", "what is urgent today", or hands over a CSV with columns request_id, date, sender, text. Also looks up wholesale enquiries in the connected folder's price_list.csv.
---

# Greenleaf Pantry inbox sorter

Greenleaf Pantry is a small online shop for organic food. The founder answers every
customer message herself and wants to stop doing it from 6 a.m. This skill does the
sorting so she only has to reply.

## Inputs
- `requests.csv` with columns `request_id, date, sender, text` (one request per row).
- A connected folder (Google Drive, or the Sample_Connector_Folder if no real connector
  is available) holding `price_list.csv` (`item, unit_price`) and customer notes (.txt).

## Output (exact format)
`output.csv` with exactly three columns, in this order, one row per request, same order as the input:

| column | values |
|---|---|
| request_id | copied unchanged from the input |
| category | exactly one of: `Order status`, `Return or refund`, `Product question`, `Wholesale` |
| urgent | `yes` or `no` (lower case) |

Side files (never merged into output.csv):
- `review.csv` - every row not decided by a strong rule (typo match, weak rule, or `Unsure`).
- `wholesale_followup.csv` - every Wholesale row plus the matching line from price_list.csv.

## Steps
1. Open requests.csv. Confirm the columns exist and every row has a request_id. Report the row count.
2. Read the connected folder. List the files found. Read price_list.csv and the customer notes.
3. Run `python3 classify.py requests.csv output.csv --folder <connected folder>`
   (or apply the same rules by hand if the script cannot run).
4. For each row decide the category with the rules below. Decide urgent separately with the urgent rule.
5. Write output.csv, review.csv and wholesale_followup.csv.
6. Report: total rows, count per category, urgent count, number of rows in review.csv,
   and which connected-folder files were used.
7. Tell the founder to hand-check 10 random rows before trusting the sort.

## Category rules (owner's own words)
1. **Order status** - where is my order, has it arrived, check the delivery.
2. **Return or refund** - return an order, send an item back, refund, broken or damaged jar, money back.
3. **Product question** - ingredients, allergens (gluten, nuts), how long it keeps once opened.
4. **Wholesale** - trade price, becoming a reseller, a cafe or shop buying in bulk, large quantities (20+ units).

## Urgent rule
`urgent = yes` only if the text contains the whole word **urgent** or **today**, in any capitals
(Urgent, URGENT, Today, TODAY). Otherwise `no`.
Words like ASAP, immediately, now, tonight, "urgently", "todays" or a typo such as "todya" do NOT count.
Urgency never changes the category.

## Edge cases
- **Two topics in one message:** pick the main one using this priority:
  Return or refund > Wholesale > Order status > Product question.
  ("Where is my order 5603? Also is the honey gluten free?" -> Order status.)
- **Another language** (French, Spanish, German...): read the meaning, then sort into the same four English
  categories. The urgent rule still needs the English word "urgent" or "today".
- **Typos** ("ordr", "refnd"): sort by meaning; list the row in review.csv. Do not fix the urgent flag - "todya" stays `no`.
- **Order number only / unclear:** an order word with nothing else -> Order status, listed in review.csv.
- **Nothing fits:** write `Unsure` in category and list the row in review.csv. NEVER invent a fifth category.
- **Blank text or duplicate request_id:** keep the row, write `Unsure`, report it.
- **Wholesale item not on the price list:** say "item not on price list"; never guess a price.
  If the item is only a close match (e.g. "herbal tea" vs "Tea 250g") mark it "closest match - confirm product".
- **Questions that need a business decision** (e.g. "do wholesale prices apply from 20 units?") are not answered by
  this skill; they go to the founder.

## Never
- Never use a category that is not on the list of four.
- Never change request_id values, drop rows, or add columns to output.csv.
- Never mark urgent from tone, ASAP, exclamation marks or your own judgement of importance.
- Never invent a price, a discount, an order status or a refund decision.
- Never write to, move or delete anything in the connected folder (read-only use).
- Never send a reply to a customer. This skill only sorts.

## Connector use
Read-only. The skill reads `price_list.csv` and the customer notes from the connected folder to build
`wholesale_followup.csv`, and checks any order number mentioned in a note against requests.csv.
If no real connector can be attached, use the sample folder and say so in the report.
