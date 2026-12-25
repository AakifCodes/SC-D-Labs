"""Main entry point for the Hospital Resource Allocation Agent."""

from pathlib import Path
from allocation_agent import AllocationAgent
from data_loader import DataLoader

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    """Load hospital datasets and print allocation recommendations."""
    loader = DataLoader()
    patients = loader.load_patients(ROOT / "dataset/patients.csv")
    doctors = loader.load_doctors(ROOT / "dataset/doctors.csv")
    resources = loader.load_resources(ROOT / "dataset/resources.csv")

    for recommendation in AllocationAgent().recommend(
        patients, doctors, resources
    ):
        print(recommendation)


if __name__ == "__main__":
    main()
