from decimal import setcontext
from typing import Text
from botbuilder.dialogs import (
    ComponentDialog,
    WaterfallDialog,
    WaterfallStepContext,
    DialogTurnResult,
)
from botbuilder.dialogs.prompts import TextPrompt, PromptOptions, ChoicePrompt, ConfirmPrompt, NumberPrompt
from botbuilder.core import MessageFactory, ConversationState, MemoryStorage
from botbuilder.schema import CardAction, ActionTypes

from botbuilder.dialogs.choices import Choice

import requests

from .operations.index_learn_styles_dialog import IndexLearningStylesDialog
from .operations.conversation_op import ConversationOp
from helper_classes_and_vars.Student import Student


class MainDialog(ComponentDialog):
    """
    Classe usada para entrada/registro e chamar o diálogo principal ou de perguntas do índice de aprendizagem.
    """

    def __init__(
        self,
        index_learning_styles_dialog: IndexLearningStylesDialog,
        conversation_op: ConversationOp,
        student: Student,
    ):
        super(MainDialog, self).__init__(MainDialog.__name__)
        # Armazenando as classe de diálogo e seu id
        self.conversation_op_id = conversation_op.id
        self.conversation_op = conversation_op
        self._index_learning_styles_dialog_id = (
            index_learning_styles_dialog.index_questions.id
        )
        self.index_learnig = index_learning_styles_dialog

        # Variável para ter acesso ao dados do estudante
        self.student = student

        # Variáveis de verificação sobre qual procedimento é o desejado pelo usuário
        self._is_register = False

        # Adicionando os diálogos que serão usados no decorrer dessa classe
        self.add_dialog(index_learning_styles_dialog.index_questions)
        self.add_dialog(conversation_op)
        self.add_dialog(NumberPrompt(NumberPrompt.__name__))
        self.add_dialog(TextPrompt(TextPrompt.__name__))
        self.add_dialog(ChoicePrompt(ChoicePrompt.__name__))
        self.add_dialog(ConfirmPrompt(ConfirmPrompt.__name__))
        
        self.add_dialog(
            WaterfallDialog(
                "WFDialog",
                [
                    self.login_register_one,
                    self.login_register_two,
                    self.take_name,
                    self.take_email,
                    self.take_password,
                    self.complete_enter,
                    self.awnser_index_one,
                    self.awnser_index_two,
                    self.final_step,
                ],
            )
        )
        self.conversation = ConversationState(MemoryStorage())
        self.initial_dialog_id = "WFDialog"

    async def login_register_one(self, step_context: WaterfallStepContext)-> DialogTurnResult:
      
        self.student.set_vars_default()

        return await step_context.prompt(
            ChoicePrompt.__name__,
            PromptOptions(
                prompt=MessageFactory.text("Deseja fazer Login ou Novo cadastro?"),
                choices=[Choice("Login"), Choice("Novo cadastro")],
            ),
        )

    async def login_register_two(
        self, step_context: WaterfallStepContext
    ) -> DialogTurnResult:
        step_context.values["UserType"] = step_context.result.value
        user_type = step_context.values["UserType"]

        if user_type != "Login":
            self._is_register = True
        return await step_context.prompt(
            TextPrompt.__name__,
            PromptOptions(
                prompt=MessageFactory.text("Digite seu Username, por favor!")
            ),
        )

    async def take_name(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        step_context.values["Username"] = step_context._turn_context.activity.text
        if step_context.values["UserType"] == "Login":
            return await step_context.next(step_context.result)
        return await step_context.prompt(
            TextPrompt.__name__,
            PromptOptions(prompt=MessageFactory.text("Digite seu nome, por favor!")),
        )

    async def take_email(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        if step_context.values["UserType"] == "Login":
            return await step_context.next(step_context.result)
        step_context.values["Name"] = step_context._turn_context.activity.text
        return await step_context.prompt(
            TextPrompt.__name__,
            PromptOptions(prompt=MessageFactory.text("Digite seu e-mail!")),
        )

    async def take_password(
        self, step_context: WaterfallStepContext
    ) -> DialogTurnResult:
        if step_context.values["UserType"] != "Login":  # Está se registrando
            step_context.values["Email"] = step_context._turn_context.activity.text
        return await step_context.prompt(
            TextPrompt.__name__,
            PromptOptions(prompt=MessageFactory.text("Digite sua senha!")),
        )

    async def complete_enter(
        self, step_context: WaterfallStepContext
    ) -> DialogTurnResult:
        step_context.values["Password"] = step_context._turn_context.activity.text

        head_login = {
            "Authorization": "b250b3NlYXJjaGJvdDphbHVubw=="
        }  # Token para login
        data_login = {
            "username": step_context.values["Username"],
            "password": step_context.values["Password"],
            "grant_type": "password",
        }
        if step_context.values["UserType"] != "Login":  # Está se registrando
            head_reg = {
                "Authorization": "b250b3NlYXJjaHdlYjpwcm9mZXNzb3I="
            }  # Token para registrar
            data_register = {
                "group_id": 3,
                "username": step_context.values["Username"],
                "name": step_context.values["Name"],
                "password": step_context.values["Password"],
                "email": step_context.values["Email"],
            }

            register = requests.post(
                "https://ontosearch.azurewebsites.net/v1/users/register",
                headers=head_reg,
                json=data_register,
            )

            register_js = register.json()
            register_status = register.status_code

            # Avisa ao estudante se houve algum erro
            if register_status != 201:
                await step_context._turn_context.send_activity(
                    f"{register_js['msg']}, Código de erro: {register_status}"
                )
                return await step_context.replace_dialog(
                    "WFDialog"
                )  # reinicia o login/registro se teve algum problema

        login = requests.post(
            "https://ontosearch.azurewebsites.net/v1/oauth/token",
            headers=head_login,
            json=data_login,
        )
        loginJ = login.json()

        login_status = login.status_code

        # Avisa ao estudante se houve algum erro
        if login_status != 200:
            await step_context._turn_context.send_activity(
                f"{loginJ['msg']}, Código de erro: {login_status}"
            )
            return await step_context.replace_dialog(
                "WFDialog"
            )  # reinicia o login/registro se teve algum problema

        await step_context._turn_context.send_activity(f"Bem-vindo(a) \U0001F496")

        # Informações essenciais para a classe student
        tempT = f"Bearer {loginJ['data']['access_token']}"
        tempRT = f"Bearer {loginJ['data']['refresh_token']}"
        id_estudent = loginJ["data"]["user_id"]
        user_name = step_context.values["Username"]

        # Da valor ao id, token e user name do estudante
        self.student.set_vars(id_estudent, tempT, tempRT, user_name)

        # Informações do estudante na gemeficação
        get_score_request = requests.get(
            f"https://edulors.azurewebsites.net/v1/gamification/score/{self.student.id}",
            headers=self.student.token,
        )
        get_score_json = get_score_request.json()

        # Se der erro
        if get_score_request.status_code != 200:
            await step_context._turn_context.send_activity(
                f"{get_score_json['msg']}, Código de erro: {get_score_request.status_code}"
            )
            return await step_context.replace_dialog(
                "WFDialog"
            )  # reinicia o login/registro se teve algum problema
        self.student.set_gamefication_vars(
            get_score_json["data"]["score"],
            get_score_json["data"]["level"],
            get_score_json["data"]["badges"],
        )

        # Usando a rota apenas para saber quantas questões o estudante já respondeu
        index_route = requests.get(
            f"https://ontosearch.azurewebsites.net/v1/students/questions_to_student?id_student={self.student.id}&nr_questions=0",
            headers=self.student.token,
        )
        index_routeJ = index_route.json()
        if index_route.status_code != 200:
            await step_context._turn_context.send_activity(
                f"ERRO! CÓDIGO DE ERRO:{index_route.status_code}"
            )
            await step_context._turn_context.send_activity(f"{index_routeJ['msg']}")
            return await step_context.replace_dialog(
                "WFDialog"
            )  # reinicia o login/registro se teve algum problema

        answered_questions = int(index_routeJ["data"]["answered_questions"])
        self.student.set_answered_questions_index(answered_questions)

        return await step_context.next(step_context.result)

    async def awnser_index_one(
        self, step_context: WaterfallStepContext
    ) -> DialogTurnResult:
        # Verifica se ele já respondeu todas as questões do questionário
        if self.student.answered_questions_index >= 44 or self._is_register:
            return await step_context.next(step_context.result)

        return await step_context.prompt(
            ChoicePrompt.__name__,
            PromptOptions(
                prompt=MessageFactory.text(
                    "Que tal responder a algumas perguntas para eu conhecer seu estilo de aprendizagem?"
                ),
                choices=[Choice("Sim"), Choice("Agora não")],
            ),
        )

    async def awnser_index_two(
        self, step_context: WaterfallStepContext
    ) -> DialogTurnResult:
        if self._is_register:
            self._is_register = False
        else:
            # Verifica se ele já respondeu todas as questões do questionário de estilo de aprendizagem ou não quer responder agora
            if (
                self.student.answered_questions_index >= 44
                or step_context.result.value == "Agora não"
            ):
                return await step_context.next(step_context.result)
        remaining_questions = 44 - self.student.answered_questions_index
        if remaining_questions >= 8:
            await step_context._turn_context.send_activity(
                "Serão feitas inicialmente oito questões!"
            )
            self.index_learnig.set_vars(8, False)
        elif remaining_questions < 8:
            await step_context._turn_context.send_activity(
                f"Serão feitas inicialmente {remaining_questions} questões!"
            )
            self.index_learnig.set_vars(remaining_questions, False)
        return await step_context.begin_dialog(self._index_learning_styles_dialog_id)

    async def final_step(self, step_context: WaterfallStepContext) -> DialogTurnResult:
        return await step_context.begin_dialog(self.conversation_op_id)
