# Clay Cart improvements in this package

## Customer storefront
- Search checks product name, description and category.
- Filters include category, minimum/maximum price and stock availability.
- Sorting includes recommended/newest and price low-to-high or high-to-low.
- Product cards and product detail pages include Add to Cart and Buy Now.
- Buy Now carries the selected product quantity into checkout.

## Customer account
- Account menu now includes My Account and My Orders.
- Customers can edit their name, email and phone number.
- Customers can add, edit and delete saved delivery addresses.
- Saved addresses can be selected to fill checkout delivery fields.
- Customers can change their password after verifying the current password.
- Customers can cancel their own Pending orders. Stock is restored once; cancellation is also visible to the admin.

## Payments
- COD is available for real cash-on-delivery orders.
- UPI, credit card, debit card and net banking are demo-only selections. They do not contact a bank or collect money. No card details are requested or stored.
- Real online payment processing still requires a merchant gateway account and secure server-side integration.

## Admin
- Admin can view customer cancellations and manage order/payment status.
- If admin cancels an order, stock is restored. A cancelled order cannot be reopened to avoid stock inconsistencies.

## Database
- A `customer_addresses` table is created automatically for SQLite and MySQL when the app initializes. Existing databases are kept; this is a non-destructive table addition.
