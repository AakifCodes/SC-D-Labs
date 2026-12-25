"""Task 2: Student marks processing using map, filter, and reduce."""

# pylint: disable=invalid-name

from functools import reduce
from typing import List

if __name__ == "__main__":
    # 1. Generate a list of 10 student marks
    marks: List[float] = [
        42.0, 58.5, 76.0, 39.0, 85.5,
        62.0, 48.0, 91.0, 67.5, 55.0
    ]
    print(f"Original Marks: {marks}")

    # 2. Use map() to curve grades by +5%
    curved_marks: List[float] = list(
        map(lambda x: round(x * 1.05, 2), marks)
    )
    print(f"Curved Marks (+5%): {curved_marks}")

    # 3. Use filter() to extract passing marks (>= 50)
    passing_marks: List[float] = list(
        filter(lambda x: x >= 50.0, curved_marks)
    )
    print(f"Passing Marks (>= 50): {passing_marks}")

    # 4. Use reduce() to compute the average mark
    if passing_marks:
        total_sum = reduce(lambda a, b: a + b, passing_marks)
        average_mark = round(total_sum / len(passing_marks), 2)
        print(f"Average Mark: {average_mark}")
    else:
        print("No passing marks available to compute average.")
