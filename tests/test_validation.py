
import unittest


def validate_solution(p, x, costs, extra_costs, budget, max_movs):
    """Check the feasibility of a proposed MinPol solution."""
    n = sum(p)
    m = len(p)

    if n <= 0 or len(x) != m or any(len(row) != m for row in x):
        return False

    if any(value < 0 or int(value) != value for row in x for value in row):
        return False

    if any(sum(x[i]) > p[i] for i in range(m)):
        return False

    final = [
        p[j] - sum(x[j]) + sum(x[i][j] for i in range(m))
        for j in range(m)
    ]

    if any(value < 0 for value in final) or sum(final) != n:
        return False

    total_cost = sum(
        x[i][j] * (
            costs[i][j] * (1 + p[i] / n)
            + (extra_costs[j] if p[j] == 0 else 0)
        )
        for i in range(m) for j in range(m) if i != j
    )

    total_movs = sum(
        abs(j - i) * x[i][j]
        for i in range(m) for j in range(m) if i != j
    )

    return total_cost <= budget + 1e-7 and total_movs <= max_movs


class TestMinPolValidation(unittest.TestCase):

    def setUp(self):
        self.p = [3, 2, 0]
        self.costs = [
            [0, 1, 1],
            [1, 0, 1],
            [1, 1, 0],
        ]
        self.extra_costs = [0, 0, 2]

    def test_valid_solution(self):
        x = [[0, 1, 0], [0, 0, 0], [0, 0, 0]]
        self.assertTrue(
            validate_solution(
                self.p, x, self.costs, self.extra_costs, 3, 2
            )
        )

    def test_exceeds_budget(self):
        x = [[0, 0, 1], [0, 0, 0], [0, 0, 0]]
        self.assertFalse(
            validate_solution(
                self.p, x, self.costs, self.extra_costs, 2, 5
            )
        )

    def test_exceeds_movement_limit(self):
        x = [[0, 0, 1], [0, 0, 0], [0, 0, 0]]
        self.assertFalse(
            validate_solution(
                self.p, x, self.costs, self.extra_costs, 10, 1
            )
        )

    def test_moves_more_people_than_available(self):
        x = [[0, 4, 0], [0, 0, 0], [0, 0, 0]]
        self.assertFalse(
            validate_solution(
                self.p, x, self.costs, self.extra_costs, 20, 10
            )
        )


    def test_extra_cost_for_empty_destination(self):
        """An initially empty destination must include its extra cost."""
        x = [
            [0, 0, 1],
            [0, 0, 0],
            [0, 0, 0],
        ]

        # Base cost: 1 * (1 + 3/5) = 1.6
        # Extra cost for destination 3: 2
        # Total cost: 3.6

        self.assertFalse(
            validate_solution(
                self.p, x, self.costs,
                self.extra_costs, 3, 5
            )
        )

        self.assertTrue(
            validate_solution(
                self.p, x, self.costs,
                self.extra_costs, 4, 5
            )
        )


if __name__ == "__main__":
    unittest.main()
