from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def main() -> None:
    spark = SparkSession.builder.appName("smoke-test").getOrCreate()

    stats = (
        spark.range(1_000_000)
        .withColumn("bucket", F.col("id") % 10)
        .groupBy("bucket")
        .agg(F.count("*").alias("rows"), F.sum("id").alias("total"))
        .orderBy("bucket")
    )
    stats.show()
    print(f"smoke test ok: spark {spark.version}, {stats.count()} buckets")

    spark.stop()


if __name__ == "__main__":
    main()
