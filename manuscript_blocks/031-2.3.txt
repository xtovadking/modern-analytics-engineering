import os
from pyspark.sql import SparkSession


def create_session(name):
    builder = SparkSession.builder.appName(name).config(
        "spark.sql.extensions",
        "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions"
    ).config("spark.sql.session.timeZone", "UTC")

    options = {
        "": "org.apache.iceberg.spark.SparkCatalog",
        ".type": "rest",
        ".uri": "http://polaris:8181/api/catalog",
        ".warehouse": "emap",
        ".rest.auth.type": "oauth2",
        ".oauth2-server-uri": "http://polaris:8181/api/catalog/v1/oauth/tokens",
        ".credential": os.environ["POLARIS_WRITER_ID"] + ":" +
                       os.environ["POLARIS_WRITER_SECRET"],
        ".scope": "PRINCIPAL_ROLE:ALL",
        ".header.Polaris-Realm": "EMAP",
        ".io-impl": "org.apache.iceberg.aws.s3.S3FileIO",
        ".s3.endpoint": "http://rustfs:9000",
        ".s3.path-style-access": "true"
    }

    for key, value in options.items():
        builder = builder.config("spark.sql.catalog.emap" + key, value)

    return builder.getOrCreate()
