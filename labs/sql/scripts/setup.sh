#!/usr/bin/env bash
# Creates the esp_lab database and loads the CSVs inside the running container.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo "Create labs/sql/.env from .env.example first"; exit 1; }
set -a; source .env; set +a
SQLCMD="/opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P $MSSQL_SA_PASSWORD -C -b"
echo "Waiting for SQL Server..."
for i in {1..30}; do docker exec esp-lab-mssql $SQLCMD -Q "SELECT 1" >/dev/null 2>&1 && break; sleep 2; done
docker exec esp-lab-mssql $SQLCMD -i /schema/01_create_schema.sql
docker exec esp-lab-mssql $SQLCMD -i /schema/02_load_data.sql
echo "Done. Database: esp_lab"
