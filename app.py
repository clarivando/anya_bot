from http import HTTPStatus
from aiohttp import web
from aiohttp.web import Request, Response, json_response

from botbuilder.core import(
    BotFrameworkAdapterSettings,
    ConversationState,
    MemoryStorage,
    UserState,
)
from botbuilder.core.integration import aiohttp_error_middleware
from botbuilder.schema import Activity

from config import DefaultConfig
from dialogs import MainDialog
from bots import DialogAndWelcomeBot

from adapter_with_error_handler import AdapterWithErrorHandler

from dialogs.operations.index_learn_styles_dialog import IndexLearningStylesDialog
from dialogs.operations.conversation_op import ConversationOp
from dialogs.operations.hello_goodbye import Hello_Goodbye
from dialogs.operations.info_questionnaires import Info_questionnaires
from dialogs.operations.feedback import Feedback
from dialogs.operations.emotional import Emotional
from dialogs.operations.learning import Learning 
from helper_classes_and_vars.Student import Student

import jinja2
import aiohttp_jinja2
import os

CONFIG = DefaultConfig()

SETTINGS = BotFrameworkAdapterSettings(CONFIG.APP_ID, CONFIG.APP_PASSWORD)

MEMORY = MemoryStorage()
USER_STATE = UserState(MEMORY)
CONVERSATION_STATE = ConversationState(MEMORY)

#create adapter
ADAPTER = AdapterWithErrorHandler(SETTINGS, CONVERSATION_STATE)

#Variável para ter acesso ao dados do estudante
student = Student()

INDEXLEARNINGSTYLES_DIALOG = IndexLearningStylesDialog(student=student)
EMOTIONAL = Emotional(student=student)
FEEDBACK = Feedback(student=student)
HELLOW_GOODBYE = Hello_Goodbye(student=student)
INFO_QUESTIONNAIRES = Info_questionnaires(student=student, index_leaning=INDEXLEARNINGSTYLES_DIALOG)
LEARNING = Learning(student=student)

CONVERSATION_AD = ConversationOp(student=student, emotional=EMOTIONAL, feedback=FEEDBACK, hello_goodbye=HELLOW_GOODBYE, info_quests=INFO_QUESTIONNAIRES, learning=LEARNING)


DIALOG = MainDialog(INDEXLEARNINGSTYLES_DIALOG, CONVERSATION_AD, student)
BOT = DialogAndWelcomeBot(CONVERSATION_STATE, USER_STATE, DIALOG)


#Rota para a pagina web com tela do chatbot
#https://bot-luis-webapp.azurewebsites.net/
async def index_html(req: Request) -> Response:
    context = {}
    response = aiohttp_jinja2.render_template("index.html", req, context=context)
    return response


#Listen for incoming requests on /api/messages.
async def messages(req: Request)-> Response:
    #Main bor message handler.
    if "application/json" in req.headers["Content-Type"]:
        body = await req.json()
    else:
        return Response(status=HTTPStatus.UNSUPPORTED_MEDIA_TYPE)

    activity = Activity().deserialize(body)
    auth_header = req.headers["Authorization"] if "Authorization" in req.headers else ""
  
    response = await ADAPTER.process_activity(activity, auth_header, BOT.on_turn)
    if response:
        return json_response(data=response.body, status=response.status)

    return Response(status = HTTPStatus.OK)

def init_func(argv):
    APP =  web.Application(middlewares = [aiohttp_error_middleware])

    aiohttp_jinja2.setup(
    APP, loader=jinja2.FileSystemLoader(os.path.join(os.getcwd(), "templates")))

    #APP.add_routes([web.get("/", index_html), web.post("/api/messages", messages)])
    APP.add_routes([web.post("/api/messages", messages)])
    return APP

if __name__ == "__main__":
    APP = init_func(None)

    try:
        web.run_app(APP, host = "localhost", port = CONFIG.PORT)
    except Exception as error:
        raise error
