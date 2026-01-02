import json
import os.path

from typing import List
from botbuilder.core import(
    ConversationState,
    MessageFactory,
    UserState,
    TurnContext,
    CardFactory
)
from botbuilder.dialogs import Dialog
from botbuilder.schema import Attachment, ChannelAccount,HeroCard,CardImage
from helpers.dialog_helper import DialogHelper

from .dialog_bot import DialogBot

class DialogAndWelcomeBot(DialogBot):
    def __init__(
        self, 
        conversation_state: ConversationState,
        user_state: UserState,
        dialog: Dialog,
    ):
        super(DialogAndWelcomeBot, self).__init__(
            conversation_state, user_state, dialog,
        )

    async def on_members_added_activity(
        self, members_added: List[ChannelAccount], turn_context: TurnContext
    ):

        cardAtt = self.create_hero_card()
        msg_activity = MessageFactory.attachment(cardAtt)
        await turn_context.send_activity(msg_activity)
        await DialogHelper.run_dialog(
            self.dialog,
            turn_context,
            self.conversation_state.create_property("DialogState")
        )

    def create_hero_card(self) -> Attachment:
        herocard = HeroCard(title=f"Olá, sou a Anya, sua assistente pessoal de estudos!", text="Sou capaz de reponder dúvidas e ensinar novos conceitos.",
        images=[CardImage(url="https://i.imgur.com/Rb7TCQR.png")])
        return CardFactory.hero_card(herocard)
