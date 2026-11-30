Revenue counts only completed orders; refunded and cancelled are excluded.- Docker Postgres uses host port 5433 to avoid a conflict with local Windows PostgreSQL on 5432.
- Connection settings live in .env (ignored by Git); .env.example documents the keys.
- The simulator uses a seeded random generator so any data set can be reproduced exactly.