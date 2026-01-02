class User:
    def __init__(
        self,
        user_id: str = None,
        answers_ils: [] = [],
        current_question: int = 0
    ):
        self.user_id = user_id
        self.answers_ils = answers_ils
        self.current_question = current_question


