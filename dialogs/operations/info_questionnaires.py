from html import entities
from http import client
from botbuilder.core import (
    TurnContext,
    ActivityHandler,
    ConversationState,
    MessageFactory,
    RecognizerResult,
    CardFactory,
)
from botbuilder.dialogs import (
    DialogSet,
    WaterfallDialog,
    WaterfallStepContext,
    ComponentDialog,
    DialogTurnResult,
)
from botbuilder.dialogs.prompts import (
    TextPrompt,
    NumberPrompt,
    ChoicePrompt,
    PromptOptions,
)
from botbuilder.dialogs.choices import Choice

import requests

from dialogs.operations.index_learn_styles_dialog import IndexLearningStylesDialog
from helper_classes_and_vars.Student import Student


class Info_questionnaires(ComponentDialog):
    """
    Reponsável pelos diálogos de questionários e informações do estudante
    """

    def __init__(
        self,
        dialog_id: str = None,
        student: Student = None,
        index_leaning: IndexLearningStylesDialog = None,
    ):
        super(Info_questionnaires, self).__init__(
            dialog_id or Info_questionnaires.__name__
        )

        # Armazenando a classe de diálogo
        self.index = index_leaning

        # Variável para ter acesso ao dados do estudante
        self.student = student

        # Emojis usados no texto do perfil
        # Rosto sorridente
        self.emoji_username = "\U0001F60B"
        # Estrela cadente
        self.emoji_score = "\U0001F320"
        # Um braço forte
        self.emoji_achiviment = "\U0001F4AA"
        # Gráfico subindo
        self.emoji_ammout_index_awnsers = "\U0001F4C8"
        # Um livro
        self.emoji_learning = "\U0001F4D5"
        # Emojis para mostrar o nível do estudante
        self.map_emoji_level = {
            "Iniciante": "\U0001F619",  # É um emoji mandando beijinho
            "Prodígio": "\U0001F600",  # É um emoji sorridente
            "Destaque": "\U0001F60E",  # É um emoji usando óculos escuro
            "Estrela": "\U0001F31F",  # É uma estrela
            "Cientista da Computação": "\U0001F4BB",  # É um computador
            "Orgulho de Turing": "\U0001F496",  # É um coração
        }

        # Diálogos usados nessa classe
        self.show_profile = WaterfallDialog("show_profile", [self.show_student_profile])
        self.index_questions = WaterfallDialog(
            "index_questions",
            [
                self.ask_ammount_of_questions,
                self.take_ammount_of_questions,
                self.end_questions,
            ],
        )

        self.add_dialog(TextPrompt(TextPrompt.__name__))
        self.add_dialog(NumberPrompt(NumberPrompt.__name__))
        self.add_dialog(self.index.index_questions)
        self.add_dialog(self.show_profile)
        self.add_dialog(self.index_questions)

    async def show_student_profile(
        self, step_context: WaterfallStepContext
    ) -> DialogTurnResult:
        msg = f"{self.emoji_username} Username: {self.student.user_name}\n\nNível: {self.student.level}"

        # Detectando o emoticon para o level
        if self.student.level[-1].isnumeric():
            cpy_level = self.student.level.rstrip(self.student.level[-1])
            cpy_level = cpy_level.rstrip(cpy_level[-1])
        else:
            cpy_level = self.student.level

        msg += f"{self.map_emoji_level[cpy_level]}\n\n{self.emoji_score} Score: {self.student.score}\n\n{self.emoji_achiviment} Conquistas:\n\n"

        if len(self.student.achivmments) != 0:
            for x in range(0, len(self.student.achivmments)):
                msg += self.student.achivmments[x] + "\n\n"
            msg += "\n\n"
        else:
            msg += "Nenhuma\n\n"

        # Chamando a rota do perfil de aprendizado do estudante
        profile = requests.get(
            f"https://ontosearch.azurewebsites.net/v1/students/profile/{self.student.id}",
            headers=self.student.token,
        )
        profileJ = profile.json()

        # Verificando se deu algum problema ao chamar a rota
        if profile.status_code != 200:
            # Se o token expirou
            if profile.status_code == 401:
                if not self.student.refresh_token():
                    await step_context._turn_context.send_activity(
                        "Tempo de acesso expirado, entre novamente na sua conta"
                    )
                    return await step_context.end_dialog()
                else:
                    await step_context._turn_context.send_activity(
                        "Acesso renovado, tente chamar essa função novamente"
                    )
            else:
                await step_context._turn_context.send_activity(f"{profileJ['msg']}")
                return await step_context.replace_dialog(WaterfallDialog.__name__)
        msg += f"{self.emoji_ammout_index_awnsers} Quantidade de questões do índice respondidas: {self.student.answered_questions_index}\n\n"
        msg += f"{self.emoji_learning} Perfil de aprendizado:\n\n"
        prof = str(profileJ["data"]["profile"])
        prof = prof.replace("{", "")
        prof = prof.replace("}", "")

        types_activitty = ["input", "understanding", "perception", "processing"]
        type_learning: str
        porcent: float

        map_index = {"input": "Entrada", "understanding": "Organização", "perception": "Percepção", "processing": "Processamento",
                     "Sequential": "Sequencial", "Sensing": "Sensitivo", "Intuitive": "Intuitivo", "ActiveProcessing": "Ativo", "Reflective": "Reflexivo"}
        """
        Entrada: Visual (prefere imagens e diagramas) e Verbal (prefere escrita e explicações
        comentadas);
        2. Organização: Sequencial (aprende com passos incrementais) e Global (pensamento
        holístico);
        3. Percepção: Sensitivo (concreto e prático) e Intuitivo (conceitual e inovador);
        4. Processamento: Ativo (gosta de trabalhar em grupo) e Relexivo (pensa sobre seu
        aprendizado e gosta de trabalhar sozinho).
        """

        for x in types_activitty:
            type_learning = profileJ["data"]["profile"][x][0]
            porcent = profileJ["data"]["profile"][x][1]
            msg += f"\t{map_index.get(x, x)}: { map_index.get(type_learning, type_learning)}: {porcent}%\n\n"

        await step_context._turn_context.send_activity(msg)

        return await step_context.replace_dialog(WaterfallDialog.__name__)

    async def ask_ammount_of_questions(
        self, step_context: WaterfallStepContext
    ) -> DialogTurnResult:
        return await step_context.prompt(
            NumberPrompt.__name__,
            PromptOptions(
                prompt=MessageFactory.text("Digite quantas questões deseja responder!")
            ),
        )

    async def take_ammount_of_questions(
        self, step_context: WaterfallStepContext
    ) -> DialogTurnResult:
        ammount = int(step_context._turn_context.activity.text)
        self.index.student = self.student

        # Se ele já respondeu tudo
        if self.student.answered_questions_index >= 44:
            await step_context._turn_context.send_activity(
                "Você já respondeu todas as questões"
            )
            return step_context.end_dialog()

        # Tratamento para valores invalidos
        if ammount <= 0:
            await step_context._turn_context.send_activity(
                f"Não há como responder {ammount} questões!"
            )
            return await step_context.replace_dialog(self.index_questions.id)

        elif (44 - self.student.answered_questions_index) < ammount:
            answered = self.student.answered_questions_index
            rest = 44 - answered
            await step_context._turn_context.send_activity(
                f"{self.student.user_name} Você já respondeu {answered} questões, restam {rest}. Tente um valor menor ou igual ao citado!"
            )
            return await step_context.replace_dialog(self.index_questions.id)

        # Tratamento para valores invalidos
        elif ammount > 44:
            await step_context._turn_context.send_activity(
                "O questionário possui apenas 44 questões, não há como ultrapassar esse valor!"
            )
            return await step_context.replace_dialog(self.index_questions.id)

        self.index.set_vars(ammount, True)

        return await step_context.begin_dialog(self.index.index_questions.id)

    async def end_questions(
        self, step_context: WaterfallStepContext
    ) -> DialogTurnResult:
        return await step_context.replace_dialog(WaterfallDialog.__name__)
