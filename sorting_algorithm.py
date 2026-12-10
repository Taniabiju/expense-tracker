
# sorting_algorithm.py

transactions = [
    {"description": "Groceries", "amount": 1200},
    {"description": "Bus Pass", "amount": 800},
    {"description": "Electricity", "amount": 1500},
    {"description": "Lunch", "amount": 250},
]


def insertion_sort(records):
    # Copy the records so the original list remains unchanged.
    result = [record.copy() for record in records]

    for i in range(1, len(result)):
        current = result[i]
        j = i - 1

        while j >= 0 and result[j]["amount"] > current["amount"]:
            result[j + 1] = result[j]
            j -= 1

        result[j + 1] = current

    return result


if __name__ == "__main__":
    sorted_transactions = insertion_sort(transactions)

    print("Transactions sorted by amount:")

    for transaction in sorted_transactions:
        print(
            transaction["description"],
            transaction["amount"]
        )
