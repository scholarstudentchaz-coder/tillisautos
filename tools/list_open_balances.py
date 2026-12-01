#!/usr/bin/env python3
"""List deposit bookings from the last N days (default 30) that still need their balance billed.

Usage: python tools/list_open_balances.py [days]
Read-only. It never charges anyone.
"""
import sys, time
from _common import stripe, MODE, money, meta, invoiced_payment_intents


def main():
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    since = int(time.time()) - days * 86400
    done = invoiced_payment_intents()
    print(f"Mode: {MODE}. Deposit bookings in the last {days} days that still need a balance invoice:\n")
    n = 0
    for pi in stripe.PaymentIntent.list(created={"gte": since}, limit=100).auto_paging_iter():
        m = meta(pi)
        if "balance_cents" not in m or pi.status != "succeeded" or pi.id in done:
            continue
        if stripe.Charge.retrieve(pi.latest_charge).amount_refunded:
            continue  # deposit refunded: booking cancelled
        cust = stripe.Customer.retrieve(pi.customer) if pi.customer else None
        when = time.strftime("%Y-%m-%d", time.localtime(pi.created))
        print(f"{pi.id}  {when}  balance {money(int(m['balance_cents']))}  "
              f"{(cust.name if cust else '') or ''} <{(cust.email if cust else '') or ''}>")
        print(f"    {m.get('job_items', '')[:110]}")
        print(f"    where: {m.get('city', '')} {m.get('address', '')} | when: {m.get('date', '')} | notes: {m.get('notes', '')[:60]}")
        n += 1
    print(f"\n{n} booking(s) waiting for a balance invoice.")


if __name__ == "__main__":
    main()
