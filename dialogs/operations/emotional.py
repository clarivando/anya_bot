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
from helper_classes_and_vars.jokes import jokes, vids_url
from botbuilder.schema import Attachment, ChannelAccount, MediaUrl,HeroCard,CardImage,CardAction,ActionTypes


class Emotional(ComponentDialog):
    """
    Lida com as emoções do estudante
    """
    def __init__(self, dialog_id: str = None, student: Student = None):
        super(Emotional, self).__init__(dialog_id or Emotional.__name__)

        #Variável para ter acesso ao dados do estudante
        self.student = student

        #Diálogos usados nessa classe
        self.sadness = WaterfallDialog("sad", [self.sad])
        
        self.add_dialog(TextPrompt(TextPrompt.__name__))
        self.add_dialog(self.sadness)

    async def sad(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        jokes_or_vids = random.randint(0,1)
        if jokes_or_vids == 0:
            index = random.randint(0, len(jokes)-1)
            await step_context._turn_context.send_activity(jokes[index])
        else:
            cardAtt = self.create_hero_card()
            msg_activity = MessageFactory.attachment(cardAtt)
            await step_context._turn_context.send_activity(msg_activity)
            
        await step_context._turn_context.send_activity("Espero que esteja melhor agora!")
        return await step_context.replace_dialog(WaterfallDialog.__name__)
    
    def create_hero_card(self) -> Attachment:
        index = random.randint(0, len(vids_url)-1)
        vid = vids_url[index]
        herocard = HeroCard(title="Sinto que esse vídeo vai melhorar seu astral!", buttons=[CardAction(type=ActionTypes.open_url,title="Abrir",value=vid)])
        return CardFactory.hero_card(herocard)
