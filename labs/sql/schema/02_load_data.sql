/* Load the CSVs (mounted into the container at /data by docker-compose.yml).
   Empty CSV fields load as NULL (first_name, attributed_campaign_id). */
USE esp_lab;
GO

BULK INSERT dbo.providers FROM '/data/providers.csv' WITH (FORMAT='CSV', FIRSTROW=2, TABLOCK);
BULK INSERT dbo.brands    FROM '/data/brands.csv'    WITH (FORMAT='CSV', FIRSTROW=2, TABLOCK);
BULK INSERT dbo.contacts  FROM '/data/contacts.csv'  WITH (FORMAT='CSV', FIRSTROW=2, TABLOCK);
BULK INSERT dbo.consents  FROM '/data/consents.csv'  WITH (FORMAT='CSV', FIRSTROW=2, TABLOCK);
BULK INSERT dbo.campaigns FROM '/data/campaigns.csv' WITH (FORMAT='CSV', FIRSTROW=2, TABLOCK);
BULK INSERT dbo.sends     FROM '/data/sends.csv'     WITH (FORMAT='CSV', FIRSTROW=2, TABLOCK);
BULK INSERT dbo.events    FROM '/data/events.csv'    WITH (FORMAT='CSV', FIRSTROW=2, TABLOCK);
BULK INSERT dbo.orders    FROM '/data/orders.csv'    WITH (FORMAT='CSV', FIRSTROW=2, TABLOCK);
GO

-- Blank first names arrive as empty strings in some drivers; normalise to NULL
UPDATE dbo.contacts SET first_name = NULL WHERE first_name = '';
GO

SELECT 'providers' AS tbl, COUNT(*) AS rows_loaded FROM dbo.providers UNION ALL
SELECT 'brands',    COUNT(*) FROM dbo.brands    UNION ALL
SELECT 'contacts',  COUNT(*) FROM dbo.contacts  UNION ALL
SELECT 'consents',  COUNT(*) FROM dbo.consents  UNION ALL
SELECT 'campaigns', COUNT(*) FROM dbo.campaigns UNION ALL
SELECT 'sends',     COUNT(*) FROM dbo.sends     UNION ALL
SELECT 'events',    COUNT(*) FROM dbo.events    UNION ALL
SELECT 'orders',    COUNT(*) FROM dbo.orders;
GO
