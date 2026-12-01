# Tillis Auto Aesthetics: payments runbook (for the bot that handles Stripe)

Read this fully before doing anything. If anything here is unclear, STOP and ask Chaz.

## How bookings are paid
- Customers book at tillis.autos/book/. They pay a **flat $50 refundable deposit** by card. The card is saved.
- The rest (the "balance") is charged to that saved card **after the job is finished**.
- The **monthly plan** has no deposit and is handled by Stripe subscriptions. Do not touch plan subscriptions without being told to.
- **Dealers and brokers** are invoiced per vehicle from the Stripe dashboard. They are not part of the deposit flow.
- Every deposit payment in Stripe has these metadata fields: `job_total_cents`, `deposit_cents`, `balance_cents`, `job_items`, `city`, `address`, `date`, `notes`.

## The two scripts (run from the project folder)
Set `STRIPE_SECRET_KEY` to the **restricted** key (see "Key" below). The scripts say TEST or LIVE at the top of every run.

1. **See who owes a balance** (read-only, always safe):
   `python tools/list_open_balances.py 30`
   Lists deposit bookings from the last 30 days with no balance invoice yet, not refunded.

2. **Bill the balance for one booking:**
   - Dry run (safe, charges nothing): `python tools/balance_invoice.py pi_XXXX`
   - Charge the saved card: `python tools/balance_invoice.py pi_XXXX --yes`
   - If the card is declined, or the customer asked to pay another way: `python tools/balance_invoice.py pi_XXXX --yes --email` (emails a pay link, due in 7 days)
   The script refuses to run twice for the same booking and refuses if the deposit was refunded.

## Rules (do not break these)
1. **Never run `--yes` unless Chaz (or the detailer through Chaz) has confirmed that specific job is finished.** Always do the dry run first and read the amounts back.
2. **Never refund, cancel, or change a payment unless Chaz explicitly tells you to, naming the booking.** The deposit is refundable. If asked to refund one: refund the deposit payment in full, then do NOT bill the balance.
3. Never charge a customer more than the BALANCE the script shows. Never invent amounts. If a job changed price (for example the car was dirtier than selected), Chaz must tell you the new total in writing; then send a separate invoice for the difference, do not edit the original.
4. Never share, print, or store the Stripe key anywhere. Never paste it into chat.
5. Do not touch Connect accounts, transfers, payouts, bank settings, or the Stripe account settings.
6. Use TEST mode for practice. Only use the LIVE key when Chaz says to.
7. If a script prints an error you do not understand, stop and report it. Do not retry in a loop.
8. Keep a plain list of everything you did (date, booking id, amount, result) and give it to Chaz.

## The key (give the bot the smallest key that works)
In the Stripe dashboard go to **Developers, then API keys, then Create restricted key**. Give it:
- Customers: **Read**
- PaymentIntents: **Read**
- Charges: **Read**
- Checkout Sessions: **Read**
- Invoices: **Write**
- Invoice items: **Write**
- Everything else: **None** (no Refunds, no Transfers, no Payouts, no Accounts)
That way the bot can bill balances but cannot refund, move money out, or change settings. Refunds stay with Chaz.
Practice first with a sandbox restricted key. Create the live one separately.
If a run fails with a "permission" error, report exactly which permission Stripe names and ask Chaz to add it. Never ask for or use the full secret key instead.

## Where things are
- Stripe payments: dashboard.stripe.com/payments (click a payment and open its Metadata to see the job details).
- Invoices: dashboard.stripe.com/invoices
- Website and checkout code: the `tillisautos` GitHub repo and the Cloudflare Worker named `tillis-checkout`.
- Dealer and Turo quote requests arrive by email through Formspree.
