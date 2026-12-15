"""PySpark batch job: clean the transaction history and build per-user / per-day aggregates."""
import sys
from pyspark.sql import SparkSession, functions as F

src = sys.argv[1] if len(sys.argv) > 1 else "data/transactions.parquet"
out = sys.argv[2] if len(sys.argv) > 2 else "data/aggregates"

spark = SparkSession.builder.appName("rupeeradar-ingest").master("local[*]").config("spark.sql.shuffle.partitions", "16").getOrCreate()
df = (spark.read.parquet(src)
      .dropDuplicates()
      .filter((F.col("amount") > 0) & F.col("user_id").isNotNull())
      .withColumn("day", F.to_date("ts")))

daily = df.groupBy("user_id", "day", "category").agg(
    F.count("*").alias("txns"), F.round(F.sum("amount"), 2).alias("spend"),
    F.sum("is_fraud").alias("fraud_txns"))
daily.write.mode("overwrite").parquet(f"{out}/daily")

users = df.groupBy("user_id").agg(
    F.round(F.expr("percentile_approx(amount, 0.5)"), 2).alias("median_amount"),
    F.round(F.avg("amount"), 2).alias("avg_amount"), F.count("*").alias("txns"))
users.write.mode("overwrite").parquet(f"{out}/users")
print("rows:", df.count(), "| daily rows:", daily.count(), "| users:", users.count())
spark.stop()
