from html import entities
from http import client
from botbuilder.core import TurnContext,ActivityHandler,ConversationState,MessageFactory, RecognizerResult, CardFactory 
from botbuilder.schema import Attachment, ChannelAccount, MediaUrl,HeroCard,CardImage,CardAction,ActionTypes
from botbuilder.dialogs import DialogSet,WaterfallDialog,WaterfallStepContext, ComponentDialog, DialogTurnResult
from botbuilder.dialogs.prompts import TextPrompt,NumberPrompt, ChoicePrompt,PromptOptions
from botbuilder.dialogs.choices import Choice

import requests

from dialogs.operations.index_learn_styles_dialog import IndexLearningStylesDialog
from helper_classes_and_vars.Student import Student
from helper_classes_and_vars.Gamefication import Gamefication

class Feedback(ComponentDialog):
    """
    Reponsável pelo diálogo de avaliação do bot e de relatos de bugs
    """
    def __init__(self, dialog_id: str = None, student: Student = None):
        super(Feedback, self).__init__(dialog_id or Feedback.__name__)

        #Variável para ter acesso ao dados do estudante
        self.student = student
        
        #Diálogos usados nessa classe
        self.rate = WaterfallDialog("take_rate", [self.take_rate_one, self.take_rate_two, self.take_rate_three, self.end_rate])
        self.report = WaterfallDialog("report_bug", [self.take_report, self.end_report])

        self.add_dialog(TextPrompt(TextPrompt.__name__))
        self.add_dialog(ChoicePrompt(ChoicePrompt.__name__))
        self.add_dialog(self.rate)
        self.add_dialog(self.report)

    async def take_rate_one(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        list_of_choice = [Choice("Ruim"),Choice("Mais ou menos"),Choice("Bom"),Choice("Ótimo"), Choice("Excelente")]
        return await step_context.prompt((ChoicePrompt.__name__),
        PromptOptions(prompt=MessageFactory.text("Como foi usa experiência? (selecione uma das opções)"),choices=list_of_choice))
    
    async def take_rate_two(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        step_context.values['Feedback'] = step_context.result.value
        list_of_choice = [Choice("Sim"),Choice("Não")]
        return await step_context.prompt((ChoicePrompt.__name__),
        PromptOptions(prompt=MessageFactory.text("Gostaria de dar detalhes sobre sua avaliação?"),choices=list_of_choice))
        
    async def take_rate_three(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        step_context.values['HaveDetail'] = step_context.result.value
        if step_context.result.value == "Sim":
            return await step_context.prompt(TextPrompt.__name__, PromptOptions(prompt=MessageFactory.text("Digite com detalhes como foi sua experiência")))
        else:
            return await step_context.next(step_context.result)

    async def end_rate(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        rate = 5
        opinion = ""
        match step_context.values['Feedback']:
            case "Ruim":
                rate = 1
            case "Mais ou menos":
                rate = 2
            case "Bom":
                rate = 3
            case "Ótimo":
                rate = 4
        if step_context.values['HaveDetail'] == "Sim":
            opinion = step_context._turn_context.activity.text

        data_feedback = {
            "id_student": self.student.id,
            "score": rate,
            "opinion": opinion
        }
        save_evaluation = requests.post("https://edulors.azurewebsites.net/v1/feedback/evaluations", headers=self.student.token, json=data_feedback)
        if(save_evaluation.status_code == 201):
            await step_context._turn_context.send_activity("Muito obrigada por sua avaliação \U0001F496")
        else:
            if save_evaluation.status_code == 401:
                if not self.student.refresh_token():
                    await step_context._turn_context.send_activity("Tempo de acesso expirado, entre novamente na sua conta")
                    return await step_context.end_dialog()
                else:
                    await step_context._turn_context.send_activity("Acesso renovado, tente chamar essa função novamente")
            await step_context._turn_context.send_activity(f"Tente novamente, código de erro {save_evaluation.status_code}")
            return await step_context.replace_dialog(WaterfallDialog.__name__)

        erro = 0
        if not(Gamefication.achivements[2][0] in self.student.achivmments):
            msgs = Gamefication.update_achivemment(self.student, 2, erro)
            for x in msgs:
                await step_context._turn_context.send_activity(x)
            if erro == 2:
                return await step_context.end_dialog()
        return await step_context.replace_dialog(WaterfallDialog.__name__)

    async def take_report(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        cardAtt = self.create_hero_card()
        msg_activity = MessageFactory.attachment(cardAtt)
        await step_context._turn_context.send_activity(msg_activity)
        return await step_context.next(step_context.result)

    async def end_report(self, step_contex: WaterfallStepContext) -> DialogTurnResult:
        #salvar a mensagem que ele mandou
        await step_contex._turn_context.send_activity("Agradeço o seu relato, graças a isso poderei melhorar \U0001F496")
        return await step_contex.replace_dialog(WaterfallDialog.__name__)
    
    def create_hero_card(self) -> Attachment:
        link_forms = "https://forms.gle/jPWumZDEkpbm58Cg9"
        herocard = HeroCard(title="Bug Report", buttons=[CardAction(type=ActionTypes.open_url,title="Abrir",value=link_forms)])
        return CardFactory.hero_card(herocard)