
import math
from collections import deque


def get_field(record, *names, default=None):
    """Read a field from a dictionary or an object."""
    for name in names:
        if isinstance(record, dict) and name in record:
            return record[name]
        if hasattr(record, name):
            return getattr(record, name)
    return default


def linear_search(records, keyword):
    """Find transactions whose description or category contains the keyword."""
    keyword = str(keyword).strip().lower()
    if not keyword:
        return []

    return [
        record for record in records
        if keyword in str(
            get_field(record, "description", "name", default="")
        ).lower()
        or keyword in str(get_field(record, "category", default="")).lower()
    ]


def binary_search_by_id(records, target_id):
    """Binary search by transaction ID."""
    try:
        target_id = int(target_id)
    except (TypeError, ValueError):
        return None

    ordered = sorted(
        records,
        key=lambda r: int(get_field(r, "id", "transaction_id", default=0))
    )

    low, high = 0, len(ordered) - 1

    while low <= high:
        mid = (low + high) // 2
        current_id = int(
            get_field(ordered[mid], "id", "transaction_id", default=0)
        )

        if current_id == target_id:
            return ordered[mid]
        if current_id < target_id:
            low = mid + 1
        else:
            high = mid - 1

    return None


def insertion_sort_by_amount(records):
    """Sort transactions by amount in ascending order."""
    result = list(records)

    for i in range(1, len(result)):
        current = result[i]
        current_amount = float(
            get_field(current, "amount", default=0) or 0
        )
        j = i - 1

        while j >= 0 and float(
            get_field(result[j], "amount", default=0) or 0
        ) > current_amount:
            result[j + 1] = result[j]
            j -= 1

        result[j + 1] = current

    return result


class TreeNode:
    def __init__(self, value):
        self.value = value
        self.records = []
        self.left = None
        self.right = None


class BinaryTree:
    def __init__(self):
        self.root = None
        self._open_nodes = deque()

    def insert(self, value):
        node = TreeNode(value)
        if self.root is None:
            self.root = node
            self._open_nodes.append(node)
            return node

        parent = self._open_nodes[0]
        if parent.left is None:
            parent.left = node
        else:
            parent.right = node
            self._open_nodes.popleft()
        self._open_nodes.append(node)
        return node

    def traversals(self):
        result = {"preorder": [], "inorder": [], "postorder": []}

        def traverse(node):
            if node is None:
                return
            result["preorder"].append(node.value)
            traverse(node.left)
            result["inorder"].append(node.value)
            traverse(node.right)
            result["postorder"].append(node.value)

        traverse(self.root)
        return result


def tree_traversals(values):
    """Build a binary tree and return preorder, inorder, and postorder."""
    tree = BinaryTree()
    for value in values:
        tree.insert(value)
    return tree.traversals()


class BinarySearchTree:
    def __init__(self):
        self.root = None

    def insert(self, value, record=None):
        if self.root is None:
            self.root = TreeNode(value)
            if record is not None:
                self.root.records.append(record)
            return

        current = self.root
        while True:
            if value < current.value:
                if current.left is None:
                    current.left = TreeNode(value)
                    if record is not None:
                        current.left.records.append(record)
                    return
                current = current.left
            elif value == current.value and record is not None:
                current.records.append(record)
                return
            else:
                if current.right is None:
                    current.right = TreeNode(value)
                    if record is not None:
                        current.right.records.append(record)
                    return
                current = current.right

    def search(self, value):
        """Return the matching node, including all records with that key."""
        current = self.root
        while current is not None:
            if value == current.value:
                return current
            current = current.left if value < current.value else current.right
        return None

    def inorder(self):
        values = []

        def visit(node):
            if node is None:
                return
            visit(node.left)
            values.extend([node.value] * (len(node.records) if node.records else 1))
            visit(node.right)

        visit(self.root)
        return values


class Graph:
    def __init__(self):
        self.adjacency = {}

    def add_edge(self, first, second):
        self.adjacency.setdefault(first, [])
        self.adjacency.setdefault(second, [])
        if second not in self.adjacency[first]:
            self.adjacency[first].append(second)
        if first not in self.adjacency[second]:
            self.adjacency[second].append(first)

    def bfs(self, start):
        if start not in self.adjacency:
            return []

        visited = {start}
        queue = deque([start])
        order = []

        while queue:
            node = queue.popleft()
            order.append(node)

            for neighbour in self.adjacency[node]:
                if neighbour not in visited:
                    visited.add(neighbour)
                    queue.append(neighbour)

        return order


def build_category_graph(records):
    """Connect categories that occur in consecutive transactions."""
    graph = Graph()
    categories = [
        str(get_field(r, "category", default="Uncategorized") or "Uncategorized")
        for r in records
    ]

    for category in categories:
        graph.adjacency.setdefault(category, [])

    for i in range(len(categories) - 1):
        if categories[i] != categories[i + 1]:
            graph.add_edge(categories[i], categories[i + 1])

    return graph


def _validated_number(value, field_name):
    if isinstance(value, bool):
        raise ValueError(f"{field_name} must be a number.")

    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{field_name} must be a number.") from error

    if not math.isfinite(number):
        raise ValueError(f"{field_name} must be a finite number.")
    return number


def calculate_savings_goal(monthly_budget, monthly_goal):
    """Summarize how much of a monthly budget can be set aside for a goal."""
    budget = _validated_number(monthly_budget, "Monthly budget")
    goal = _validated_number(monthly_goal, "Monthly savings goal")
    if budget < 0:
        raise ValueError("Monthly budget cannot be negative.")
    if goal < 0:
        raise ValueError("Monthly savings goal cannot be negative.")

    budget = round(budget, 2)
    goal = round(goal, 2)
    allocated = min(budget, goal)
    return {
        "monthly_budget": budget,
        "target_savings": goal,
        "allocated_toward_goal": allocated,
        "category_budget": round(max(0, budget - allocated), 2),
        "remaining_budget": round(max(0, budget - allocated), 2),
        "progress_percent": round(min(100, allocated / goal * 100), 2) if goal else 0,
    }


def greedy_budget_allocation(category_limits, total_budget):
    """Allocate a budget by essential status, then priority, preserving input order.

    This deterministic greedy rule is suitable for quick budget planning because
    the categories are ordered by importance before funds are distributed.
    It does not guarantee the globally best outcome under relationships or
    category substitutions, but it is fast and transparent.
    """
    if not isinstance(category_limits, dict) or not category_limits:
        raise ValueError("At least one category limit is required.")

    budget = _validated_number(total_budget, "Budget")
    if budget < 0:
        raise ValueError("Budget cannot be negative.")

    priority_rank = {
        "essential": 0,
        "high": 1,
        "medium": 2,
        "low": 3,
        "optional": 4,
    }
    ordered = []

    for position, (category, details) in enumerate(category_limits.items()):
        name = str(category).strip()
        if not name:
            raise ValueError("Category names cannot be empty.")

        if isinstance(details, dict):
            limit_value = details.get("limit")
            priority = str(details.get("priority", "optional")).strip().lower()
        else:
            limit_value = details
            priority = "optional"

        if priority not in priority_rank:
            raise ValueError(
                f"Invalid priority for {name}. Use essential, high, medium, low, or optional."
            )

        limit = _validated_number(limit_value, f"Limit for {name}")
        if limit <= 0:
            raise ValueError(f"Limit for {name} must be greater than zero.")

        ordered.append((priority_rank[priority], position, name, limit))

    remaining = round(budget, 2)
    allocation = {}
    details = []

    for rank, _position, name, limit in sorted(ordered):
        amount = round(min(limit, remaining), 2)
        allocation[name] = amount
        details.append({
            "category": name,
            "priority": next(
                key for key, value in priority_rank.items() if value == rank
            ),
            "requested": round(limit, 2),
            "allocated": amount,
        })
        remaining = round(remaining - amount, 2)

    total_allocated = round(sum(allocation.values()), 2)
    return {
        "allocation": allocation,
        "allocations": details,
        "total_allocated": total_allocated,
        "remaining_budget": round(remaining, 2),
    }


def maximum_savings(savings_options, budget):
    """Solve a 0/1 knapsack of saving opportunities for a monetary budget.

    Costs are converted to cents and benefits are tracked as decimal values.
    Time complexity is O(n * budget), where n is the opportunity count and
    budget is expressed in cents. The reconstruction table uses O(n * budget)
    space.
    """
    if not isinstance(savings_options, (list, tuple)):
        raise ValueError("Savings opportunities must be a list.")
    if not savings_options:
        raise ValueError("At least one savings opportunity is required.")

    capacity = _validated_number(budget, "Budget")
    if capacity < 0:
        raise ValueError("Budget cannot be negative.")

    opportunities = []
    for index, option in enumerate(savings_options):
        if not isinstance(option, (dict, list, tuple)):
            raise ValueError(f"Opportunity {index + 1} is malformed.")

        if isinstance(option, dict):
            name = str(option.get("name", f"Opportunity {index + 1}")).strip()
            cost_value = option.get("cost")
            benefit_value = option.get("benefit", option.get("value"))
        else:
            if len(option) != 3:
                raise ValueError(
                    f"Opportunity {index + 1} must contain name, cost, and benefit."
                )
            name, cost_value, benefit_value = option

        name = name or f"Opportunity {index + 1}"
        cost = _validated_number(cost_value, f"Cost for {name}")
        benefit = _validated_number(benefit_value, f"Benefit for {name}")
        if cost <= 0:
            raise ValueError(f"Cost for {name} must be greater than zero.")
        if benefit < 0:
            raise ValueError(f"Benefit for {name} cannot be negative.")

        cost_cents = int(round(cost * 100))
        if cost_cents <= 0:
            raise ValueError(f"Cost for {name} must be at least 0.01.")
        opportunities.append((name, cost, cost_cents, benefit))

    capacity_cents = int(round(capacity * 100))
    # dp[c] is the greatest benefit obtainable with c cents of capacity.
    dp = [0.0] * (capacity_cents + 1)
    keep = [[False] * (capacity_cents + 1) for _ in opportunities]

    for row, (_name, _cost, cost_cents, benefit) in enumerate(opportunities):
        previous = dp[:]
        for cents in range(cost_cents, capacity_cents + 1):
            candidate = previous[cents - cost_cents] + benefit
            if candidate > dp[cents] + 1e-9:
                dp[cents] = candidate
                keep[row][cents] = True

    selected = []
    cents = capacity_cents
    for row in range(len(opportunities) - 1, -1, -1):
        if keep[row][cents]:
            name, cost, cost_cents, benefit = opportunities[row]
            selected.append({
                "name": name,
                "cost": round(cost, 2),
                "benefit": round(benefit, 2),
            })
            cents -= cost_cents

    selected.reverse()
    total_cost = round(sum(item["cost"] for item in selected), 2)
    total_benefit = round(sum(item["benefit"] for item in selected), 2)
    return {
        "selected": selected,
        "total_cost": total_cost,
        "total_benefit": total_benefit,
        "unused_budget": round(capacity - total_cost, 2),
        "maximum_benefit": round(dp[capacity_cents], 2),
    }


def find_expense_combination(records, target):
    """Find an exact combination of distinct positive expense transactions."""
    if not isinstance(records, (list, tuple)):
        raise ValueError("Transactions must be provided as a list.")

    requested = _validated_number(target, "Target")
    if requested <= 0:
        raise ValueError("Target must be greater than zero.")

    target_cents = int(round(requested * 100))
    if target_cents <= 0:
        raise ValueError("Target must be at least 0.01.")

    candidates = []
    for record in records:
        if str(get_field(record, "type", default="")).strip().lower() != "expense":
            continue
        try:
            amount = _validated_number(
                get_field(record, "amount", default=None), "Transaction amount"
            )
        except ValueError:
            continue
        if amount <= 0:
            continue
        amount_cents = int(round(amount * 100))
        if amount_cents <= 0 or amount_cents > target_cents:
            continue

        candidates.append((record, amount, amount_cents))

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[2], reverse=True)
    remaining_totals = [0] * (len(candidates) + 1)
    for index in range(len(candidates) - 1, -1, -1):
        remaining_totals[index] = remaining_totals[index + 1] + candidates[index][2]

    selected_indexes = []
    failed_states = set()

    def backtrack(index, remaining):
        if remaining == 0:
            return True
        if index >= len(candidates) or remaining < 0:
            return False
        if remaining_totals[index] < remaining:
            return False

        state = (index, remaining)
        if state in failed_states:
            return False

        amount_cents = candidates[index][2]
        selected_indexes.append(index)
        if amount_cents <= remaining and backtrack(index + 1, remaining - amount_cents):
            return True
        selected_indexes.pop()

        if backtrack(index + 1, remaining):
            return True

        failed_states.add(state)
        return False

    if not backtrack(0, target_cents):
        return None

    combination = []
    for included_index in selected_indexes:
        record, amount, _amount_cents = candidates[included_index]
        combination.append({
            "id": get_field(record, "id", "transaction_id"),
            "description": str(
                get_field(record, "description", "name", default="Expense")
            ),
            "amount": round(amount, 2),
        })

    return {
        "transactions": combination,
        "matched_amount": round(sum(item["amount"] for item in combination), 2),
    }
