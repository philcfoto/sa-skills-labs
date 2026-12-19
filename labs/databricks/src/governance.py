"""
D3: Unity Catalog governance as code.

`render_grants()` turns a role matrix into GRANT statements and `check_least_privilege()` flags the
mistakes that come up in real reviews. `row_filter_sql()` / `column_mask_sql()` produce the UC
functions that hide other brands' rows and mask email for non-privileged groups.

On Databricks, run the output (or sql/03_unity_catalog.sql) in a notebook or SQL editor.
Locally, `masked_view_sql()` swaps `is_account_group_member()` for a literal so the same
CASE logic can be tested in open-source Spark.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# privileges that make sense at each level (subset of UC's model)
VALID = {
    "catalog": {"USE CATALOG", "CREATE SCHEMA", "BROWSE", "ALL PRIVILEGES"},
    "schema": {"USE SCHEMA", "SELECT", "MODIFY", "CREATE TABLE", "CREATE FUNCTION", "CREATE MODEL",
               "CREATE VOLUME", "READ VOLUME", "WRITE VOLUME", "EXECUTE", "ALL PRIVILEGES"},
}


@dataclass
class Role:
    group: str
    catalog: list[str] = field(default_factory=list)
    schemas: dict[str, list[str]] = field(default_factory=dict)    # schema -> privileges


ROLES = [
    Role("esp-data-engineers", ["USE CATALOG", "CREATE SCHEMA"],
         {s: ["USE SCHEMA", "SELECT", "MODIFY", "CREATE TABLE"] for s in ("esp_bronze", "esp_silver", "esp_gold")}),
    Role("esp-analysts", ["USE CATALOG"], {"esp_gold": ["USE SCHEMA", "SELECT"]}),
    Role("esp-data-scientists", ["USE CATALOG"],
         {"esp_silver": ["USE SCHEMA", "SELECT"], "esp_gold": ["USE SCHEMA", "SELECT", "CREATE TABLE"],
          "esp_ml": ["USE SCHEMA", "CREATE MODEL", "CREATE FUNCTION", "EXECUTE"]}),
    Role("reverse-etl-sp", ["USE CATALOG"], {"esp_gold": ["USE SCHEMA", "SELECT"]}),   # Hightouch/Census service principal
]


def render_grants(catalog: str, roles: list[Role] = ROLES) -> list[str]:
    out = []
    for r in roles:
        if r.catalog:
            out.append(f"GRANT {', '.join(r.catalog)} ON CATALOG {catalog} TO `{r.group}`;")
        for schema, privs in r.schemas.items():
            out.append(f"GRANT {', '.join(privs)} ON SCHEMA {catalog}.{schema} TO `{r.group}`;")
    return out


def check_least_privilege(roles: list[Role] = ROLES) -> list[str]:
    """Return review findings; an empty list means the matrix passes."""
    problems = []
    for r in roles:
        for p in r.catalog:
            if p not in VALID["catalog"]:
                problems.append(f"{r.group}: {p} is not a catalog privilege")
        if r.schemas and "USE CATALOG" not in r.catalog and "ALL PRIVILEGES" not in r.catalog:
            problems.append(f"{r.group}: schema grants are useless without USE CATALOG")
        for schema, privs in r.schemas.items():
            for p in privs:
                if p not in VALID["schema"]:
                    problems.append(f"{r.group}: {p} is not a schema privilege")
            if "USE SCHEMA" not in privs:
                problems.append(f"{r.group}: {schema} needs USE SCHEMA for anything else to work")
            if "ALL PRIVILEGES" in privs or "ALL PRIVILEGES" in r.catalog:
                problems.append(f"{r.group}: ALL PRIVILEGES on {schema}; grant specific privileges instead")
            if schema.endswith("bronze") and not r.group.endswith("engineers"):
                problems.append(f"{r.group}: reads raw bronze data (PII, unvalidated)")
            if r.group.endswith("-sp") and ({"MODIFY", "CREATE TABLE"} & set(privs)):
                problems.append(f"{r.group}: a sync service principal should be read-only")
    return problems


def row_filter_sql(catalog: str) -> str:
    """Brand teams see only their own brand's rows; admins see everything."""
    return f"""CREATE OR REPLACE FUNCTION {catalog}.esp_gold.brand_filter(brand_id INT)
RETURN is_account_group_member('esp-admins')
    OR EXISTS (SELECT 1 FROM {catalog}.esp_gold.brand_access a
               WHERE a.brand_id = brand_id AND is_account_group_member(a.group_name));"""


def column_mask_sql(catalog: str) -> str:
    """Email is visible to the privacy team; everyone else sees a masked form (domain kept for analysis)."""
    return f"""CREATE OR REPLACE FUNCTION {catalog}.esp_gold.mask_email(email STRING)
RETURN CASE WHEN is_account_group_member('esp-pii-readers') THEN email
            ELSE concat('***@', split_part(email, '@', 2)) END;"""


def apply_policies_sql(catalog: str) -> list[str]:
    t = f"{catalog}.esp_silver.contacts"
    return [row_filter_sql(catalog), column_mask_sql(catalog),
            f"ALTER TABLE {t} SET ROW FILTER {catalog}.esp_gold.brand_filter ON (brand_id);",
            f"ALTER TABLE {t} ALTER COLUMN email SET MASK {catalog}.esp_gold.mask_email;",
            f"ALTER TABLE {t} ALTER COLUMN email SET TAGS ('pii' = 'email');"]


def masked_view_sql(source: str, view: str, is_pii_reader: bool, allowed_brands: list[int]) -> str:
    """Local stand-in for the UC policies: same CASE logic, group membership passed in as literals."""
    brands = ", ".join(str(int(b)) for b in allowed_brands) or "NULL"
    member = "true" if is_pii_reader else "false"
    return f"""CREATE OR REPLACE TEMP VIEW {view} AS
SELECT contact_id, brand_id,
       CASE WHEN {member} THEN email ELSE concat('***@', split_part(email, '@', 2)) END AS email,
       first_name, country
FROM {source} WHERE brand_id IN ({brands})"""


if __name__ == "__main__":
    print("\n".join(render_grants("main")))
    print("\nleast-privilege findings:", check_least_privilege() or "none")
    bad = [Role("marketing", [], {"esp_bronze": ["SELECT", "ALL PRIVILEGES"]})]
    print("a bad matrix:", *check_least_privilege(bad), sep="\n  ")
    print("\n" + "\n\n".join(apply_policies_sql("main")))
