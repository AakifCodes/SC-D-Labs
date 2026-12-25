"""Module for the Hospital Resource Allocation Agent."""

# pylint: disable=too-few-public-methods

from typing import List
from constraint_engine import ConstraintEngine
from models import Allocation, Doctor, Patient, Resource
from priority_service import PriorityService


class AllocationAgent:
    """Agent responsible for allocating doctors and resources to patients."""

    def __init__(self) -> None:
        """Initialize the priority service and constraint engine."""
        self.priority_service = PriorityService()
        self.constraints = ConstraintEngine()

    def recommend(
        self,
        patients: List[Patient],
        doctors: List[Doctor],
        resources: List[Resource],
        algorithm: str = "Priority",
    ) -> List[Allocation]:
        """Generate allocation recommendations for patients.

        :param patients: List of patients needing allocation.
        :param doctors: List of available doctors.
        :param resources: List of hospital resources.
        :param algorithm: Allocation algorithm to use.
        :return: A list of Allocation results.
        """
        allocations: List[Allocation] = []
        for patient in self.priority_service.rank(patients):
            eligible_docs = self.constraints.eligible_doctors(
                patient, doctors
            )
            eligible_res = self.constraints.eligible_resources(
                patient, resources
            )

            if not eligible_docs or not eligible_res:
                allocations.append(
                    Allocation(
                        patient.patient_id,
                        None,
                        None,
                        algorithm,
                        float("inf"),
                        "Waiting",
                    )
                )
                continue

            best_doctor = min(
                eligible_docs, key=lambda doc: doc.current_workload
            )
            best_resource = eligible_res[0]

            cost = round(
                best_doctor.current_workload
                + max(0.0, 10.0 - patient.priority_score / 10.0),
                2,
            )

            allocations.append(
                Allocation(
                    patient.patient_id,
                    best_doctor.doctor_id,
                    best_resource.resource_id,
                    algorithm,
                    cost,
                    "Recommended",
                )
            )

            best_resource.available = False
            best_doctor.current_workload += 1

        return allocations
