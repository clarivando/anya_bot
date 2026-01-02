from botbuilder.dialogs import (
    ComponentDialog,
    WaterfallDialog,
    WaterfallStepContext,
    DialogTurnResult,
)
from botbuilder.dialogs.prompts import TextPrompt, PromptOptions, ChoicePrompt, ConfirmPrompt
from botbuilder.core import MessageFactory
from botbuilder.schema import InputHints, CardAction, ActionTypes

from botbuilder.dialogs.choices import Choice

from models.users import User

import requests
#import pandas as pd
import string
import random
#import orderApp
from datetime import date

from helper_classes_and_vars.Student import Student
from helper_classes_and_vars.Gamefication import Gamefication

class IndexLearningStylesDialog(ComponentDialog):
    """
    Faz as perguntas do indice de estilos de aprendizagem
    """
    def __init__(self, dialog_id:str = None, student: Student = None):
        super(IndexLearningStylesDialog, self).__init__(dialog_id or IndexLearningStylesDialog.__name__)

        #Variável para ter acesso ao dados do estudante
        self.student =  student

        self.ammount_of_questions: int = 0
        self.can_cancel = True
        self.counter = 0
        self.counter_alternatives = 0
        self.questions = []
        self.id_questions = []
        self.alternatives = []
        self.answers = []
        self.json_save_awnsers = {
                "questions": "",
                "answers": ""
            }
        self.score_added = 0
        
        #Diálogos usados nessa classe
        self.add_dialog(TextPrompt(TextPrompt.__name__))
        self.add_dialog(ChoicePrompt(ChoicePrompt.__name__))
        self.add_dialog(ConfirmPrompt(ConfirmPrompt.__name__))
        self.index_questions = WaterfallDialog(
                "Index_Questions",
                [self.verification_step, self.question_step,self.get_answer_step]
        )
        self.add_dialog(self.index_questions)
      
        self.obj_user = User()

        self.initial_dialog_id = WaterfallDialog.__name__


    async def verification_step(self, step_context: WaterfallStepContext) -> DialogTurnResult:         
        #Verifica se precisará entrar em loop
        if self.counter > 0 :
            return await step_context.next(step_context.result)
        
        index_route = requests.get(f"https://ontosearch.azurewebsites.net/v1/students/questions_to_student?id_student={self.student.id}&nr_questions={self.ammount_of_questions}", 
                                   headers= self.student.token)
        index_j = index_route.json()
     
        #Lidando com possíveis erros ao chamar a rota
        if index_route.status_code != 200:
            if index_route.status_code == 401:
                if self.student.refresh_token() ==  False:
                    await step_context._turn_context.send_activity("Tempo de acesso expirado, logue novamente!")
                    return await step_context.cancel_all_dialogs()
                else:
                    await step_context._turn_context.send_activity("Acesso renovado automaticamente! Tente essa função novamente!")
            else:
                await step_context._turn_context.send_activity("Aconteceu um erro!")
                await step_context._turn_context.send_activity(f"ID do estudante {self.student.id},{index_route.status_code}")
                await step_context._turn_context.send_activity(f"{index_j['msg']}")
            return await step_context.end_dialog()
        
        types_of_learning = ['processing', 'perception', 'input', 'organization']
        for x in types_of_learning:
            if len(index_j['data'][x]) > 0:
                for y in range(0, len(index_j['data'][x])):
                    self.questions.append(index_j['data'][x][y]['question'][1])
                    self.id_questions.append((index_j['data'][x][y]['question'][0]).replace('Q', ''))
                    self.alternatives.append(index_j['data'][x][y]['options'][0])
                    self.alternatives.append(index_j['data'][x][y]['options'][1])

        return await step_context.next(step_context.result)


    async def question_step(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        #Mostra a questão e suas alternativas de resposta
        await step_context._turn_context.send_activity(self.questions[self.counter])
        await step_context._turn_context.send_activity(f"A: {self.alternatives[self.counter_alternatives]}")
        await step_context._turn_context.send_activity(f"B: {self.alternatives[self.counter_alternatives+1]}")
        
        listofchoice = [Choice("A"),Choice("B")]
        if self.can_cancel:
            listofchoice.append(Choice("Cancelar Tudo"))
        return await step_context.prompt((ChoicePrompt.__name__),
            PromptOptions(prompt=MessageFactory.text("Por favor escolha uma das respostas!"),choices=listofchoice))

    async def get_answer_step(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        ans = step_context.result.value
        if(ans == "Cancelar Tudo"):
            await step_context._turn_context.send_activity("Todas as respostas e pontos ganhos foram cancelados!!!")
            self.set_vars_default()
            return await step_context.end_dialog()
        elif(ans == "A"):
            self.answers += 'a'
        else:
            self.answers += 'b'
        
        #adicionando a pontuação e notificando o estudandte
        self.score_added += Gamefication.index_pts
        await step_context._turn_context.send_activity(f"+{Gamefication.index_pts}pts")

        self.counter += 1
        self.counter_alternatives += 2
        #Entrando em loop se necessário
        if self.counter < self.ammount_of_questions:
            return await step_context.replace_dialog("Index_Questions")
        
        self.json_save_awnsers["questions"] = self.id_questions
        self.json_save_awnsers["answers"] = self.answers

        save_awnser = requests.post(f"https://ontosearch.azurewebsites.net/v1/students/answer/{self.student.id}", json=self.json_save_awnsers, headers= self.student.token)
        # Lidando com possíveis erros ao chamar a rota
        if save_awnser.status_code != 201:
            if save_awnser.status_code == 401:
                if self.student.refresh_token() ==  False:
                    await step_context._turn_context.send_activity("Tempo de acesso expirado, logue novamente!")
                    return await step_context.cancel_all_dialogs()
                else:
                    await step_context._turn_context.send_activity("Acesso renovado automaticamente! Tente essa função novamente!")
            else:
                await step_context._turn_context.send_activity(save_awnser.json()['msg'])
        else:
            self.student.update_answered_questions_index(len(self.id_questions))
            await step_context._turn_context.send_activity(f"Você já respondeu {self.student.answered_questions_index} questões do índice, parabéns pelo seu empenho \U0001F496")

        #Dando a pontuação
        erro = 0
        msgs = Gamefication.update_score(self.student, self.score_added, erro)
        for x in msgs:
            await step_context._turn_context.send_activity(x)

        if erro == 2:
            return await step_context.cancel_all_dialogs()
    
        self.set_vars_default()
        #Dar a conquista se necessário
        if not (Gamefication.achivements[1][0] in self.student.achivmments) and self.student.answered_questions_index >= 44:
            msgs = Gamefication.update_achivemment(self.student, 1, erro)

            for x in msgs:
                await step_context._turn_context.send_activity(x)

            if erro == 2:
                return await step_context.cancel_all_dialogs()

        return await step_context.end_dialog()


    def set_vars_default(self):
        self.ammount_of_questions = 0
        self.counter = 0
        self.counter_alternatives = 0
        self.questions.clear()
        self.id_questions.clear()
        self.alternatives.clear()
        self.answers.clear()
        self.json_save_awnsers = {
                "questions": "",
                "answers": ""
            }
        self.score_added = 0
        
    def set_vars(self,ammount:int, can_canel: bool):        
        self.ammount_of_questions = ammount
        self.can_cancel = can_canel