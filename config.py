import os
from dotenv import load_dotenv

load_dotenv()

class DefaultConfig:
    PORT = int(os.environ.get("PORT", 3978))

    # Bot Framework
    APP_ID = os.environ.get("MicrosoftAppId")
    APP_PASSWORD = os.environ.get("MicrosoftAppPassword")

    # LUIS
    LUIS_APP_URL = os.environ.get("LUIS_APP_URL")
    LUIS_SUBSCRIPTION_KEY = os.environ.get("LUIS_SUBSCRIPTION_KEY")
    LUIS_VERBOSE = os.environ.get("LUIS_VERBOSE")
    LUIS_SHOW_ALL_INTENTS = os.environ.get("LUIS_SHOW_ALL_INTENTS")
    LUIS_LOG = os.environ.get("LUIS_LOG")


    LUIS_APP_URL = f"{LUIS_APP_URL}&verbose={LUIS_VERBOSE}&show-all-intents={LUIS_SHOW_ALL_INTENTS}&log={LUIS_LOG}&subscription-key={LUIS_SUBSCRIPTION_KEY}&query="