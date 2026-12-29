"""Dataset-aware profiles, schema inspection, and relational adapters."""

from ml.datasets.home_credit import aggregate_home_credit_tables
from ml.datasets.inspector import (
    confirm_and_validate_dataset,
    inspect_csv_bytes,
)
from ml.datasets.profiles import (
    DATASET_PROFILES,
    DatasetProfile,
    get_dataset_profile,
    list_dataset_profiles,
)

__all__ = [
    "DATASET_PROFILES",
    "DatasetProfile",
    "aggregate_home_credit_tables",
    "confirm_and_validate_dataset",
    "get_dataset_profile",
    "inspect_csv_bytes",
    "list_dataset_profiles",
]
