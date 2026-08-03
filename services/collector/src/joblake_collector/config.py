from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Base settings shared by every JobLake service.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ENV: str = "dev"  # dev | prod
    LOG_LEVEL: str = "INFO"  # DEBUG | INFO | WARNING | ERROR | CRITICAL

    USER_AGENT: str = "JobLake/0.1 (+https://github.com/laviprog/job-lake)"

    # Habr Career (scraping)
    HABR_CAREER_BASE_URL: str = "https://career.habr.com"
    HABR_CAREER_REQUEST_DELAY_SECONDS: float = 0.5
    HABR_CAREER_MAX_PAGES: int | None = None

    # HH (official API)
    HH_BASE_URL: str = "https://api.hh.ru"
    HH_API_KEY: str | None = None  # required if you use `--source hh`
    HH_REQUEST_DELAY_SECONDS: float = 0.5
    HH_PER_PAGE: int = 100  # HH hard limit
    HH_PERIOD_DAYS: int = 3  # publication window per query
    HH_MAX_RETRIES: int = 3
    HH_BACKOFF_SECONDS: float = 1.0

    # Iceberg REST catalog (Lakekeeper)
    ICEBERG_REST_URI: str = "http://lakekeeper:8181/catalog"
    JOBLAKE_WAREHOUSE: str = "joblake"
    ICEBERG_CATALOG_NAME: str = "joblake"

    # S3 object storage (RustFS)
    S3_ENDPOINT: str = "http://rustfs:9000"
    AWS_REGION: str = "us-east-1"
    RUSTFS_ACCESS_KEY: str = "admin"
    RUSTFS_SECRET_KEY: str = "adminadmin"

    # Bronze layer targets
    BRONZE_NAMESPACE: str = "bronze"
    BRONZE_VACANCIES_TABLE: str = "vacancies_raw"
    BRONZE_ERRORS_TABLE: str = "collect_errors"
    BRONZE_RUNS_TABLE: str = "collection_runs"

    @property
    def is_dev(self) -> bool:
        return self.ENV.strip().lower() == "dev"


settings = Settings()
