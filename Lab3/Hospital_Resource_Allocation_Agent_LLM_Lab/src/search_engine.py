"""Module implementing search algorithms like UCS and A* for the agent."""

# pylint: disable=too-few-public-methods

from dataclasses import dataclass
from heapq import heappop, heappush
from typing import Any, Callable, List, Optional, Tuple


@dataclass
class SearchResult:
    """Represents the outcome of a search algorithm execution."""

    state: Optional[Any]
    cost: float
    nodes_explored: int


class SearchEngine:
    """Engine providing search algorithms such as UCS and A*."""

    def ucs(
        self,
        start: Any,
        goal_test: Callable[[Any], bool],
        successors: Callable[[Any], List[Tuple[Any, float]]],
    ) -> SearchResult:
        """Perform Uniform Cost Search (UCS)

        to find the optimal path.

        :param start: Starting state.
        :param goal_test: Function to check if goal.
        :param successors: Function to get successors.
        :return: SearchResult with state, cost,
                 and nodes explored.
        """
        queue = [(0.0, 0, start)]
        best = {str(start): 0.0}
        nodes_count = 0

        while queue:
            cost, _, state = heappop(queue)
            nodes_count += 1

            if goal_test(state):
                return SearchResult(state, cost, nodes_count)

            for nxt, step in successors(state):
                new_cost = cost + step
                key = str(nxt)
                if new_cost < best.get(key, float("inf")):
                    best[key] = new_cost
                    heappush(queue, (new_cost, nodes_count, nxt))

        return SearchResult(None, float("inf"), nodes_count)

    def a_star(
        self,
        start: Any,
        goal_test: Callable[[Any], bool],
        successors: Callable[[Any], List[Tuple[Any, float]]],
        heuristic: Callable[[Any], float],
    ) -> SearchResult:
        """Perform A* search to find the optimal

        path using a heuristic.

        :param start: Starting state.
        :param goal_test: Function to check if goal.
        :param successors: Function to get successors.
        :param heuristic: Heuristic function.
        :return: SearchResult with state, cost,
                 and nodes explored.
        """
        queue = [(heuristic(start), 0.0, 0, start)]
        best = {str(start): 0.0}
        nodes_count = 0

        while queue:
            _, cost, _, state = heappop(queue)
            nodes_count += 1

            if goal_test(state):
                return SearchResult(state, cost, nodes_count)

            for nxt, step in successors(state):
                new_cost = cost + step
                key = str(nxt)
                if new_cost < best.get(key, float("inf")):
                    best[key] = new_cost
                    heappush(
                        queue,
                        (
                            new_cost + heuristic(nxt),
                            new_cost,
                            nodes_count,
                            nxt,
                        ),
                    )

        return SearchResult(None, float("inf"), nodes_count)
