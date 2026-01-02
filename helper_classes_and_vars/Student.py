import requests
class Student:
    """
    Classe usada para armazenar os dados do estudante.
    """
    def __init__(self):
        self.id = ""
        self.token = {"Authorization": f"Bearer ..."}
        self._r_token = {"Authorization": f"Bearer ..."}
                            
        self.name = "none"
        self.user_name = ""

        self.score = 0
        self.level = ""
        self.achivmments = []
        self.answered_questions_index = 0
        self.successes_in_row = 0
        self.wrong_answers = 0
    
    def set_vars(self, id: int, token: str, r_token: str, user_name: str)-> None:
        self.id = id
        self.token["Authorization"] = token
        self.user_name = user_name
        self._r_token["Authorization"] = r_token
    
    def set_gamefication_vars(self,score,level,achivments):
        self.score = score
        self.level = level
        temp = []
        for x in range(0, len(achivments)):
            temp.append(achivments[x][1])
        self.achivmments = temp

    def set_answered_questions_index(self, new_answered_questions: int)-> None:
        self.answered_questions_index = new_answered_questions

    def update_answered_questions_index(self, new_answered_questions: int)-> None:
        self.answered_questions_index = self.answered_questions_index + new_answered_questions

    def refresh_token(self)-> bool:
        new_token_request = requests.post("https://ontosearch.azurewebsites.net/v1/oauth/refresh",headers=self._r_token)
        new_token_request_J = new_token_request.json()

        if new_token_request.status_code == 200:
            self._r_token["Authorization"] = new_token_request_J['data']['refresh_token']
            self.token["Authorization"] =  f"Bearer {new_token_request_J['data']['access_token']}"
            return True
        else:
            return False
    
    def set_vars_default(self):
        self.id = ""
        self.name = "none"
        self.user_name = ""

        self.score = 0
        self.level = ""
        self.achivmments = []
        self.answered_questions_index = 0
        self.successes_in_row = 0
        self.wrong_answers = 0