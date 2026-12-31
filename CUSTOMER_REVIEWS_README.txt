CUSTOMER REVIEWS FEATURE

What was added:
- Customers must be signed in to submit a review.
- A customer can review a product only when an order containing that product is marked delivered.
- Ratings are from 1 to 5 stars; review text must be 5 to 2,000 characters.
- Only one review is allowed for the same product in the same order.
- New reviews are pending and do not appear publicly until approved by an administrator.
- Admins can open /admin/reviews to approve or reject submitted reviews.
- Approved reviews appear on the product detail page.

Database:
- The product_reviews table is created automatically by init_database() for SQLite and MySQL.
- No manual SQL command is required. The table is created on the next application startup/deployment.

Validation performed on this package:
- Modified Python files passed Python syntax compilation.
- All HTML/Jinja templates parsed successfully.
- SQLite review-table migration and the unique review constraint were tested.
- A full Flask runtime test was not run in this environment because the project dependencies are not installed here.
