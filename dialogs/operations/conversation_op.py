from html import entities
from http import client
from botbuilder.core import TurnContext,ActivityHandler,ConversationState,MessageFactory, RecognizerResult, CardFactory
from botbuilder.dialogs import DialogSet,WaterfallDialog,WaterfallStepContext, ComponentDialog, DialogTurnResult
from botbuilder.dialogs.prompts import TextPrompt,NumberPrompt, ChoicePrompt,PromptOptions
from botbuilder.dialogs.choices import Choice
from botbuilder.ai.luis import LuisApplication,LuisPredictionOptions,LuisRecognizer

from dialogs.operations.index_learn_styles_dialog import IndexLearningStylesDialog
import random
import requests

from helper_classes_and_vars.Student import Student
from helper_classes_and_vars.jokes import jokes
from botbuilder.schema import Attachment, ChannelAccount, MediaUrl,HeroCard,CardImage,CardAction,ActionTypes
from .hello_goodbye import Hello_Goodbye
from .info_questionnaires import Info_questionnaires
from .feedback import Feedback
from .emotional import Emotional
from .learning import Learning

class ConversationOp(ComponentDialog):
    """
    Detecta qual diálogo deve ser chamado, e instrui com o manual se necessário
    """
    def __init__(self, dialog_id: str = None, student: Student = None, hello_goodbye: Hello_Goodbye = None, 
                 info_quests: Info_questionnaires = None, feedback: Feedback = None, emotional: Emotional = None, learning: Learning = None) :
        super(ConversationOp, self).__init__(dialog_id or ConversationOp.__name__)

        #Variável para ter acesso ao dados do estudante
        self.student = student

        #Armazenando as classes de diálogo 
        self.hello_goodye = hello_goodbye
        self.info_quests = info_quests
        self.feedback = feedback
        self.emotional = emotional
        self.learning = learning

        #Adicionando os diálogos que serão usados no decorrer dessa classe
        self.add_dialog(self.hello_goodye.welcome)
        self.add_dialog(self.hello_goodye.farewell)

        self.add_dialog(self.info_quests.index_questions)
        self.add_dialog(self.info_quests.show_profile)
        self.add_dialog(self.info_quests.index.index_questions)

        self.add_dialog(self.feedback.rate)
        self.add_dialog(self.feedback.report)
        
        self.add_dialog(self.emotional.sadness)
        
        self.add_dialog(self.learning.pratice)
        self.add_dialog(self.learning.oa_recommendation)

        self.add_dialog(TextPrompt(TextPrompt.__name__))
        self.add_dialog(ChoicePrompt(ChoicePrompt.__name__))
        self.add_dialog(NumberPrompt(NumberPrompt.__name__))
        self.add_dialog(WaterfallDialog(WaterfallDialog.__name__, [self.get_interaction, self.set_answer, self.completed]))
        self.add_dialog(WaterfallDialog("manual", [self.manual]))

        #Configurações para o uso do Luis
        luis_app = LuisApplication("dc498ab9-611c-410e-b5d4-b7bfb85bf5be", "eed3291fbdd94e49bba1d08900bf7c80","https://botdapesquisa.cognitiveservices.azure.com/")
        luis_option = LuisPredictionOptions(include_all_intents=True,include_instance_data=True)
        self.LuisReg = LuisRecognizer(luis_app,luis_option,True)
        self.hello_goodye.LuisReg = self.LuisReg
        self.learning.LuisReg = self.LuisReg
        
        self.initial_dialog_id = WaterfallDialog.__name__

    async def get_interaction(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        #Se for a hora de se despedir deve encerra o diálogo
        if self.hello_goodye.goodbye_time == True:
            self.hello_goodye.goodbye_time = False
            self.student.set_vars_default()
            return await step_context.end_dialog(step_context.result)

        prompt_options = PromptOptions(
        prompt=MessageFactory.text("Em que eu posso te ajudar???")
        )
        return await step_context.prompt(TextPrompt.__name__, prompt_options)

    async def set_answer(self, step_context: WaterfallStepContext):
        #Usando o Luis para entender qual a intenção do estudante
        luis_result = await self.LuisReg.recognize(step_context._turn_context)
        intent = LuisRecognizer.top_intent(luis_result)
       
        #Veridicando qual é a intenção
        match intent:
            case "AprenderNovoConceito":
                self.learning.set_vars_default()
                self.learning.utterance = step_context._turn_context.activity.text
                return await step_context.replace_dialog(self.learning.oa_recommendation.id, luis_result)
            case "Avaliar":
                return await step_context.replace_dialog(self.feedback.rate.id)
            case "BoasVindas":
                return await step_context.replace_dialog(self.hello_goodye.welcome.id)
            case "CapturarPerfil":
                return await step_context.replace_dialog(self.info_quests.index_questions.id)
            case "Despedida":
                return await step_context.replace_dialog(self.hello_goodye.farewell.id)
            case "SanarDuvida":
                self.learning.set_vars_default()
                self.learning.is_doubt = True
                self.learning.utterance = step_context._turn_context.activity.text
                return await step_context.replace_dialog(self.learning.oa_recommendation.id, luis_result)
            case "ReportarBug":
                return await step_context.replace_dialog(self.feedback.report.id)
            case "MostrarPerfil":
                return await step_context.replace_dialog(self.info_quests.show_profile.id)
            case "Perguntas":
                self.learning.set_vars_default()
                return await step_context.replace_dialog(self.learning.pratice.id)
            case "Manual":
                return await step_context.replace_dialog("manual")
            case "EstouTriste":
                return await step_context.replace_dialog(self.emotional.sadness.id)
            case other:
                await step_context._turn_context.send_activity("Não entendi o que você quis dizer! Tente novamente, por favor!")
                await step_context._turn_context.send_activity("Olhe o meu manual para saber como posso te ajudar!")
                return await step_context.replace_dialog("manual") 

    async def completed(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        return await step_context.replace_dialog(WaterfallDialog.__name__) #coloca em loop o diálogo

    async def manual(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        cardAtt = self.create_hero_card()
        msg_activity = MessageFactory.attachment(cardAtt)
        await step_context._turn_context.send_activity(msg_activity)
        return await step_context.replace_dialog(WaterfallDialog.__name__)  
    

    def create_hero_card(self) -> Attachment:
        link_manual = "https://cs210032000430243b9.blob.core.windows.net/manual/manual_usuario.pdf"
        herocard = HeroCard(title="Manual De Uso:", buttons=[CardAction(type=ActionTypes.open_url,title="Abrir",value=link_manual)])
        return CardFactory.hero_card(herocard)