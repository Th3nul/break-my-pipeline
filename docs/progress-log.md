# Progress Log

## Week 1 (24 Nov - 30 Nov)

**Built**
- Set up WSL2, Docker Desktop, Git, and a PostgreSQL container
- Created the `shop_app` source database (customers, products, orders, order_items) and a seed script
- Added manual test orders and wrote analytics queries (revenue, top products, daily revenue)
- Learned CTEs and wrote a first duplicate-order detector that runs inside a rolled-back transaction

**What broke or surprised me**
- Two PostgreSQL servers (Windows and Docker) were listening on port 5432, so my tools connected to the wrong one. Fixed by mapping Docker to port 5433.
- Windows Python could not run the project that lives in WSL, so I moved to the Ubuntu terminal with a virtual environment.
- A failed insert still used up sequence numbers, so I reset with TRUNCATE ... RESTART IDENTITY.
- My seed script had the database password hard-coded. I moved settings into a .env file that Git ignores.

**What I learned**
- CTEs make multi-step queries readable, and dbt models are built the same way
- Pipeline scripts must be safe to run twice (the seed script now refuses to seed again)
- Credentials belong in environment files, not in code

**Next**
- Day 5: window functions and EXPLAIN
- Week 2: the order simulator
