class CreateComplaintRequest:
    def __init__(self,title, description, category_id):
        self.title = title
        self.description = description
        self.category_id = category_id