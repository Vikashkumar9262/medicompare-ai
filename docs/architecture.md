# Architecture

React/Vite -> FastAPI -> SQLAlchemy -> SQLite locally or PostgreSQL with Docker.
CSV pipeline -> normalization + provenance checks -> medicines and dated offers.
Comparison -> exact signature + review gate -> comparable pack costs -> dated source-labelled results.
OCR -> user-reviewed raw text only. Offline experimental ML/DL never bypasses formulation gates.
Redis/Celery optional local authorized CSV task, not an automatic internet scraper.

Threat model: localhost development only, no auth, no personal information, no purchasing. Before public use, implement RBAC, rate limits, upload isolation, HTTPS, security testing and regulatory review. No drug quality or clinical interchangeability assertions are made.
