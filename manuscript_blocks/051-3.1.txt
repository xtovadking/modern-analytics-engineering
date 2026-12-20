import os
from pyspark.sql import functions as F

def publish_snapshot(spark, df, table):
    writer = df.writeTo(table)

    if spark.catalog.tableExists(table):
        writer.overwrite(F.lit(True))
    else:
        writer.using("iceberg") \
            .tableProperty("format-version", "2").create()

def read_postgres(spark, query, schema):
    return spark.read.format("jdbc") \
        .option("url", "jdbc:postgresql://postgres:5432/emap") \
        .option("driver", "org.postgresql.Driver") \
        .option("user", "emap_ingest") \
        .option("password", os.environ["EMAP_INGEST_PASSWORD"]) \
        .option("query", query) \
        .option("customSchema", schema).load()
