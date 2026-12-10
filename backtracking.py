
# backtracking.py

from expensetracker.algorithm_tools import find_expense_combination


if __name__ == "__main__":
    expenses = [
        {"id": 1, "description": "Electricity", "type": "expense", "amount": 500},
        {"id": 2, "description": "Groceries", "type": "expense", "amount": 700},
        {"id": 3, "description": "Transport", "type": "expense", "amount": 800},
        {"id": 4, "description": "Salary", "type": "income", "amount": 1200},
        {"id": 5, "description": "Gym", "type": "expense", "amount": 300},
    ]

    combination = find_expense_combination(expenses, 1500)

    if combination is not None:
        print("Matching expenses:")
        for item in combination["transactions"]:
            print(f"#{item['id']} {item['description']}: {item['amount']}")
        print("Total:", combination["matched_amount"])
    else:
        print("No exact combination found.")
