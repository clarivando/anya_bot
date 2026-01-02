from html import entities
from http import client
from botbuilder.core import TurnContext,ActivityHandler,ConversationState,MessageFactory, RecognizerResult, CardFactory
from botbuilder.dialogs import DialogSet,WaterfallDialog,WaterfallStepContext, ComponentDialog, DialogTurnResult
from botbuilder.dialogs.prompts import TextPrompt,NumberPrompt, ChoicePrompt,PromptOptions
from botbuilder.dialogs.choices import Choice
from botbuilder.ai.luis import LuisApplication,LuisPredictionOptions,LuisRecognizer

import random
import requests
from helper_classes_and_vars.Student import Student
from .emotional import Emotional

class Hello_Goodbye(ComponentDialog):
    """
    Reponsável pelo diálogo de boas vindas e despedida
    """
    def __init__(self, dialog_id: str = None, student: Student = None):
        super(Hello_Goodbye, self).__init__(dialog_id or Hello_Goodbye.__name__)

        #Variável para ter acesso ao dados do estudante
        self.student = student
        
        #Para reconhecer as intents
        self.LuisReg: LuisRecognizer

        #Diz quando é a hora de encerrar o diálogo
        self.goodbye_time = False

        #Armazenando as classes de diálogo
        self.emotional = Emotional()

        #Diálogos usados nessa classe
        self.welcome = WaterfallDialog("welcome", [self.welcome_one, self.welcome_two])
        self.farewell = WaterfallDialog("farewell", [self.goodbye])

        self.add_dialog(TextPrompt(TextPrompt.__name__))
        self.add_dialog(self.welcome)
        self.add_dialog(self.farewell)
        self.add_dialog(self.emotional.sadness)


    async def welcome_one(self, step_context: WaterfallStepContext)-> DialogTurnResult:
        welcome_text = ["Oii! Vai bem?", "Olá, vai bem?", "Oii! Tudo bem com você?", "Oii! você vai bem?", "Que bom te ver aqui! Vai bem?"]
        time = "none" #detectar se é dia, tarde ou noite
        article = "a" #para colocar o artigo correto 
        good = "boa"
        luis_result = await self.LuisReg.recognize(step_context._turn_context)
        if len(luis_result.entities) > 1:
            if luis_result.entities.get('IndicacaoDeHorario')[0][0] == "dia":
                time = "dia"
                article = "o"
                good = "bom"
            elif luis_result.entities.get('IndicacaoDeHorario')[0][0] == "tarde":
                time = "tarde"
            else:
                time = "noite"
        if time != "none":
            welcome_text += [f"É um{article} ótim{article} {time} agora que estamos conversando!",f"Olá {self.student.user_name}, {article} {time} não está lind{article}?", 
                             f"Oii, {good} {time}, espero que você esteje bem!", f"Oie, {good} {time} {self.student.user_name}", f"Oie, {good} {time} {self.student.user_name}!"]

        index = random.randint(0, len(welcome_text) - 1)

        await step_context._turn_context.send_activity(f"{welcome_text[index]}")
        step_context.values['Question'] = False
        if welcome_text[index][-1] == "?":
            step_context.values['Question'] = True
            return await step_context.prompt(TextPrompt.__name__, PromptOptions(prompt=None))
        return await step_context.next(step_context.result)
    
    async def welcome_two(self, step_context: WaterfallStepContext)-> DialogTurnResult:   
        if step_context.values['Question'] == False:
            return await step_context.replace_dialog(WaterfallDialog.__name__)
        luis_result = await self.LuisReg.recognize(step_context._turn_context)
        intent = LuisRecognizer.top_intent(luis_result)
        if intent == "EstouTriste":
            return await step_context.replace_dialog(self.emotional.sadness.id)
        else:
            await step_context._turn_context.send_activity("Que bom!")
            return await step_context.replace_dialog(WaterfallDialog.__name__)
        
    async def goodbye(self, step_context: WaterfallStepContext)-> DialogTurnResult:
        goodbye_text = ["Até a próxima!", f"Adeus {self.student.user_name}, Espero ter sido útil!", "Mal posso esperar para conversarmos denovo!", 
                        "Estou no aguardo para nossa próxima conversa!","Já vai? Estou ansiosa para nossa próxima conversa!", "Espero ter te ajudado, até apróxima!",
                        "Estou te esperando para conversarmos mais!", f"Tchau {self.student.user_name}, até a próxima \U0001F496"]

        index = random.randint(0, len(goodbye_text) - 1)
        await step_context._turn_context.send_activity(goodbye_text[index])
        self.goodbye_time = True
        log_out = requests.delete("https://ontosearch.azurewebsites.net/v1/oauth/logout", headers=self.student.token)
        return await step_context.replace_dialog(WaterfallDialog.__name__)