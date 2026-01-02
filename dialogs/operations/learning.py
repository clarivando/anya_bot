from html import entities
from http import client
from botbuilder.core import TurnContext,ActivityHandler,ConversationState,MessageFactory, RecognizerResult, CardFactory
from botbuilder.dialogs import DialogSet,WaterfallDialog,WaterfallStepContext, ComponentDialog, DialogTurnResult
from botbuilder.dialogs.prompts import TextPrompt,NumberPrompt, ChoicePrompt,PromptOptions
from botbuilder.dialogs.choices import Choice
from botbuilder.ai.luis import LuisApplication,LuisPredictionOptions,LuisRecognizer


import requests
import random
from helper_classes_and_vars.Student import Student
from helper_classes_and_vars.Gamefication import Gamefication

class Learning(ComponentDialog):
    """
    Reponsável pelos diálogos relacionado ao aprendizado. Tirar dúvidas, aprender novo coneito e perguntas para praticar.
    """
    def __init__(self, dialog_id: str = None, student: Student = None):
        super(Learning, self).__init__(dialog_id or Learning.__name__)

        self.repeat_time_entity = False
        self.is_doubt = False
        self.repetitions_take_entity = 0

        self.utterance = ""

        self.awnser = ''
        self.ammout_of_questions = 0
        self.counter = 0
        self.rate = 0
        self.questions = []
        self.id_questions = []
        self.questions_difficulty = []
        self.right_answers = []
        self.awnsers = []
        self.correct_awnsers_ids = []
        self.questions_ids = []
        self.questions_hints = []
        self.score_added = 0
        self.got_hint = False

        self.oas_ids = []
        self.index = 0
        self.loop_rating = False


        #Variável para ter acesso ao dados do estudante
        self.student = student

        self.hits_row_text = []
        
        #Para reconhecer as intents
        self.LuisReg: LuisRecognizer

        #Diálogos usados nessa classe
        self.pratice = WaterfallDialog("pratice", [self.pratice_one, self.pratice_two, self.pratice_three, self.pratice_four,self.pratice_five,self.end_pratice])
        #self.doubt = WaterfallDialog("doubt", [])
        self.oa_recommendation = WaterfallDialog("oa_recommendation", [
            self.oa_recommendation_detect_entity, self.take_oa_evaluation_one, self.take_oa_evaluation_two, self.take_oa_evaluation_three, self.take_oa_evaluation_Four
            , self.take_oa_evaluation_Five,self.end_oa_recommedation])

        self.add_dialog(TextPrompt(TextPrompt.__name__))
        self.add_dialog(ChoicePrompt(ChoicePrompt.__name__))
        self.add_dialog(self.pratice)
        self.add_dialog(self.oa_recommendation)

    #Pergunta a quantidade de questões
    async def pratice_one(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        if self.counter > 0:
            return await step_context.next(None)
        luis_result = await self.LuisReg.recognize(step_context._turn_context)
        keys = list(luis_result.entities.keys())
        if keys.__len__() > 1:
            if keys[1] == "ObjetoDeDuvida":
                await step_context._turn_context.send_activity(f"Não é possível praticar sobre um tópico específico no momento")
        list_of_choice = [Choice("1"),Choice("2"),Choice("3"),Choice("4"), Choice("5")]
        return await step_context.prompt((ChoicePrompt.__name__),
        PromptOptions(prompt=MessageFactory.text("Selecione quantas questões deseja responder"),choices=list_of_choice))
    
    #Pergunta a dificuldade das questões
    async def pratice_two(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        if self.counter > 0:
            return await step_context.next(None)
        self.ammout_of_questions = int(step_context.result.value)
        list_of_choice = [Choice("Fácil"),Choice("Média"),Choice("Difícil"), Choice("Qualquer dificuldade")]
        return await step_context.prompt((ChoicePrompt.__name__),
        PromptOptions(prompt=MessageFactory.text("Selecione a dificuldade das questões"),choices=list_of_choice))
    
    #Envia o link das questões
    async def pratice_three(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        if self.counter == 0:
            difficulty = step_context.result.value
            
            match difficulty:
                case "Fácil":
                    difficulty = "easy"
                case "Médio":
                    difficulty = "medium"
                case "Difícil":
                    difficulty = "difficult"
                case "Qualquer dificuldade":
                    difficulty = "any level"
            questions_request = requests.get(
                f"https://edulors.azurewebsites.net/v1/gamification/questions/true?id_student={self.student.id}&nr_questions={self.ammout_of_questions}&level={difficulty}",
                                            headers=self.student.token)
            questions_json = questions_request.json()

            if questions_request.status_code != 200:
                if questions_request.status_code == 401:
                    if not self.student.refresh_token():
                        await step_context._turn_context.send_activity("Tempo de acesso expirado, entre novamente na sua conta")
                        return await step_context.end_dialog()
                    else:
                        await step_context._turn_context.send_activity("Acesso renovado, tente chamar essa função novamente")
                await step_context._turn_context.send_activity(f"Erro {questions_request.status_code}")
                return await step_context.replace_dialog(WaterfallDialog.__name__)
        
            if int(questions_json["total"]) < self.ammout_of_questions:
                if int(questions_json["total"]) == 0:
                    await step_context._turn_context.send_activity("Sem questões disponíveis, tente com outra dificuldade")
                    return await step_context.replace_dialog(WaterfallDialog.__name__)
                await step_context._turn_context.send_activity(
                    f"Não há essa quantidade de questões disponível no momento, em vez de {self.ammout_of_questions} perguntas, serão realizadas apenas {questions_json['total']}")
                self.ammout_of_questions = int(questions_json["total"])
            for x in range(0, self.ammout_of_questions):
                self.id_questions.append(questions_json["data"]["questions"][x]["id_lo"])
                self.questions.append(questions_json["data"]["questions"][x]["unique_identifier"])
                self.right_answers.append(questions_json["data"]["questions"][x]["answer_key"])
                self.questions_difficulty.append(questions_json["data"]["questions"][x]["level"])
                if questions_json["data"]["questions"][x]["url_help"] == None:
                    self.questions_hints.append("None")
                else:
                    self.questions_hints.append(questions_json["data"]["questions"][x]["url_help"])

        #Pergunta a questão da vez
        await step_context._turn_context.send_activity("Veja o enunciado da questão no link abaixo, em seguida volte para responder a pergunta")
        await step_context._turn_context.send_activity(f"{self.questions[self.counter]}")
        list_of_choice = [Choice("A"),Choice("B"),Choice("C"),Choice("D")]

        if self.questions_hints[self.counter] != "None":
            list_of_choice.append(Choice("Dica"))

        return await step_context.prompt((ChoicePrompt.__name__),
        PromptOptions(prompt=MessageFactory.text("Selecione uma das opções:"),choices=list_of_choice))
    
    async def pratice_four(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        #Se o estudante não quer uma dica
        if step_context.result.value != "Dica":
            self.awnser = str(step_context.result.value).lower()
            return await step_context.next(None)
        else:
            self.got_hint = True
            await step_context._turn_context.send_activity("Aqui está a dica, leia ela e volte para responder a pergunta")
            await step_context._turn_context.send_activity(f"{self.questions_hints[self.counter]}")

            #Registrando que ele pediu uma dica
            register_awnser = requests.post(
                f"https://edulors.azurewebsites.net/v1/gamification/answers/{self.student.id}?id_los={self.oas_ids[self.counter]}&student_answers=help")

            list_of_choice = [Choice("A"),Choice("B"),Choice("C"),Choice("D")]
            return await step_context.prompt((ChoicePrompt.__name__),
            PromptOptions(prompt=MessageFactory.text("Selecione uma resposta por favor"),choices=list_of_choice))

    #Coleta as respostas
    async def pratice_five(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        if self.got_hint:
            self.awnser = str(step_context.result.value).lower()
        self.awnsers.append(self.awnser)
        add = 0
        dif = ""
        self.questions_ids.append("id_los=" + str(self.id_questions[self.counter]))
        #Se ele acertou
        if self.awnser == self.right_answers[self.counter]:
            match self.questions_difficulty[self.counter]:
                case "easy":
                    add += Gamefication.easy_pts
                    dif = "fácil"
                case "medium":
                    add += Gamefication.medium_pts
                    dif = "média"
                case "difficult":
                    add += Gamefication.difficult_pts
                    dif = "difícil"
            self.student.successes_in_row += 1
            self.correct_awnsers_ids.append("id_los=" + str(self.id_questions[self.counter]))

            if self.got_hint:
                self.got_hint = False
                add *= Gamefication.debuff_hint
                await step_context._turn_context.send_activity(f"Sua pontuação sobre essa questão será reduzida em {(1 - Gamefication.debuff_hint) * 100}%")

        #Se ele errou
        else:
                self.student.wrong_answers += 1
                self.student.successes_in_row = 0

        #Aplicar o buff se necessário
        if self.student.successes_in_row > 3:
            add *= round(Gamefication.buff_multiplyer + ((Gamefication.buff_multiplyer -1) * (self.student.successes_in_row - 4)), 2)
            self.hits_row_text = [f"Uau, {self.student.successes_in_row} acertos em seguida!", f"Parabéns, {self.student.successes_in_row} acertos, um atrás do outro!",
                              f"Nice, {self.student.successes_in_row}, você manda bem!", f"{self.student.successes_in_row} acertos, você é incrível!"]
            await step_context._turn_context.send_activity(self.hits_row_text[random.randint(0, len(self.hits_row_text) - 1)])
        
        if add != 0:
            await step_context._turn_context.send_activity(f"Você acertou uma questão {dif}\n\n+{add} pontos pra você!")
        else:
            await step_context._turn_context.send_activity("Não foi dessa vez, na próxima você consegue!")

        self.score_added += add
        self.counter += 1
        if self.counter < self.ammout_of_questions:
            return await step_context.replace_dialog("pratice")
        return await step_context.next(None)
    
    async def end_pratice(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        ammont_w_a = len(self.correct_awnsers_ids) - len(self.id_questions)
        
        #Se ele errou apenas uma vez dar ponto
        if self.student.wrong_answers == 1:
            self.student.wrong_answers += 1
            self.score_added += Gamefication.wrong_pts
            await step_context._turn_context.send_activity(
                f"Você errou apenas uma questão, como incentivo te darei +{Gamefication.wrong_pts} ponto.\n\n Tenha mais atenção na próxima!")
        if ammont_w_a > 3:
            await step_context._turn_context.send_activity("Descanse um pouco, você terá um melhor desempenho se estiver descansado!")
        
        erro = 0
        msgs = Gamefication.update_score(self.student, self.score_added, erro)
        for x in msgs:
            await step_context._turn_context.send_activity(x)
        if erro == 1:
            return await step_context.replace_dialog(WaterfallDialog.__name__)
        
        if erro == 2:
            return await step_context.end_dialog()
       
       #Salvando as respostas
        i = 0
        for x in self.awnsers:
            self.awnsers[i] = f"&student_answers={x}"
            i += 1
        i = 0    
        for x in self.questions_ids:
            save_request = requests.post(f"https://edulors.azurewebsites.net/v1/gamification/answers/{self.student.id}?{x}{self.awnsers[i]}",
                                     headers=self.student.token)
            i += 1
            if save_request.status_code != 201:
                await step_context._turn_context.send_activity(f"{save_request.json()['msg']}, código de erro {save_request.status_code}")
                break


        if not(Gamefication.achivements[9][0] in self.student.achivmments) and self.student.successes_in_row >= 15:
            msgs = Gamefication.update_achivemment(self.student, 9, erro)
            for x in msgs:
                await step_context._turn_context.send_activity(x)
            
            if erro == 1:
                return await step_context.replace_dialog(WaterfallDialog.__name__)
            
            if erro == 2:
                return await step_context.end_dialog()
   
        elif not(Gamefication.achivements[8][0] in self.student.achivmments) and self.student.successes_in_row >= 10:
            msgs = Gamefication.update_achivemment(self.student, 8, erro)
            for x in msgs:
                await step_context._turn_context.send_activity(x)
            if erro == 1:
                return await step_context.replace_dialog(WaterfallDialog.__name__)
            
            if erro == 2:
                return await step_context.end_dialog()
        
        #Resetar todas as váriaveis
        self.set_vars_default()
        await step_context._turn_context.send_activity("Não se esqueça de praticar também fazendo as questões solicitadas pelo professor!")
        return await step_context.replace_dialog(WaterfallDialog.__name__)
    
    def set_vars_default(self):
        self.repeat_time_entity = False
        self.is_doubt = False
        self.got_hint = False
        self.repetitions_take_entity = 0
        self.ammout_of_questions = 0
        self.questions_ids = []
        self.awnsers = []
        self.counter = 0
        self.rate = 0
        self.questions = []
        self.id_questions = []
        self.questions_difficulty = []
        self.questions_hints = []
        self.right_answers = []
        self.correct_awnsers_ids = []
        self.score_added = 0
        self.oas_ids = []
        self.index = 0
        self.loop_rating = False

    #Recomenda um OA ao aluno
    async def oa_recommendation_detect_entity(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        if self.loop_rating:
            return await step_context.next(None)
        if self.repeat_time_entity == False:
            luis_result = step_context.options
        else:
            luis_result = await self.LuisReg.recognize(step_context._turn_context)
        keys = list(luis_result.entities.keys())

        json_student_log = {
            "id_student": self.student.id,
            "id_intent": 1,
            "entity": "None",
            "utterance": self.utterance
        }

        if self.is_doubt:
            json_student_log["id_intent"] = 2

        if keys.__len__() > 1:
            if keys[1] == "ObjetoDeDuvida":
                detected = luis_result.entities.get("ObjetoDeDuvida")[0][0]

                concpt_json = {
                    "concepts": [
                        detected
                    ]
                }
                json_student_log["entity"] = detected
                await step_context._turn_context.send_activity("Estou enviando-lhe recursos relacionados a isso")

                if self.is_doubt:
                    oa_request = requests.post(f"https://edulors.azurewebsites.net/v1/recommendation/{self.student.id}/hint", 
                                           headers=self.student.token, json=concpt_json)
                else:
                    oa_request = requests.post(f"https://edulors.azurewebsites.net/v1/recommendation/{self.student.id}/all", 
                                           headers=self.student.token, json=concpt_json)

                #request do student log
                request_student_log = requests.post("https://edulors.azurewebsites.net/v1/feedback/student_log", headers=self.student.token, json=json_student_log)
                
                if request_student_log.status_code != 201:
                    await step_context._turn_context.send_activity(request_student_log.json()["msg"])

                oa_json = oa_request.json()
                #Deu erro
                if oa_request.status_code != 200:
                    if oa_request.status_code == 401:
                        if not self.student.refresh_token():
                            await step_context._turn_context.send_activity("Tempo de acesso expirado, entre novamente na sua conta")
                            return await step_context.end_dialog()
                        else:
                            await step_context._turn_context.send_activity("Acesso renovado, tente chamar essa função novamente")

                    await step_context._turn_context.send_activity(f"{oa_json['msg']}\n\nCódigo de erro: {oa_request.status_code}")
                    return await step_context.replace_dialog(WaterfallDialog.__name__)
                
                oa_type_vec = ["best_solution", "second_solution", "video_solution"]
                for x in oa_type_vec:
                    if len(oa_json["data"][x]) > 0:
                        self.oas_ids.append(oa_json["data"][x][0]["id_lo"])
                        #Mostrando todos os OAs eniviados pela rota
                        await step_context._turn_context.send_activity(f"{oa_json['data'][x][0]['unique_identifier']}")

                self.repeat_time_entity = False
        #Não entendeu o que o estudante queria
        else:
            await step_context._turn_context.send_activity("Não entendi o que você quis dizer")
            self.repeat_time_entity = True

            #request do student log
            request_student_log = requests.post("https://edulors.azurewebsites.net/v1/feedback/student_log", headers=self.student.token, json=json_student_log)
            
            if request_student_log.status_code != 200 and  request_student_log.status_code != 201:
                await step_context._turn_context.send_activity(request_student_log.json()["msg"])

            return await step_context.prompt(TextPrompt.__name__, PromptOptions(prompt=MessageFactory.text("Tente dizer com mais clareza por favor")))

        return await step_context.next(None)
    
    async def take_oa_evaluation_one(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        #Repetindo pra quando não foi possível detectar uma entidade
        if self.repeat_time_entity == True:
            self.repetitions_take_entity += 1
            if self.repetitions_take_entity > 3:
                await step_context._turn_context.send_activity("Infelizmente não foi possível detectar o que foi dito!")
                return await step_context.replace_dialog(WaterfallDialog.__name__)
            return await step_context.replace_dialog("oa_recommendation")
        #Dando a pontuação por ter usado a função de aprender novo conceito/ tirar dúvida
        erro = 0
        msgs = Gamefication.update_score(self.student, Gamefication.oa_pts, erro)
        for x in msgs:
            await step_context._turn_context.send_activity(x)

        if erro == 1:
            return await step_context.replace_dialog(WaterfallDialog.__name__)
        
        if erro == 2:
            return await step_context.end_dialog()

        # if self.is_doubt:
        #     list_of_choice = [Choice("Sim"),Choice("Não")]
        #     return await step_context.prompt((ChoicePrompt.__name__),
        #     PromptOptions(prompt=MessageFactory.text("Gostaria de availar a dica?"),choices=list_of_choice))
        list_of_choice = []
        if len(self.oas_ids) == 3:
            list_of_choice = [Choice("Sim, o primeiro"),Choice("Sim, o segundo"),Choice("Sim, o terceiro"),Choice("Nenhum deles")]
        elif len(self.oas_ids) == 2:
            list_of_choice = [Choice("Sim, o primeiro"),Choice("Sim, o segundo"),Choice("Nenhum deles")]
        else:
            list_of_choice = [Choice("Sim"), Choice("Não")]
        return await step_context.prompt((ChoicePrompt.__name__),
        PromptOptions(prompt=MessageFactory.text("Gostaria de avaliar algum dos objetos de aprendizagem recomendados?"),choices=list_of_choice))
        
    async def take_oa_evaluation_two(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        match step_context.result.value:
            case "Sim, o primeiro" | "Sim":
                self.index = 0
            case "Sim, o segundo":
                self.index = 1
            case "Sim, o terceiro":
                self.index = 2
            case "Nenhum deles" | "Não":
                self.set_vars_default()
                return await step_context.replace_dialog(WaterfallDialog.__name__)
        self.loop_rating = False
        list_of_choice = [Choice("Ruim"),Choice("Mais ou menos"),Choice("Bom"),Choice("Ótimo"), Choice("Excelente")]
        return await step_context.prompt((ChoicePrompt.__name__),
        PromptOptions(prompt=MessageFactory.text("Selecione uma nota:"),choices=list_of_choice))
    
    async def take_oa_evaluation_three(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        self.rate = 5
        match step_context.result.value:
            case "Ruim":
                self.rate = 1
            case "Mais ou menos":
                self.rate = 2
            case "Bom":
                self.rate = 3
            case "Ótimo":
                self.rate = 4
    
        list_of_choice = [Choice("Sim"),Choice("Não")]
        return await step_context.prompt((ChoicePrompt.__name__),
        PromptOptions(prompt=MessageFactory.text("Gostaria de fazer algum comentário sobre o conteúdo?"),choices=list_of_choice))
    
    async def take_oa_evaluation_Four(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        step_context.values['HaveComment'] = ""
        if step_context.result.value == "Sim":
            step_context.values['HaveComment'] = "Sim"
            return await step_context.prompt(TextPrompt.__name__, PromptOptions(prompt=MessageFactory.text("Digite com detalhes o que achou do conteúdo enviado")))
        else:
             return await step_context.next(step_context.result)
      
    async def take_oa_evaluation_Five(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        comement = ""

        if step_context.values['HaveComment'] == "Sim":
            comement = step_context._turn_context.activity.text
        data_jason = {
            "id_los": [
                self.oas_ids[self.index]
            ],
            "ratings": [
                self.rate
            ],
            "opinions": [
                comement
            ]
        }
        oa_rating_request = requests.post(f"https://edulors.azurewebsites.net/v1/student/rating/{self.student.id}",
                                          headers=self.student.token, json=data_jason)
        oa_rating_json = oa_rating_request.json()
        if oa_rating_request.status_code != 201:
            if oa_rating_request.status_code == 401:
                if not self.student.refresh_token():
                    await step_context._turn_context.send_activity("Tempo de acesso expirado, entre novamente na sua conta")
                    return await step_context.end_dialog()
                else:
                    await step_context._turn_context.send_activity("Acesso renovado, tente chamar essa função novamente")
            await step_context._turn_context.send_activity(f"{oa_rating_json['msg']}, Código de erro: {oa_rating_request.status_code}")
            return await step_context.replace_dialog(WaterfallDialog.__name__)
      
        if len(self.oas_ids) == 1:
            return await step_context.next(step_context.result)
        list_of_choice = [Choice("Sim"),Choice("Não")]
        return await step_context.prompt((ChoicePrompt.__name__),
        PromptOptions(prompt=MessageFactory.text("Gostaria de continuar avaliando?"),choices=list_of_choice))
    

    async def end_oa_recommedation(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        if step_context.result.value == "Sim":
            self.loop_rating = True
            return await step_context.replace_dialog("oa_recommendation")
        erro = 0
        msgs = Gamefication.update_score(self.student, Gamefication.evaluete_oa_pts, erro)
        await step_context._turn_context.send_activity("Obrigada pela avaliação")

        for x in msgs:
            await step_context._turn_context.send_activity(x)

        if erro == 2:
            return await step_context.end_dialog()


        self.set_vars_default()
        return await step_context.replace_dialog(WaterfallDialog.__name__)
    
