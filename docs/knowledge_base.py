"""
Internal Omise CX Knowledge Base — 10 articles used for RAG-based reply drafting.
"""

KB_ARTICLES = [
    {
        "id": "kb_001",
        "title": "Error 401 — Unauthorized",
        "category": "api_error",
        "content": (
            "HTTP 401 Unauthorized means the API key is missing, invalid, or revoked. "
            "Resolution steps: (1) Verify the merchant is using the correct key type — secret key for server-side calls, "
            "public key only for tokenization. (2) Check if the key was recently rotated in the Omise Dashboard under "
            "Settings > API Keys. (3) Confirm the correct environment — live key for production, test key for test mode. "
            "To rotate a key: Dashboard > Settings > API Keys > Regenerate. The old key is invalidated immediately. "
            "If the key was exposed publicly, regenerate it immediately and audit recent API logs for unauthorized usage."
        ),
    },
    {
        "id": "kb_002",
        "title": "Error 402 — Card Declined",
        "category": "api_error",
        "content": (
            "HTTP 402 Payment Required means the charge was declined by the card issuer or Omise's risk engine. "
            "The response body contains 'failure_code' and 'failure_message'. Common failure codes: "
            "'insufficient_funds' — card has no available balance; advise customer to try another card. "
            "'do_not_honor' — generic bank decline; advise customer to contact their bank. "
            "'failed_fraud_check' — Omise's risk engine blocked the transaction; merchant can contact support to review. "
            "'stolen_card' — card reported stolen; do not retry, flag for review. "
            "Never expose the raw failure_code to the cardholder. Use a generic message like "
            "'Your payment was declined. Please try another card or contact your bank.'"
        ),
    },
    {
        "id": "kb_003",
        "title": "Error 422 — Validation Error",
        "category": "api_error",
        "content": (
            "HTTP 422 Unprocessable Entity means the request failed semantic validation. "
            "Common causes and fixes: "
            "(1) Amount below minimum — minimum charge is 2000 satangs (THB 20). Check that amount is in the smallest unit (satangs, not baht). "
            "(2) Missing required fields — every charge requires: amount, currency, and either 'card' (token) or 'source'. "
            "(3) Expired token — card tokens expire after 3 minutes. The merchant must re-tokenize. "
            "(4) Invalid currency — check the list of supported currencies. "
            "(5) Refund amount exceeds original — the sum of all refunds cannot exceed the original charge amount. "
            "Check for rounding: store amounts as integers (satangs) not floats to avoid floating-point drift."
        ),
    },
    {
        "id": "kb_004",
        "title": "Error 500 — Server Error and Retry Guide",
        "category": "api_error",
        "content": (
            "HTTP 500 Internal Server Error is a transient Omise server issue. "
            "Recommended handling: implement exponential backoff — retry after 1s, 2s, 4s (max 3 retries). "
            "Always use idempotency keys on POST /charges so retries do not create duplicate charges. "
            "Include the Idempotency-Key header with a UUID v4 per charge attempt. "
            "If 500 errors persist beyond 3 retries, log the 'request_id' from the response body and contact support. "
            "Before retrying, query GET /charges/{charge_id} to check if the original request succeeded. "
            "Do not assume failure just because you received a 500 — the charge may have been created."
        ),
    },
    {
        "id": "kb_005",
        "title": "How to Issue a Refund",
        "category": "refund",
        "content": (
            "To refund a charge: POST https://api.omise.co/charges/{charge_id}/refunds "
            "with parameter 'amount' (integer in satangs). "
            "Partial refunds are supported — you can refund less than the full amount. "
            "Multiple partial refunds are allowed until the total equals the original charge. "
            "Refunds are only possible on charges with status 'successful'. Failed and pending charges cannot be refunded. "
            "Refund timeline: 5–10 business days to appear in the customer's account, depending on their bank. "
            "Refund fees paid to Omise are not returned. "
            "Time limit: refunds must be issued within 180 days of the original charge. "
            "For bulk refunds, use the API in a loop — there is no batch endpoint. "
            "Rate limit: 100 requests/second in live mode."
        ),
    },
    {
        "id": "kb_006",
        "title": "Webhook Setup and Troubleshooting",
        "category": "integration",
        "content": (
            "To set up webhooks: Dashboard > Settings > Webhooks > Add webhook URL. "
            "Supported events: charge.complete, charge.create, refund.create, transfer.create, dispute.create. "
            "Omise sends a POST with an Event object containing 'key' (event type), 'data', and 'created'. "
            "Your endpoint must return HTTP 200 within 30 seconds or Omise will retry up to 5 times. "
            "Troubleshooting checklist: (1) Is the URL publicly accessible? Localhost will not work — use ngrok for local testing. "
            "(2) Does the endpoint return exactly 200? 201 or 204 are treated as failure. "
            "(3) Validate the X-Omise-Signature HMAC header to confirm authenticity. "
            "(4) Check Dashboard > Settings > Webhooks > Recent Deliveries to see failed attempts. "
            "To replay a webhook: Dashboard > Webhooks > select event > Resend."
        ),
    },
    {
        "id": "kb_007",
        "title": "Card Tokenization with Omise.js",
        "category": "integration",
        "content": (
            "Tokenization converts raw card data into a single-use token (tok_xxxx) without sending card data to your server. "
            "Setup: include Omise.js via CDN, initialize with your public key, and call OmiseCard.open(). "
            "The token is passed to your server as a POST parameter and used as the 'card' parameter in /charges. "
            "Tokens expire after 3 minutes — tokenize immediately before charging, not in advance. "
            "iOS Safari issue: if the card form fails to load on iOS, ensure your page has a valid SSL certificate "
            "and that you are loading Omise.js from the official CDN (not a local copy). "
            "React Native: use the official @omise/omise-react-native package. "
            "Never log or store the raw token on your server — it is single-use and short-lived."
        ),
    },
    {
        "id": "kb_008",
        "title": "API Key Management and Security",
        "category": "account_access",
        "content": (
            "Omise provides two key types: secret key (sk_) for server-side API calls, public key (pkey_) for client-side tokenization only. "
            "To rotate keys: Dashboard > Settings > API Keys > Regenerate. The old key is invalidated immediately — "
            "update all server configurations before rotating to avoid downtime. "
            "If a key is suspected compromised: (1) Rotate immediately via dashboard. "
            "(2) Review recent API logs for unauthorized charges. (3) Contact Omise support to flag the account for monitoring. "
            "Read-only / scoped keys: Omise does not currently support scoped API keys. "
            "For reporting-only access, consider creating a separate dashboard user with view-only permissions "
            "rather than sharing the secret key."
        ),
    },
    {
        "id": "kb_009",
        "title": "Billing, Invoices and Fees",
        "category": "billing",
        "content": (
            "Transaction fees are deducted from settlements, not charged separately. "
            "Settlement is processed weekly — funds from Monday to Sunday are settled the following Wednesday. "
            "Invoices are emailed to the billing contact on the 1st of each month. "
            "To update billing email: Dashboard > Settings > Account > Billing Email. "
            "VAT invoices: Thai merchants can request VAT invoices with their tax ID by contacting billing@omise.co. "
            "To dispute a fee: contact support with the transaction ID and the expected vs actual fee. "
            "International card surcharge: a 0.5% surcharge applies to cards issued outside Thailand — this is listed in the contract addendum. "
            "Double billing: if you believe you were billed twice, email billing@omise.co with both invoice numbers."
        ),
    },
    {
        "id": "kb_010",
        "title": "Idempotency Keys and Safe Retries",
        "category": "integration",
        "content": (
            "Idempotency keys prevent duplicate charges when retrying failed requests. "
            "How to use: include the header 'Idempotency-Key: <uuid-v4>' on any POST request. "
            "If the same key is sent within 24 hours, Omise returns the original response without re-processing. "
            "Keys expire after 24 hours — generate a new key for each new charge attempt. "
            "Important: idempotency only works if the request reaches Omise servers. "
            "If you receive a network timeout (no response), the request may or may not have been processed — "
            "query GET /charges with your idempotency key before retrying: GET /charges?idempotency_key=<key>. "
            "Use UUID v4 as idempotency keys, generated per charge intent, not per retry."
        ),
    },
]
