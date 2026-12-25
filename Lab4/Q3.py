"""Task 3: Recursive function to flatten a nested list."""

# pylint: disable=invalid-name

from typing import Any, List


def flatten_list(nested_list: List[Any]) -> List[Any]:
    """Recursively flatten a deeply nested list into a single flat list.

    :param nested_list: A list containing elements or sublists.
    :return: A flat list containing all non-list elements.
    """
    flat: List[Any] = []
    for item in nested_list:
        if isinstance(item, list):
            flat.extend(flatten_list(item))
        else:
            flat.append(item)
    return flat


if __name__ == "__main__":
    example_list: List[Any] = [1, [2, [3, 4], 5]]
    result: List[Any] = flatten_list(example_list)
    print(f"Nested:    {example_list}")
    print(f"Flattened: {result}")
