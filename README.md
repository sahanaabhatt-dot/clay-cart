# CLAY CART — Handmade Pottery Store

A responsive full-stack pottery e-commerce application built with HTML, CSS, JavaScript, Python Flask and MySQL (with SQLite for local development).

## Included features
- Storefront, category browsing, search, sorting and product details
- Customer registration/login with Werkzeug password hashing
- Customer account area with profile editing, saved address add/edit/delete and password changes
- Saved delivery addresses can be selected during checkout
- Persistent cart, checkout, order confirmation and customer order history
- Buy Now button for direct checkout of a selected product
- Customer cancellation for pending orders, with stock restoration
- COD plus clearly labelled UPI/card/net-banking demonstration selections
- Admin dashboard, product/category management, inventory and order status management; admin cancellation restores stock safely
- Responsive layouts and bundled pottery photography
- COD checkout by default (no false claim of online card/UPI processing)

## Run locally (Windows PowerShell)
1. Install Python 3.10+.
2. Open a terminal in this folder (`clay_cart`).
3. Create and activate a virtual environment:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
4. Install packages:
   ```powershell
   python -m pip install -r requirements.txt
   ```
5. Run:
   ```powershell
   python app.py
   ```
6. Visit `http://127.0.0.1:5000`.

Local demo admin: `admin` / `admin123`. Change this before any public deployment. Local demo customer: `aarav@example.com` / `customer123`.

## Production deployment checklist
Set environment variables in the hosting provider; never commit secrets:

- `FLASK_ENV=production`
- `SECRET_KEY` — long, random, private value (required in production)
- `DB_ENGINE=mysql`
- `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`
- `CLAY_CART_ADMIN_USERNAME` and `CLAY_CART_ADMIN_PASSWORD` — use a unique username and password of at least 12 characters. The initial admin is seeded from these variables when no admin exists.
- `COOKIE_SECURE=true` when serving over HTTPS.

Import `database/schema.sql` into your managed MySQL database before deployment. Use persistent database hosting; serverless `/tmp` SQLite is temporary and must not be used for real orders. Product uploads on ephemeral serverless storage are not durable; use object storage or a persistent volume for production uploads.

The Vercel configuration is included, but a successful deployment still depends on correctly configured environment variables and a reachable persistent MySQL service. Test database connectivity, sessions, uploads and order creation on the deployed URL before launch.

## Payments (important)
This package includes Cash on Delivery and UPI, credit card, debit card and net-banking **demo selections** for college presentation. Demo selections do not connect to a bank, do not collect money and are saved with payment status `Demo Only`. Never enter or collect real card/bank details.

Real online payments are not enabled because a merchant payment-gateway account and its API credentials are not available yet. To accept real online payments, create a merchant account with a provider such as Razorpay, then implement server-side payment-order creation, signature and webhook verification, idempotency and verified payment-state updates. Do not simply change the demo mode setting to claim real payments are active. Never store card details in this app.

## Before opening the shop
- Replace sample product names, prices, descriptions and photos with real inventory.
- Update store contact details and policies (shipping, returns, privacy, terms).
- Configure shipping rates, delivery coverage and tax/invoice requirements.
- Change/remove demo customer and local admin credentials.
- Test registration, login, add-to-cart, Buy Now, checkout, pending-order cancellation, stock restoration and admin order status on desktop and mobile.
- Take database backups and configure monitoring.

## Security notes
The app uses secure password hashing, HTTP-only/SameSite session cookies, production secret-key enforcement, basic security response headers, and a same-site login redirect check. This is not a substitute for a professional security review. Add CSRF protection consistently to every state-changing form/API, rate limiting, audit logging and a robust payment integration before accepting substantial public traffic.

## Shop improvements

The shop supports search, category, price range, stock availability, and recommended/newest or price sorting. Buy Now is available on product cards and product detail pages.


## Customer experience and security improvements

- Customers can save products to a persistent wishlist after signing in.
- Customers can track an order using its Clay Cart order number and the phone number used at checkout.
- Contact Us submissions are stored in the database and can be managed from Admin → Customer Messages.
- Product reviews are limited to delivered orders, one review per product per order, and require administrator approval before appearing publicly.
- POST requests are protected with session-based CSRF tokens.
- Database startup creates the review, wishlist and contact-message tables when they are missing.
- Storefront and admin layouts include additional small-screen responsive safeguards.
