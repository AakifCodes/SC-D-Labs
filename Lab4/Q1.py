"""Task 1: Higher-order function implementation and testing."""

# pylint: disable=invalid-name

from typing import Callable, List, Sequence, Union

Number = Union[int, float]


def process_list(
    func: Callable[[Number], Number],
    data: Sequence[Number],
) -> List[Number]:
    """Apply a given function to each element of a list.

    :param func: Function to apply to each element.
    :param data: List of numbers to process.
    :return: A new list with the function applied to each element.
    """
    return [func(item) for item in data]


def square(x: Number) -> Number:
    """Return the square of a number."""
    return x ** 2


def cube(x: Number) -> Number:
    """Return the cube of a number."""
    return x ** 3


def double(x: Number) -> Number:
    """Return double the number."""
    return x * 2


if __name__ == "__main__":
    numbers: List[int] = [1, 2, 3, 4, 5]
    print(f"Original: {numbers}")
    print(f"Squared:  {process_list(square, numbers)}")
    print(f"Cubed:    {process_list(cube, numbers)}")
    print(f"Doubled:  {process_list(double, numbers)}")
