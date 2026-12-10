class QueueNode:
    def __init__(self, description, category, amount, due_date=None):
        self.description = description
        self.category = category
        self.amount = float(amount)
        self.due_date = due_date
        self.next = None


class BillQueue:
    """FIFO queue for recurring bills."""

    def __init__(self):
        self.front = None
        self.rear = None

    def enqueue(self, description, category, amount, due_date=None):
        new_node = QueueNode(description, category, amount, due_date)
        if not self.rear:
            self.front = self.rear = new_node
            return
        self.rear.next = new_node
        self.rear = new_node

    def dequeue(self):
        if not self.front:
            return None
        current = self.front
        self.front = self.front.next
        if not self.front:
            self.rear = None
        return current

    def to_list(self):
        bills = []
        current = self.front
        while current:
            bills.append({
                "description": current.description,
                "category": current.category,
                "amount": current.amount,
                "due_date": current.due_date,
            })
            current = current.next
        return bills