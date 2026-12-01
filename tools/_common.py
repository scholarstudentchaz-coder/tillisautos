import os, sys
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))
except Exception:
    pass
import stripe

key = os.environ.get("STRIPE_SECRET_KEY", "")
if not key:
    sys.exit("Set STRIPE_SECRET_KEY (use a RESTRICTED key, see tools/RUNBOOK.md).")
stripe.api_key = key
MODE = "LIVE" if key.startswith(("sk_live_", "rk_live_")) else "TEST (sandbox)"


def meta(obj):
    """Stripe metadata as a plain dict."""
    m = getattr(obj, "metadata", None)
    return m.to_dict() if m else {}


def money(cents):
    return f"${cents / 100:,.2f}".replace(".00", "")


def invoiced_payment_intents(customer_id=None):
    """Return the set of PaymentIntent ids that already have a balance invoice."""
    done = set()
    kw = {"limit": 100}
    if customer_id:
        kw["customer"] = customer_id
    for inv in stripe.Invoice.list(**kw).auto_paging_iter():
        pid = meta(inv).get("balance_for")
        if pid:
            done.add(pid)
    return done
