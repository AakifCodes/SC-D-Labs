"""Module for loading hospital datasets from CSV files."""

# pylint: disable=too-few-public-methods

import csv
from pathlib import Path
from typing import List
from models import Doctor, Patient, Resource


class DataLoader:
    """Class responsible for loading patient, doctor, and resource datasets."""

    def load_patients(self, path: Path) -> List[Patient]:
        """Load patients dataset from a CSV file.

        :param path: Path to the patients CSV file.
        :return: List of Patient objects.
        """
        with open(path, encoding="utf-8", newline="") as file_obj:
            reader = csv.DictReader(file_obj)
            return [
                Patient(
                    row["patient_id"],
                    row["name"],
                    row["urgency"],
                    row["specialty"],
                    row["resource_type"],
                    int(row["priority_score"]),
                    int(row["waiting_time_hours"]),
                )
                for row in reader
            ]

    def load_doctors(self, path: Path) -> List[Doctor]:
        """Load doctors dataset from a CSV file.

        :param path: Path to the doctors CSV file.
        :return: List of Doctor objects.
        """
        with open(path, encoding="utf-8", newline="") as file_obj:
            reader = csv.DictReader(file_obj)
            return [
                Doctor(
                    row["doctor_id"],
                    row["name"],
                    row["specialty"],
                    row["available"].lower() == "true",
                    int(row["current_workload"]),
                )
                for row in reader
            ]

    def load_resources(self, path: Path) -> List[Resource]:
        """Load resources dataset from a CSV file.

        :param path: Path to the resources CSV file.
        :return: List of Resource objects.
        """
        with open(path, encoding="utf-8", newline="") as file_obj:
            reader = csv.DictReader(file_obj)
            return [
                Resource(
                    row["resource_id"],
                    row["name"],
                    row["resource_type"],
                    row["location"],
                    row["available"].lower() == "true",
                )
                for row in reader
            ]
