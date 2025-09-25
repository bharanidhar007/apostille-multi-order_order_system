# Apostille & Embassy Order System (Django + DRF)

Minimal starter repository implementing:
- Django + DRF API for orders
- Stripe Checkout creation + webhook handler
- Presigned S3 upload endpoint (client uploads directly to S3)
- Models: Service, ShippingOption, Order, OrderItem, UploadedFile

## Quickstart (dev)
1. Create a virtualenv and install dependencies:
   ```
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
2. Set environment variables (see `.env.example`) or export them in your shell.
3. Run migrations:
   ```
   python manage.py migrate
   ```
4. Create a superuser:
   ```
   python manage.py createsuperuser
   ```
5. Run the dev server:
   ```
   python manage.py runserver
   ```

## Notes
- Use Stripe test keys when developing. Configure webhook endpoint in Stripe dashboard.
- This repo is a starter template — adjust and extend according to business rules (pricing logic, localization, background tasks).
