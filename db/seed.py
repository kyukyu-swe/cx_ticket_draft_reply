"""
Seed 40 fake CX support tickets across 5 merchants.
Run: python -m db.seed
"""

import random
import uuid
from datetime import datetime, timedelta

from db.database import SessionLocal, Ticket, init_db

MERCHANTS = ["mch_001", "mch_002", "mch_003", "mch_004", "mch_005"]
NOW = datetime(2026, 3, 15, 12, 0, 0)

TICKETS_DATA = [
    # --- api_error (10) ---
    ("Getting 401 Unauthorized on every API call since yesterday",
     "Hi, all our charges are failing with a 401 error starting from yesterday afternoon. We haven't changed anything on our end. Our secret key is still the same. Please help urgently."),
    ("402 error on all transactions — card being declined",
     "We are getting HTTP 402 on about 30% of our transactions today. The customers say their cards are fine. Is there an issue on your side or is this a card issuer problem?"),
    ("422 Unprocessable Entity when creating a charge",
     "We keep getting 422 errors when we try to create a charge. The amount is 500 THB which should be above the minimum. The request body looks correct to us. What are we missing?"),
    ("Intermittent 500 errors on charge creation",
     "We are experiencing random 500 Internal Server Errors on the /charges endpoint. It happens about 1 in every 20 requests. Should we retry automatically? How long should we wait between retries?"),
    ("API key suddenly invalid after dashboard update",
     "After one of our developers updated settings in the Omise dashboard, our live API key stopped working and we are getting 401 errors. Did something change?"),
    ("Error 402 — what does 'failed_fraud_check' mean?",
     "We got a 402 with failure_code 'failed_fraud_check' on a large transaction. The customer is a regular buyer. How do we appeal this or whitelist the customer?"),
    ("Getting 422 on refund endpoint — 'amount exceeds original charge'",
     "When we try to issue a refund, we get 422 with message 'amount exceeds original charge'. The refund amount is exactly the same as the original. Is there a rounding issue?"),
    ("All test mode charges returning 500",
     "In test mode, 100% of our charge attempts return 500 errors. This started 2 hours ago. Is your test environment down?"),
    ("401 error only on specific endpoint",
     "We get 401 only when calling /customers but not on /charges. We are using the same secret key for both. Is there a permission issue?"),
    ("402 decline with 'do_not_honor' — how to handle?",
     "We received a 402 with failure_code 'do_not_honor'. What should we tell our customer? Is there a way to retry or should they use a different card?"),

    # --- billing (8) ---
    ("Charged twice for the same month",
     "Our invoice for March shows two separate charges for the same billing period. We were billed on March 1st and again on March 3rd for the same amount. Please investigate."),
    ("Unexpected fee on our statement",
     "We noticed a line item 'international card surcharge' on this month's statement that we have not seen before. We do not recall agreeing to this fee. Can you explain?"),
    ("Invoice not received for last month",
     "We did not receive our invoice for February 2026. Our accounts payable team needs it for bookkeeping. Can you resend it to billing@ourcompany.com?"),
    ("Transaction fee higher than expected",
     "Our contract says 2.5% per transaction but we are being charged 3.2% on several transactions. Is this correct or is there an error in the billing system?"),
    ("Need VAT invoice for Thai tax purposes",
     "We need a proper VAT invoice with our company tax ID for all transactions in Q1 2026. The current invoices do not include our tax ID. How do we update this?"),
    ("Settlement amount does not match transaction total",
     "The settled amount in our bank account is 500 THB less than the total transactions for the week ending March 8. Is this a fee deduction? Why wasn't it itemized?"),
    ("How to update billing email address",
     "We recently changed our finance team email. How do we update the billing contact email in the dashboard so invoices go to the new address?"),
    ("Early termination fee question",
     "We are considering pausing our Omise integration for 3 months. Are there any early termination or inactivity fees we should be aware of?"),

    # --- integration (8) ---
    ("Webhook not firing after successful charge",
     "We set up a webhook endpoint for charge.complete events but it is never called after a successful charge. We verified the URL is correct and returns 200. What else should we check?"),
    ("How to tokenize a card with Omise.js on mobile web",
     "We are building a mobile web checkout using Omise.js. The desktop version works but on iOS Safari the card form does not load. Is there a known issue with iOS?"),
    ("3DS redirect not returning to our site",
     "After a customer completes 3DS authentication, they are not being redirected back to our return_uri. The charge shows as successful but the customer sees a blank page."),
    ("SDK for React Native — is it available?",
     "Do you have an official React Native SDK? We are migrating from the web SDK and cannot find React Native documentation on your site."),
    ("Idempotency key not working as expected",
     "We are sending the same Idempotency-Key on retries but sometimes we get duplicate charges. Under what conditions does the idempotency key guarantee apply?"),
    ("How to test webhook locally during development",
     "Our webhook endpoint is on localhost. How do we test webhook delivery locally? Is there a way to replay webhook events from the dashboard?"),
    ("Charge capture vs authorization — how does it work?",
     "We want to authorize a charge at booking time and capture it later at checkout. How do we create an uncaptured charge and then capture it? Is there a time limit?"),
    ("Currency conversion question for SGD charges",
     "We charge customers in SGD but our settlement currency is THB. Does Omise handle the conversion automatically? What exchange rate is used?"),

    # --- account_access (6) ---
    ("Cannot log in to Omise dashboard — account locked",
     "Our main admin account appears to be locked. We tried resetting the password but the reset email never arrives. We have a live integration running and need urgent access."),
    ("Need to rotate API keys — possible security breach",
     "We suspect our secret key may have been exposed in a public GitHub repository. How do we rotate our API keys immediately without downtime?"),
    ("Team member account deleted accidentally",
     "One of our admins accidentally deleted a team member's account. How do we restore it? The team member had custom permissions we need to recreate."),
    ("Two-factor authentication — lost access to authenticator app",
     "One of our team members lost access to their 2FA authenticator after changing phones. They cannot log in. How do we reset their 2FA?"),
    ("How to create a read-only API key for reporting",
     "We want to give our data analytics team access to transaction data without giving them full API access. Is there a way to create a read-only or scoped API key?"),
    ("Dashboard showing wrong business name",
     "Our business name in the Omise dashboard still shows our old company name. We rebranded 3 months ago. How do we update the legal business name and display name?"),

    # --- refund (5) ---
    ("How to issue a partial refund",
     "A customer was charged 1500 THB but only received goods worth 1000 THB. We want to refund 500 THB. Is partial refund supported and how do we do it via the API?"),
    ("Refund was issued but customer has not received money",
     "We issued a refund 8 days ago and it shows as 'refunded' in our dashboard but the customer says the money has not appeared in their account. What is the expected timeline?"),
    ("Refund failing — charge already settled",
     "We are getting an error when trying to refund a charge from 45 days ago. Is there a time limit for issuing refunds? What is the maximum refund window?"),
    ("Customer requesting refund for fraudulent charge",
     "A customer is claiming a charge on their card is fraudulent and they did not make the purchase. How should we handle this? Should we refund first or wait for a chargeback?"),
    ("Bulk refunds — is there an API for this?",
     "We need to refund 200 customers due to a pricing error. Is there a bulk refund API endpoint or do we need to call the refund endpoint 200 times individually?"),

    # --- general (3) ---
    ("What are Omise's supported countries?",
     "We are expanding to Malaysia and Indonesia. Does Omise support merchants in those countries? What currencies and payment methods are available there?"),
    ("How do I contact Omise support directly?",
     "Is there a phone number or live chat for urgent support? Our integration is down and we need immediate help beyond the ticketing system."),
    ("PCI compliance documentation request",
     "Our enterprise client requires proof that we are using a PCI-DSS compliant payment processor. Can you provide a PCI compliance certificate or letter of attestation for Omise?"),
]


def seed() -> None:
    init_db()
    rng = random.Random(42)
    db = SessionLocal()
    try:
        existing = db.query(Ticket).count()
        if existing >= len(TICKETS_DATA):
            print(f"Database already has {existing} tickets — skipping seed.")
            return

        rows = []
        for idx, (subject, body) in enumerate(TICKETS_DATA):
            merchant_id = MERCHANTS[idx % len(MERCHANTS)]
            offset_hours = rng.randint(0, 72)
            created_at = NOW - timedelta(hours=offset_hours)
            rows.append(Ticket(
                ticket_id=f"TKT-{1000 + idx}",
                merchant_id=merchant_id,
                subject=subject,
                body=body,
                status="pending",
                created_at=created_at,
            ))

        db.bulk_save_objects(rows)
        db.commit()
        print(f"Seeded {len(rows)} tickets.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
