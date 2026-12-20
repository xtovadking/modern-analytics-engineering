from statistics import median
from time import perf_counter
from pyspark.sql import functions as F
from session import create_session

spark = create_session("emap-performance-lab")

spark.conf.set("spark.sql.shuffle.partitions", "16")
spark.conf.set("spark.sql.autoBroadcastJoinThreshold", "-1")

facts = spark.range(300_000, numPartitions=8).selectExpr(
    "id AS sample_id",
    """CASE WHEN id % 10 != 9 THEN 1001
            WHEN id % 20 = 9 THEN 1002
            ELSE 1003 END AS product_id"""
).cache()

products = spark.table("emap.bronze.products").cache()

facts.count()
products.count()

def benchmark(optimized):
    spark.conf.set(
        "spark.sql.adaptive.enabled",
        str(optimized).lower()
    )

    durations = []

    for iteration in range(4):
        dimension = F.broadcast(products) if optimized else products

        query = facts.join(dimension, "product_id") \
            .groupBy("category").count()

        started = perf_counter()
        result = sorted(tuple(row) for row in query.collect())
        elapsed = perf_counter() - started

        if iteration > 0:
            durations.append(elapsed)

    query.explain("formatted")

    return median(durations), result

baseline_time, baseline_result = benchmark(False)
optimized_time, optimized_result = benchmark(True)

assert baseline_result == optimized_result
assert sum(count for _, count in optimized_result) == 300_000

print("Baseline seconds:", baseline_time)
print("Optimized seconds:", optimized_time)

facts.unpersist()
products.unpersist()
spark.stop()
