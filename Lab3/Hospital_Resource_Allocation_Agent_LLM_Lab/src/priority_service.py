"""Module for calculating patient priority scores and ranking patients."""

# pylint: disable=too-few-public-methods

from typing import Dict, List
from models import Patient


class PriorityService:
    """Service responsible for calculating priority scores

    and ranking patients.
    """

    URGENCY_WEIGHT: Dict[str, int] = {
        "Critical": 100,
        "High": 75,
        "Medium": 50,
        "Low": 25,
    }

    def calculate(self, patient: Patient) -> int:
        """Calculate the priority score for a given patient.

        :param patient: The patient whose priority score is calculated.
        :return: The calculated priority score integer.
        """
        base_weight = self.URGENCY_WEIGHT.get(patient.urgency, 0)
        waiting_bonus = min(patient.waiting_time_hours * 2, 20)
        return min(base_weight + waiting_bonus, 120)

    def rank(self, patients: List[Patient]) -> List[Patient]:
        """Sort and return patients ranked by priority score.

        :param patients: List of patients to rank.
        :return: Sorted list of patients in descending order of priority.
        """
        return sorted(patients, key=self.calculate, reverse=True)
