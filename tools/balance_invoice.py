#!/usr/bin/env python3
"""Bill the remaining balance for a booking that paid a 30% deposit.

Usage:
    python tools/balance_invoice.py <pi_... or cs_...>            # DRY RUN: shows what it would do
    python tools/balance_invoice.py <pi_... or cs_...> --yes      # charge the saved card for the balance
    python tools/balance_invoice.py <pi_... or cs_...> --yes --email   # email the customer a pay link instead

Only run with --yes after a human has confirmed the job is finished.
It refuses to run twice for the same booking, and refuses if the deposit was refunded.
"""
import sys
from _common import stripe, MODE, money, meta, invoiced_payment_intents


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    yes, email = "--yes" in sys.argv, "--email" in sys.argv
    if len(args) != 1:
        sys.exit(__doc__)
    ref = args[0]

    if ref.startswith("cs_"):
        sess = stripe.checkout.Session.retrieve(ref, expand=["payment_intent"])
        pi = sess.payment_intent
    elif ref.startswith("pi_"):
        pi = stripe.PaymentIntent.retrieve(ref)
    else:
        sys.exit("Give a PaymentIntent (pi_...) or Checkout Session (cs_...) id.")
    if not pi:
        sys.exit("No payment found for that id (was the deposit paid?).")

    m = meta(pi)
    if "balance_cents" not in m:
        sys.exit("This payment has no deposit details, so it is not a deposit booking. Nothing to bill.")
    job, dep, bal = int(m["job_total_cents"]), int(m["deposit_cents"]), int(m["balance_cents"])
    customer = pi.customer
    if pi.status != "succeeded":
        sys.exit(f"Deposit payment status is '{pi.status}', not 'succeeded'. Stopping.")
    charge = stripe.Charge.retrieve(pi.latest_charge)
    if charge.refunded or charge.amount_refunded:
        sys.exit("The deposit was refunded (booking cancelled). Do NOT bill the balance.")
    if not customer:
        sys.exit("No saved customer on this payment, so the card cannot be charged. Use --email with a customer, or invoice manually.")
    if pi.id in invoiced_payment_intents(customer):
        sys.exit("A balance invoice already exists for this booking. Stopping to avoid double billing.")

    cust = stripe.Customer.retrieve(customer)
    print(f"Mode: {MODE}")
    print(f"Booking:  {m.get('job_items', '(no description)')}")
    print(f"Customer: {cust.name or ''} <{cust.email or ''}>  ({customer})")
    print(f"Job total {money(job)}  -  deposit paid {money(dep)}  =  BALANCE {money(bal)}")
    print(f"Method:   {'email a pay link (due in 7 days)' if email else 'charge the saved card now'}")
    if bal <= 0:
        sys.exit("Nothing owed.")
    if not yes:
        print("\nDRY RUN. Nothing was charged. Add --yes after the job is confirmed finished.")
        return

    desc = f"Balance for your detail ({m.get('job_items', '')[:200]}). Job total {money(job)} less {money(dep)} deposit."
    stripe.InvoiceItem.create(customer=customer, amount=bal, currency="usd", description=desc)
    inv_meta = {"balance_for": pi.id, "job_total_cents": str(job), "deposit_cents": str(dep)}
    if email:
        inv = stripe.Invoice.create(customer=customer, collection_method="send_invoice", days_until_due=7,
                                    pending_invoice_items_behavior="include", metadata=inv_meta, description="Balance due")
        inv = stripe.Invoice.finalize_invoice(inv.id)
        inv = stripe.Invoice.send_invoice(inv.id)
    else:
        inv = stripe.Invoice.create(customer=customer, collection_method="charge_automatically",
                                    pending_invoice_items_behavior="include", metadata=inv_meta, description="Balance due",
                                    default_payment_method=pi.payment_method, auto_advance=False)
        inv = stripe.Invoice.finalize_invoice(inv.id)
        try:
            inv = stripe.Invoice.pay(inv.id, payment_method=pi.payment_method, off_session=True)
        except stripe.error.CardError as e:
            print(f"\nCARD DECLINED ({e.user_message}). The invoice {inv.id} is open. Re-run with --email to send a pay link.")
            return
    print(f"\nDone. Invoice {inv.id}: {inv.status}. {getattr(inv, 'hosted_invoice_url', '') or ''}")


if __name__ == "__main__":
    main()
