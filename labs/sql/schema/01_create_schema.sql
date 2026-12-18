/* =====================================================================
   ESP Lab database (SQL Server / T-SQL)
   Models how email/SMS service providers (Adobe Campaign, Acoustic,
   Dotdigital, Klaviyo) store brands, contacts, consent, campaigns,
   sends, engagement events and attributed orders. Synthetic data only.
   ===================================================================== */
IF DB_ID('esp_lab') IS NULL CREATE DATABASE esp_lab;
GO
USE esp_lab;
GO

DROP TABLE IF EXISTS dbo.orders, dbo.events, dbo.sends, dbo.campaigns,
                     dbo.consents, dbo.contacts, dbo.brands, dbo.providers;
GO

CREATE TABLE dbo.providers (
    provider_id  INT          NOT NULL PRIMARY KEY,
    name         VARCHAR(50)  NOT NULL,
    hq_country   CHAR(2)      NOT NULL,
    segment      VARCHAR(20)  NOT NULL
);

CREATE TABLE dbo.brands (
    brand_id     INT          NOT NULL PRIMARY KEY,
    name         VARCHAR(60)  NOT NULL,
    sector       VARCHAR(40)  NOT NULL,
    provider_id  INT          NOT NULL REFERENCES dbo.providers(provider_id),
    onboarded_at DATETIME2(0) NOT NULL
);

CREATE TABLE dbo.contacts (
    contact_id   INT           NOT NULL PRIMARY KEY,
    brand_id     INT           NOT NULL REFERENCES dbo.brands(brand_id),
    email        VARCHAR(120)  NOT NULL,
    first_name   VARCHAR(40)   NULL,
    country      CHAR(2)       NOT NULL,
    created_at   DATETIME2(0)  NOT NULL,
    source       VARCHAR(20)   NOT NULL
);

CREATE TABLE dbo.consents (
    contact_id   INT           NOT NULL REFERENCES dbo.contacts(contact_id),
    channel      VARCHAR(10)   NOT NULL CHECK (channel IN ('email','sms','push')),
    status       VARCHAR(10)   NOT NULL CHECK (status IN ('opted_in','opted_out','unknown')),
    updated_at   DATETIME2(0)  NOT NULL,
    CONSTRAINT pk_consents PRIMARY KEY (contact_id, channel)
);

CREATE TABLE dbo.campaigns (
    campaign_id   INT          NOT NULL PRIMARY KEY,
    brand_id      INT          NOT NULL REFERENCES dbo.brands(brand_id),
    name          VARCHAR(60)  NOT NULL,
    channel       VARCHAR(10)  NOT NULL,
    campaign_type VARCHAR(12)  NOT NULL,
    sent_at       DATETIME2(0) NOT NULL
);

CREATE TABLE dbo.sends (
    send_id      INT          NOT NULL PRIMARY KEY,
    campaign_id  INT          NOT NULL REFERENCES dbo.campaigns(campaign_id),
    contact_id   INT          NOT NULL REFERENCES dbo.contacts(contact_id),
    sent_at      DATETIME2(0) NOT NULL
);

CREATE TABLE dbo.events (
    event_id     INT          NOT NULL PRIMARY KEY,
    send_id      INT          NOT NULL REFERENCES dbo.sends(send_id),
    event_type   VARCHAR(12)  NOT NULL
        CHECK (event_type IN ('delivered','open','click','bounce','unsubscribe','complaint')),
    event_at     DATETIME2(0) NOT NULL
);

CREATE TABLE dbo.orders (
    order_id               INT            NOT NULL PRIMARY KEY,
    contact_id             INT            NOT NULL REFERENCES dbo.contacts(contact_id),
    order_at               DATETIME2(0)   NOT NULL,
    revenue_gbp            DECIMAL(10,2)  NOT NULL,
    attributed_campaign_id INT            NULL REFERENCES dbo.campaigns(campaign_id)
);
GO

-- Indexes that the exercises benefit from (see exercise 30 on query plans)
CREATE INDEX ix_contacts_brand   ON dbo.contacts(brand_id);
CREATE INDEX ix_sends_campaign   ON dbo.sends(campaign_id) INCLUDE (contact_id, sent_at);
CREATE INDEX ix_events_send_type ON dbo.events(send_id, event_type) INCLUDE (event_at);
CREATE INDEX ix_orders_contact   ON dbo.orders(contact_id, order_at) INCLUDE (revenue_gbp);
GO
