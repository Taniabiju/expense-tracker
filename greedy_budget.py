
# greedy_budget.py

from expensetracker.algorithm_tools import greedy_budget_allocation


if __name__ == "__main__":
    categories = {
        "Entertainment": {"limit": 800, "priority": "optional"},
        "Food": {"limit": 2000, "priority": "essential"},
        "Transport": {"limit": 1500, "priority": "essential"},
    }

    result = greedy_budget_allocation(categories, 4000)

    print("Budget allocation:")
    for item in result["allocations"]:
        print(f"{item['category']} [{item['priority']}]: {item['allocated']}")
    print("Total allocated:", result["total_allocated"])
    print("Remaining budget:", result["remaining_budget"])
