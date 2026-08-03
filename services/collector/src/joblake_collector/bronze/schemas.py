from pyiceberg.partitioning import PartitionField, PartitionSpec
from pyiceberg.schema import Schema
from pyiceberg.transforms import DayTransform
from pyiceberg.types import LongType, NestedField, StringType, TimestamptzType

VACANCIES_RAW_SCHEMA = Schema(
    NestedField(1, "source", StringType(), required=True),
    NestedField(2, "source_id", StringType(), required=True),
    NestedField(3, "url", StringType(), required=True),
    NestedField(4, "fetched_at", TimestamptzType(), required=True),
    NestedField(5, "payload", StringType(), required=True),
    NestedField(6, "run_id", StringType(), required=True),
    NestedField(7, "ingested_at", TimestamptzType(), required=True),
)

VACANCIES_RAW_PARTITION = PartitionSpec(
    PartitionField(source_id=7, field_id=1000, transform=DayTransform(), name="ingested_at_day"),
)

COLLECT_ERRORS_SCHEMA = Schema(
    NestedField(1, "source", StringType(), required=True),
    NestedField(2, "url", StringType(), required=False),
    NestedField(3, "stage", StringType(), required=True),
    NestedField(4, "error", StringType(), required=True),
    NestedField(5, "run_id", StringType(), required=True),
    NestedField(6, "ingested_at", TimestamptzType(), required=True),
)

COLLECT_ERRORS_PARTITION = PartitionSpec(
    PartitionField(source_id=6, field_id=1000, transform=DayTransform(), name="ingested_at_day"),
)

COLLECTION_RUNS_SCHEMA = Schema(
    NestedField(1, "run_id", StringType(), required=True),
    NestedField(2, "source", StringType(), required=True),
    NestedField(3, "status", StringType(), required=True),
    NestedField(4, "started_at", TimestamptzType(), required=True),
    NestedField(5, "recorded_at", TimestamptzType(), required=True),
    NestedField(6, "finished_at", TimestamptzType(), required=False),
    NestedField(7, "data_interval_start", TimestamptzType(), required=False),
    NestedField(8, "data_interval_end", TimestamptzType(), required=False),
    NestedField(9, "collected", LongType(), required=True),
    NestedField(10, "errors", LongType(), required=True),
    NestedField(11, "failure", StringType(), required=False),
)

COLLECTION_RUNS_PARTITION = PartitionSpec(
    PartitionField(source_id=5, field_id=1000, transform=DayTransform(), name="recorded_at_day"),
)
