from session import create_session

spark = create_session("emap-incremental-products")

spark.sql("""
    CREATE TABLE IF NOT EXISTS emap.silver.dim_products
    USING iceberg AS
    SELECT product_id, category,
           DATE '2026-01-01' AS valid_from,
           CAST(NULL AS DATE) AS valid_to,
           CAST(0 AS BIGINT) AS change_id
    FROM emap.bronze.products
""")

spark.sql("""
    CREATE TABLE IF NOT EXISTS emap.bronze.product_changes
    USING iceberg AS
    SELECT CAST(1 AS BIGINT) AS change_id,
           CAST(1002 AS BIGINT) AS product_id,
           'Office Equipment' AS category,
           DATE '2026-01-02' AS effective_date
""")

checkpoint = spark.sql("""
    SELECT COALESCE(MAX(change_id), 0)
    FROM emap.silver.dim_products
""").first()[0]

changes = spark.sql(f"""
    SELECT c.*, d.valid_from AS previous_from,
           d.category AS previous_category
    FROM emap.bronze.product_changes c
    LEFT JOIN emap.silver.dim_products d
      ON c.product_id = d.product_id
     AND d.valid_to IS NULL
    WHERE c.change_id > {checkpoint}
""").cache()

count = changes.count()
if count:
    bounds = changes.selectExpr(
        "min(change_id) AS lo", "max(change_id) AS hi").first()
    if bounds.lo != checkpoint + 1 or bounds.hi != checkpoint + count:
        raise ValueError("Gap in committed change sequence")

if (changes.select("product_id").distinct().count() != count
        or changes.select("change_id").distinct().count() != count):
    raise ValueError("Conflicting change events")

if changes.filter("""
    previous_from IS NULL OR effective_date IS NULL
    OR effective_date <= previous_from
    OR category IS NULL OR category = previous_category
""").count():
    raise ValueError("Invalid product change")

changes.createOrReplaceTempView("pending_changes")

if count:
    spark.sql("""
        MERGE INTO emap.silver.dim_products t
        USING (
            SELECT *, previous_from AS match_from,
                   TRUE AS close_row
            FROM pending_changes

            UNION ALL

            SELECT *, effective_date AS match_from,
                   FALSE AS close_row
            FROM pending_changes
        ) s
        ON t.product_id = s.product_id
       AND t.valid_from = s.match_from

        WHEN MATCHED AND s.close_row THEN
            UPDATE SET valid_to = s.effective_date

        WHEN NOT MATCHED AND NOT s.close_row THEN
            INSERT (
                product_id, category, valid_from,
                valid_to, change_id
            )
            VALUES (
                s.product_id, s.category,
                s.effective_date, NULL, s.change_id
            )
    """)

spark.stop()
