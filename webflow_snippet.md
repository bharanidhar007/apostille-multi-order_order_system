# Webflow embed snippet (place in an Embed element or footer)
See the earlier assistant message for the full JS snippet. Key endpoints:
- POST /api/orders/presign/  -> returns presigned PUT URLs for S3 upload
- POST /api/orders/create/   -> create order and returns Stripe checkout URL
- Stripe webhook -> /api/orders/stripe/webhook/
