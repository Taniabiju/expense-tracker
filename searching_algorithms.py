
# searching_algorithms.py

transactions = [
    {"id": 101, "description": "Groceries", "amount": 1200},
    {"id": 102, "description": "Bus Pass", "amount": 800},
    {"id": 103, "description": "Electricity", "amount": 1500},
    {"id": 104, "description": "Lunch", "amount": 250},
]


def linear_search(records, description):
    for record in records:
        if record["description"].lower() == description.lower():
            return record

    return None


def binary_search(records, target_id):
    # Binary search requires records sorted by ID.
    ordered = sorted(records, key=lambda record: record["id"])

    low = 0
    high = len(ordered) - 1

    while low <= high:
        middle = (low + high) // 2

        if ordered[middle]["id"] == target_id:
            return ordered[middle]

        elif ordered[middle]["id"] < target_id:
            low = middle + 1

        else:
            high = middle - 1

    return None


if __name__ == "__main__":
    print("Linear search:")
    print(linear_search(transactions, "Groceries"))

    print("\nBinary search:")
    print(binary_search(transactions, 103))
