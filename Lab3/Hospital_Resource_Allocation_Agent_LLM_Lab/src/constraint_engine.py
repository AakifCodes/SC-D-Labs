"""Module for managing constraints and filtering eligible doctors/resources."""

# pylint: disable=too-few-public-methods

from typing import List
from models import Doctor, Patient, Resource


class ConstraintEngine:
    """Engine responsible for validating constraints for patient allocation."""

    def eligible_doctors(
        self,
        patient: Patient,
        doctors: List[Doctor],
    ) -> List[Doctor]:
        """Filter and return doctors eligible for a given patient.

        :param patient: The patient requiring a doctor.
        :param doctors: List of all available doctors.
        :return: List of eligible doctors.
        """
        return [
            doc for doc in doctors
            if doc.available and doc.specialty == patient.specialty
        ]

    def eligible_resources(
        self,
        patient: Patient,
        resources: List[Resource],
    ) -> List[Resource]:
        """Filter and return resources eligible and available for a patient.

        :param patient: The patient requiring a resource.
        :param resources: List of all hospital resources.
        :return: List of eligible and available resources.
        """
        return [
            res for res in resources
            if res.available and res.resource_type == patient.resource_type
        ]

    def is_feasible(
        self,
        patient: Patient,
        doctor: Doctor,
        resource: Resource,
    ) -> bool:
        """Check if an assignment between patient, doctor,

        and resource is feasible.

        :param patient: The patient to assign.
        :param doctor: The candidate doctor.
        :param resource: The candidate resource.
        :return: True if feasible, False otherwise.
        """
        return (
            doctor.available
            and doctor.specialty == patient.specialty
            and resource.available
            and resource.resource_type == patient.resource_type
        )
