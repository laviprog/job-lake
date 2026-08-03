from pyiceberg.catalog import Catalog, load_catalog

from joblake_collector.config import settings


def load_bronze_catalog() -> Catalog:
    """Connect to the Lakekeeper REST catalog with S3 (RustFS) file IO."""
    return load_catalog(
        settings.ICEBERG_CATALOG_NAME,
        **{
            "type": "rest",
            "uri": settings.ICEBERG_REST_URI,
            "warehouse": settings.JOBLAKE_WAREHOUSE,
            "s3.endpoint": settings.S3_ENDPOINT,
            "s3.access-key-id": settings.RUSTFS_ACCESS_KEY,
            "s3.secret-access-key": settings.RUSTFS_SECRET_KEY,
            "s3.region": settings.AWS_REGION,
        },
    )
