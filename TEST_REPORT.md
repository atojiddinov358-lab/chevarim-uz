# CHEVARIM.UZ — QA report

Date: 2026-12-18

## Completed checks

- Django `manage.py check`: passed, no issues.
- `makemigrations --check --dry-run`: passed, no model/migration drift.
- Automated Django tests: 10 passed.
- Existing SQLite migration: migrations `0005_marketplace_upgrade` and `0006_portfolio_reviews` applied successfully.
- SQLite `PRAGMA integrity_check`: `ok`.
- Existing records preserved during migration: 1 user, 1 tailor, 1 product remained present.
- Static collection: 127 source static files collected and 635 post-processed files reported by WhiteNoise.
- Production `check --deploy`: passed with no warnings when supplied a generated long secret key and HTTPS environment settings.
- Smoke requests: home, catalog, tailor list, favorites, order form, registration, login, top lists, robots.txt, sitemap.xml, product detail, tailor dashboard and token-protected order tracking all returned HTTP 200 with a valid local host.

## Automated test coverage

- Invalid order tracking token is rejected.
- Valid tracking token displays order status.
- Tailor can advance an order through an allowed status.
- Tailor cannot skip workflow states.
- Order submission creates a tracking token and initial history entry.
- Review submission is accepted only for delivered orders.
- New orders cannot receive reviews.
- A different user cannot update another tailor's order.

## Verification limitations

The execution container runs Python 3.13 while the uploaded project's Pillow extension was built for Python 3.14. Django checks, database migrations, template smoke requests and application tests were run with a temporary Pillow import stub because these checks do not process image bytes. Actual image decoding, image uploads in a browser, responsive visual review on physical devices, email/SMS/Telegram delivery, PostgreSQL connectivity and a live `.uz` DNS/HTTPS deployment were not verified here.

Do not treat the site as live until a real server, PostgreSQL database, persistent media storage, domain DNS and HTTPS certificate have been configured and tested.
