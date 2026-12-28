# SmartRobor backend

Use JDK 21 and run the Maven wrapper from `backend/`. Set the IDE working
directory to this folder too, so Spring Boot can find `.env`.

1. Copy `.env.example` to `.env` once. In PowerShell run
   `Copy-Item .env.example .env`. On macOS or Linux run `cp .env.example .env`.
2. In Supabase, open **Connect → Session Pooler**. Fill in the host without
   a URL scheme, port, database, full username and database password.
   Get credentials privately from the team. Keep `.env` out of Git.
3. Run `.\mvnw.cmd test` on Windows or `./mvnw test` on macOS or Linux.
   The context test connects to the configured database.
4. Run `.\mvnw.cmd spring-boot:run` or `./mvnw spring-boot:run`.
   The default port is 8080. Restart after editing `.env`.

Spring reads `.env` as Java properties. Leave values unquoted and double
literal backslashes. Process environment variables override the file.
Deployments can supply the same variables directly, or use a complete
`DB_URL` starting with `jdbc:postgresql://` plus `DB_USERNAME` and `DB_PASSWORD`.
