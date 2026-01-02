# AnyaBot – Conversational Agent for ConRec

**AnyaBot** is the conversational interface of the **ConRec** learning recommendation ecosystem.  
It interacts directly with students, retrieves recommendations, asks gamified questions, collects feedback, and manages dialog flows based on educational data and student profiles.

AnyaBot is built using:

- **Python 3.10**
- **BotBuilder SDK (Python)**
- **aiohttp (async web server)**
- **Jinja2 (templates)**
- **Custom dialog management**
- **LUIS (Language Understanding, optional)**

It connects to:
- **OntoSearch API** → semantic information, ILS profile, concept metadata  
- **LORS API** → recommendations, gamification, LO retrieval  
- **LUIS App** → language understanding (optional)

---

## Overview

AnyaBot performs:

- Natural dialog with students  
- Answering questions about concepts, topics, or Learning Objects  
- Asking assessment questions (gamification module)  
- Providing feedback (positive, corrective, motivational)  
- Administering the ILS (Index of Learning Styles) questionnaire  
- Storing logs and interaction data via LORS  

It acts as the **front-end conversational layer** of the ConRec architecture.

---

## Project Structure

```
anyabot/
├── bots/
│   ├── __init__.py
│   ├── dialog_and_welcome_bot.py     # Main conversation wrapper
│   └── dialog_bot.py                 # Core BotBuilder logic
│
├── dialogs/
│   ├── operations/                   # Specialized dialog operations
│   │   ├── conversation_op.py
│   │   ├── hello_goodbye.py
│   │   ├── emotional.py
│   │   ├── feedback.py
│   │   ├── info_questionnaires.py
│   │   └── index_learn_styles_dialog.py
│   ├── __init__.py
│   └── main_dialog.py                # Main DM controlling all flows
│
├── helper_classes_and_vars/
│   ├── Gamification.py               # Gamification logic helper
│   ├── jokes.py                      # Chatbot humor module
│   ├── Student.py                    # Student info holder
│   └── __init__.py
│
├── helpers/
│   ├── activity_helper.py            # Logs, activity patterns
│   ├── dialog_helper.py              # Shared dialog utilities
│   └── __init__.py
│
├── models/
│   └── users.py                      # Bot user models
│
├── templates/
│   └── index.html                    # Optional chatbot UI (web)
│
├── app.py                            # Main server entry point (aiohttp)
├── adapter_with_error_handler.py     # Adapter with exception handling
├── luisApp.py                        # LUIS integration module
├── config.py                         # Environment variables
├── image_bot.png                     # Bot avatar
├── requirements.txt
└── README.md
```

---

# Running AnyaBot

## 1. Clone the repository

```bash
git clone https://github.com/clarivando/anyabot
cd anyabot
```

---

## 2. Create and Activate a Virtual Environment

```bash
python -m venv .venv
```

Activate it:

- **Windows**
  ```bash
  .venv\Scripts\activate
  ```
- **Linux/macOS**
  ```bash
  source .venv/bin/activate
  ```

---

## 3. Update the installation tools:

**Important (Windows)**: Updating pip, setuptools, and wheel avoids compilation errors with native dependencies.

```bash
python -m pip install --upgrade pip setuptools wheel
```

## 4. Install Dependencies

```bash
pip install -r requirements.txt
```

---

## 5. Environment Configuration

AnyaBot uses environment variables loaded via `python-dotenv`.

## 5.1 Environment Configuration

Copy the example file:

```bash
cp .env.example .env
```
(or manually create .env on Windows)

## 5.2 `.env.example` (versioned, no secrets)

```
# Bot Framework
MicrosoftAppId=
MicrosoftAppPassword=
PORT=3978

# LUIS (optional)
LUIS_APP_URL=
LUIS_SUBSCRIPTION_KEY=

# LUIS behavior flags (recommended)
LUIS_VERBOSE=true
LUIS_SHOW_ALL_INTENTS=true
LUIS_LOG=true
```
> For development and model training, you may set the LUIS flags to `true`.
> In production environments, all flags should remain `false` for performance
> and privacy reasons.

---

## 6. Start the Chatbot Server

```bash
python app.py
```

The bot will run on:

```
http://localhost:<PORT>
```

(default is 3978)

---

# AnyaBot – Documentation

## Main Endpoints

### 1. Bot Messaging Endpoint

```
POST /api/messages
```

This is the endpoint consumed by:

- Bot Framework Emulator  
- Web chat page  
- External systems (if integrated)

### 2. Optional Web UI

If enabled in `app.py`:

```
GET /
```

serves `templates/index.html`.

---

## Dialog Architecture

The bot uses a hierarchical dialog structure:

### **MainDialog**
- Entry point for all conversations

### **Operations**
- **IndexLearningStylesDialog** → administers ILS questionnaire  
- **ConversationOp** → general conversation (knowledge queries, concept questions)  
- **Hello_Goodbye** → greetings  
- **Emotional** → motivational and emotional support  
- **Feedback** → asks for chatbot/user feedback  
- **Info_questionnaires** → explains how assessments work  
- **Learning** → learning-process-related interactions  

### **Gamification**
- Handles XP, rewards, student progress

### **Student**
- Maintains student data throughout the session

---

## Integration with ConRec

AnyaBot communicates with:

### **LORS API**
- Fetch Learning Object recommendations  
- Submit answers to gamification questions  
- Send chatbot logs and feedback  
- Retrieve student progress  

### **OntoSearch API**
- Retrieve ontology-based concept information  
- Fetch ILS profile data  
- Get enriched definitions from the semantic layer  

### **LUIS (optional)**
- Interprets natural language intents  
- Maps utterances to dialog flows  

---

## Example Request (Bot Framework Emulator)

```json
POST http://localhost:3978/api/messages
Content-Type: application/json

{
  "type": "message",
  "text": "What is a function in programming?",
  "from": { "id": "user1" },
  "recipient": { "id": "anyabot" }
}
```

---

## LUIS Integration (`luisApp.py`)

The module:

```python
def getLuisResponse(query):
    url = CONFIG.LUIS_APP_URL + '"' + query + '"'
    response = requests.get(url)
    return response.json()
```

Used for:
- Intent recognition  
- Natural language classification  

If LUIS is disabled, ensure functions fail gracefully.

---

## Citation

If you use this work, please cite:

**BELIZÁRIO JÚNIOR, C. F. et al**. ConRec: An Ontology-Based Recommender System for Concept Coverage in Education Enhanced with a Gamified Chatbot Interface. In: Simpósio Brasileiro de Informática na Educação (SBIE). SBC, 2025. p. 1121-1132.  
https://sol.sbc.org.br/index.php/sbie/article/view/38491

---

## License

This project is released under the **MIT License**.
