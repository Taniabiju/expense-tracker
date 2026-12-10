class ExpenseNode:
    """Node containing one income or expense record."""

    def __init__(self, item_id, description, category, item_type, amount, date_str):
        self.id = item_id
        self.description = description
        self.category = category
        self.type = item_type
        self.amount = float(amount)
        self.date = date_str
        self.next = None


class BudgetLinkedList:
    """Linked list for transaction records."""

    def __init__(self):
        self.head = None

    def insert(self, item_id, description, category, item_type, amount, date_str):
        new_node = ExpenseNode(item_id, description, category, item_type, amount, date_str)
        new_node.next = self.head
        self.head = new_node
        return new_node

    def delete(self, item_id):
        current = self.head
        previous = None
        while current and current.id != item_id:
            previous = current
            current = current.next

        if not current:
            return False

        if previous is None:
            self.head = current.next
        else:
            previous.next = current.next
        return True

    def find(self, item_id):
        current = self.head
        while current:
            if current.id == item_id:
                return current
            current = current.next
        return None

    def restore(self, node):
        if node is None or self.find(node.id) is not None:
            return False
        node.next = self.head
        self.head = node
        return True

    def to_list(self):
        records = []
        current = self.head
        while current:
            records.append({
                "id": current.id,
                "description": current.description,
                "category": current.category,
                "type": current.type,
                "amount": current.amount,
                "date": current.date
            })
            current = current.next
        return records