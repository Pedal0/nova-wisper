class _Tree:
    """The ttk.Treeview calls MeetingManager makes; rows in display order, for the Rune window."""
    def __init__(self):
        self.rows, self.selected, self.version = {}, (), 0

    def get_children(self):
        return tuple(self.rows)

    def exists(self, iid):
        return iid in self.rows

    def item(self, iid, option=None, values=None):
        if values is None:
            return self.rows[iid] if option == "values" else {"values": self.rows[iid]}
        self.rows[iid] = tuple(values)
        self.version += 1

    def insert(self, parent, index, iid, values):
        self.rows[iid] = tuple(values)
        self.move(iid, parent, index)
        self.version += 1
        return iid

    def move(self, iid, parent, index):
        order = [key for key in self.rows if key != iid]
        order.insert(len(order) if index == "end" else index, iid)
        if list(self.rows) != order:
            self.rows = {key: self.rows[key] for key in order}
            self.version += 1

    def delete(self, *iids):
        for iid in iids:
            self.rows.pop(iid, None)
        self.selected = tuple(iid for iid in self.selected if iid in self.rows)
        self.version += 1

    def selection(self):
        return self.selected

    def selection_set(self, iid):
        self.selected = (iid,) if iid in self.rows else ()
