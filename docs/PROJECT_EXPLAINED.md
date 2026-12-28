# The Project Explained

A plain-English guide to this codebase. It assumes no prior knowledge: every
technical word is explained the first time it appears.

**Contents**

1. [What the project does](#1-what-the-project-does)
2. [The technologies, one line each](#2-the-technologies-one-line-each)
3. [What each folder and file does](#3-what-each-folder-and-file-does)
4. [Five diagrams](#4-five-diagrams)
5. [One real example, click to database and back](#5-one-real-example-click-to-database-and-back)
6. [The seven AI tools](#6-the-seven-ai-tools)
7. [Running it on Windows](#7-running-it-on-windows)
8. [Ten interview questions](#8-ten-interview-questions)

---

## 1. What the project does

### The people

A **pharmaceutical field representative** ("rep") is someone employed by a
medicine company to visit doctors. They explain what a drug does, share research,
hand over free samples, and answer questions.

A **Healthcare Professional**, shortened to **HCP** throughout this project, is
one of those doctors. The words "HCP" and "doctor" mean the same thing here.

### The problem

A rep might see six doctors a day. Afterwards, somebody needs to know:

- Who did you see, and when?
- What did you talk about?
- How did they react — were they interested, or not?
- What did you promise to do next?

If that only lives in the rep's head, it is lost. If writing it down takes
fifteen minutes of form-filling per visit, it does not get written down either.

### The solution

This app gives the rep two ways to record a visit, and they share one database:

1. **A form.** Fields for the doctor, date, topics, sentiment, follow-ups.
   Precise, and good when you know exactly what to enter.
2. **An AI chat.** The rep types what happened in ordinary language — *"Met Dr.
   Sharma today, discussed CardioMax Phase III data, she was very receptive"* —
   and an AI assistant works out the doctor, the date, the type of meeting and
   the sentiment, then saves it.

The AI can also answer questions about what is already stored: *"How is Dr. Mehta
responding to our product?"*

### A word you will see everywhere: sentiment

**Sentiment** is how the doctor seemed about the product. This project uses three
values: **Positive**, **Neutral**, **Negative**. It drives the follow-up advice —
a positive visit calls for building on momentum, a negative one for answering
objections.

---

## 2. The technologies, one line each

A **library** is code someone else wrote that you use in your own project. A
**framework** is a library that also decides the overall shape of your code.

### Frontend — the part that runs in the browser

| Technology | Why it is here |
|---|---|
| **React** | A library for building user interfaces out of reusable pieces called *components*, so the screen updates automatically when data changes. |
| **Redux Toolkit** | Keeps all the app's data in one central place (the *store*), so the form, the chat and the history list all see the same thing. |
| **Vite** | The development server and build tool: it serves the app while you work and bundles it into small files for release. |
| **Axios** | Sends HTTP requests to the backend. HTTP is the language browsers and servers use to talk. |
| **Vitest + React Testing Library** | Run the frontend tests, clicking buttons the way a user would and checking what appears. |

### Backend — the part that runs on the server

| Technology | Why it is here |
|---|---|
| **Python** | The programming language the server is written in. |
| **FastAPI** | A web framework: it turns Python functions into URLs the frontend can call, and writes the API documentation automatically. |
| **SQLAlchemy** | An *ORM* (Object-Relational Mapper) — it lets you work with database rows as ordinary Python objects instead of writing SQL by hand. |
| **Pydantic** | Checks that incoming data is the right shape before any of our code touches it. A bad date is rejected here, not three layers deeper. |
| **SQLite** | A database that is a single file on disk. Nothing to install, perfect for local development. |
| **MySQL** | A full database server, for when several people use the app at once. The project supports both. |
| **pytest** | Runs the backend tests. |

### The AI part

| Technology | Why it is here |
|---|---|
| **LLM (Large Language Model)** | An AI trained on text that can read and write language. This project uses one to understand what the rep typed. |
| **Groq** | The company whose service runs the LLM for us. We send text over the internet and get text back. |
| **LangChain** | A toolkit for talking to LLMs — it standardises prompts, messages and tools so swapping models is easy. |
| **LangGraph** | Built on LangChain. It organises the AI as a *graph*: a set of steps with rules about which step runs next. That is what lets the AI use tools and then carry on. |

### Two more terms

- **API (Application Programming Interface)** — the set of URLs the backend
  offers, for example `/api/interactions`. The frontend is a *client* of this API.
- **Endpoint** — one of those URLs together with a method (`GET` to read,
  `POST` to create, `PUT` to change, `DELETE` to remove).

---

## 3. What each folder and file does

### `backend/`

| File | What it does |
|---|---|
| `main.py` | Starts the FastAPI app, connects the three routers, and serves `/api/health`. The entry point. |
| `database.py` | Creates the *engine*, the object that holds the connection to the database. It reads `DATABASE_URL` and chooses the right settings for SQLite or MySQL. |
| `models.py` | Defines the database tables as Python classes: `HCP`, `Interaction`, `Product`. |
| `schemas.py` | Defines what valid incoming and outgoing data looks like, and rejects anything else. All validation lives here. |
| `seed.py` | Fills an empty database with eight sample doctors, eight products and two interactions, so the app is not blank on first run. |
| `requirements.txt` | The list of Python packages and their exact versions. |
| `pytest.ini` | Settings for the test runner. |
| `.env` | **Your secrets** — the Groq key. Never committed to git. |
| `.env.example` | A copy with the values blanked out, showing what `.env` should contain. |

### `backend/agent/` — the AI

| File | What it does |
|---|---|
| `graph.py` | Builds the LangGraph graph and writes the *system prompt* — the standing instructions the AI gets before every conversation. Today's date is inserted here. |
| `tools.py` | The seven things the AI can actually do. A *tool* is a normal Python function the AI is allowed to call. |
| `llm.py` | One place to create the Groq client. Reads `GROQ_MODEL`, and offers `complete()`, which returns `None` instead of crashing if the AI is unreachable. |
| `hcp_matching.py` | Decides which doctor a typed name refers to. Explained in question 3 below. |

### `backend/routers/` — the endpoints

| File | What it does |
|---|---|
| `interactions.py` | Create, read, update, delete interactions, plus the follow-up suggestions endpoint. |
| `hcps.py` | List, search, create and fetch doctors. |
| `chat.py` | The single endpoint the chat panel talks to. Hands the message to the agent and returns its reply. |

### `frontend/src/`

| File | What it does |
|---|---|
| `main.jsx` | Starts React and wraps the app in the Redux store. |
| `App.jsx` | The top-level component; renders the one screen. |
| `index.css` | The *design tokens* — colours, spacing and font sizes defined once as CSS variables and reused everywhere. |
| `api/client.js` | The one configured Axios instance. Every request in the app goes through it, so the backend address is set in exactly one place. |
| `app/store.js` | Assembles the Redux store from the three slices. |

A **slice** is one section of the store plus the code that changes it.

| Slice | Holds |
|---|---|
| `features/interaction/interactionSlice.js` | The form contents, the saved interactions, the doctor list, the AI suggestions, and the success/error messages. |
| `features/chat/chatSlice.js` | The chat messages and whether the AI is currently typing. |
| `features/health/healthSlice.js` | Whether the backend is up and the AI is configured — the badge in the header. |

| Component | Renders |
|---|---|
| `components/LogInteractionScreen.jsx` | The whole page: header, status badge, toast messages, the two panels, the history. |
| `components/InteractionForm.jsx` | The left panel: the form, voice notes, and the AI follow-up chips. |
| `components/ChatPanel.jsx` | The right panel: the conversation with the AI. |
| `components/SentimentSelector.jsx` | The three emoji buttons. |
| `components/InteractionHistory.jsx` | The cards at the bottom, with Edit and Delete. |

A **toast** is the small message that slides in to say "Interaction logged
successfully!" and disappears after a few seconds.

---

## 4. Five diagrams

These use **Mermaid**, a way of writing diagrams as text. GitHub and VS Code
draw them automatically.

### 4.1 The whole system

```mermaid
flowchart LR
    U[Rep's browser] --> F[React app]
    F --> A[FastAPI backend]
    A --> D[(Database)]
    A --> G[LangGraph agent]
    G --> L[Groq LLM]
    G --> D
```

The agent reaches the database directly, because its tools read and write records
themselves.

### 4.2 Saving through the form

```mermaid
flowchart TD
    A[Rep fills the form] --> B{Doctor chosen<br/>from the list?}
    B -- No --> C[Show: choose a doctor]
    B -- Yes --> D[POST /api/interactions]
    D --> E{Valid data?}
    E -- No --> F[422 naming the bad field]
    E -- Yes --> G[Save row, return it<br/>with the doctor attached]
    G --> H[New card appears]
```

### 4.3 Saving through the AI chat

```mermaid
flowchart TD
    A[Rep types what happened] --> B[POST /api/chat]
    B --> C[Agent reads it,<br/>today's date included]
    C --> D[Agent calls log_interaction]
    D --> E{Which doctor?}
    E -- One match --> F[Save the interaction]
    E -- Several, or none --> G[Ask the rep,<br/>save nothing yet]
    F --> H[Confirmation in the chat]
```

### 4.4 How the AI picks a tool

```mermaid
flowchart TD
    A[Message arrives] --> B[agent node:<br/>LLM reads it]
    B --> C{Did it ask<br/>for a tool?}
    C -- No --> D[Reply to the rep. END]
    C -- Yes --> E[tools node:<br/>run the tool]
    E --> F[Result goes back<br/>to the agent]
    F --> B
```

The loop matters: after a tool runs, the AI sees the result and may call another
tool, or write its answer. Nothing hard-codes which tool handles which question —
the model chooses, based on the tool descriptions in `tools.py`.

### 4.5 The database tables

```mermaid
erDiagram
    HCP ||--o{ INTERACTION : has
    HCP {
        int id PK
        string name
        string specialty
        string institution
        string territory
        string tier
    }
    INTERACTION {
        int id PK
        int hcp_id FK
        string interaction_type
        string date
        string sentiment
        text topics_discussed
    }
    PRODUCT {
        int id PK
        string name
        string category
    }
```

`PK` is the **primary key**, the column that uniquely identifies a row. `FK` is a
**foreign key**, a column pointing at another table's primary key — `hcp_id` says
which doctor an interaction belongs to. The `||--o{` means *one doctor has many
interactions*.

---

## 5. One real example, click to database and back

The rep picks Dr. Priya Sharma, types "CardioMax dosing in elderly patients",
chooses Positive, and clicks **Log Interaction**. Here is every step.

**1. The click.** `InteractionForm.jsx` runs `handleSubmit`. It first checks
`formData.hcp_id`. This is the doctor's database id, and it is set *only* by
picking from the dropdown. If the rep typed a name without selecting it, the id
is empty and the form stops with a message. Here it is `1`, so it continues.

**2. Dispatching.** The component calls
`dispatch(createInteraction(payload))`. **Dispatch** means "send this action to
the Redux store". `createInteraction` is a **thunk** — an action that performs
an asynchronous job (here, a network request) before updating the store.

**3. The request.** The thunk calls `apiClient.post('/interactions', payload)`.
Axios sends:

```http
POST /api/interactions
{"hcp_id": 1, "interaction_type": "Meeting", "date": "2026-12-28",
 "time": "22:20", "topics_discussed": "CardioMax dosing in elderly patients",
 "sentiment": "Positive"}
```

In development the address is just `/api/...`, and Vite forwards it to port 8000.

**4. Validation.** FastAPI matches the URL to `create_interaction` in
`routers/interactions.py`, and first builds an `InteractionCreate` from the JSON.
That is `schemas.py` doing its job: the date must parse as a real calendar date,
the time must be a real time, the type must be one of the five allowed, the
sentiment one of the three. If any check fails the function never runs and the
browser gets **422** with the offending field named.

**5. The doctor check.** The function looks up HCP 1. If there were no such
doctor it would return **404**.

**6. Writing the row.** `Interaction(**data.model_dump())` turns the validated
data into an ORM object; `db.add` and `db.commit` write it. SQLAlchemy issues the
SQL — roughly `INSERT INTO interactions (hcp_id, interaction_type, ...) VALUES (...)`.
SQLite assigns `id = 3`.

**7. The response.** The endpoint returns the interaction *with its doctor
attached* — `response_model=InteractionWithHCP`. That detail matters: without it
the browser would have an `hcp_id` of 1 and no name, and the new card would read
"HCP #1" instead of "Dr. Priya Sharma". Status **201 Created**.

**8. Back in Redux.** The thunk resolves, and the `createInteraction.fulfilled`
reducer runs: it puts the new record at the front of `interactions`, sets the
success message, and replaces `formData` with a blank form — a blank form whose
date is recalculated *now*, in the rep's own timezone.

**9. Re-rendering.** React sees the store changed. `InteractionHistory` draws a
new card, reading `interaction.hcp.name` — "Dr. Priya Sharma". `LogInteractionScreen`
shows the toast and starts a five-second timer to clear it. The form is empty and
ready for the next visit.

Total elapsed time: well under a second.

---

## 6. The seven AI tools

Each tool is a Python function in `agent/tools.py` with a description. The AI
reads those descriptions and decides which to call. It never sees the database
directly — only what the tools return.

### 1. `log_interaction` — save a new visit

> *"Met Dr. Sharma today, discussed CardioMax Phase III data, she was very
> receptive — positive sentiment."*

Works out the doctor, type, date, topics and sentiment, and saves the record.
It asks rather than guessing when the doctor is unclear.

### 2. `edit_interaction` — change a saved visit

> *"Update interaction 2 — change sentiment to Negative and add that he
> requested more samples."*

Changes only the fields mentioned, and reports the old and new values.

### 3. `suggest_followups` — what to do next

> *"Suggest follow-up actions for interaction 1."*

Sends the real interaction to the LLM and asks for three to five specific tasks.
If the LLM is unreachable, it falls back to a fixed list chosen by sentiment, and
says so.

### 4. `get_hcp_insights` — the doctor's profile

> *"Show insights for Dr. Rajesh Mehta."*

Profile, how many interactions, an engagement score, and the sentiment breakdown.

### 5. `search_hcp` — find doctors

> *"Search the CRM for HCPs in the Delhi NCR territory."*

Searches name, specialty, institution or territory, with each doctor's
interaction count.

### 6. `get_hcp_history` — every past visit

> *"Show me my interaction history with Dr. Priya Sharma."*

A pure database read, newest first. No AI involved in producing the list.

### 7. `analyze_hcp_sentiment` — the trend

> *"How is Dr. Priya Sharma responding to our product overall?"*

Scores each visit (Positive +1, Neutral 0, Negative −1), compares the average of
the earlier half against the later half, and reports **improving**, **declining**
or **stable** — so one bad meeting among many does not flip the verdict. The LLM
then explains the trend and suggests an approach for the next visit.

---

## 7. Running it on Windows

### Step 1 — Install the prerequisites

- **Python 3.11 or newer** from [python.org](https://www.python.org/downloads/).
  On the first screen, tick **"Add Python to PATH"**.
- **Node.js 18 or newer** from [nodejs.org](https://nodejs.org/) — the LTS build.

Check both in a new PowerShell window:

```powershell
python --version
```

```powershell
node --version
```

### Step 2 — Get a Groq API key

Sign up at [console.groq.com](https://console.groq.com/keys) and create a key. It
starts with `gsk_`. Keep it private — it is tied to your account.

### Step 3 — Set up the backend

```powershell
cd backend
```

```powershell
python -m venv venv
```

A **virtual environment** is a private copy of Python for this project, so its
packages cannot clash with anything else on your machine.

```powershell
.\venv\Scripts\Activate.ps1
```

Your prompt now starts with `(venv)`.

```powershell
pip install -r requirements.txt
```

```powershell
copy .env.example .env
```

Open `backend\.env` in a text editor and replace `your_groq_api_key_here` with
your real key. Save.

```powershell
python seed.py
```

```powershell
uvicorn main:app --reload --port 8000
```

Leave this window running. Visit <http://localhost:8000/docs> to see the API.

### Step 4 — Set up the frontend

Open a **second** PowerShell window:

```powershell
cd frontend
```

```powershell
npm install
```

```powershell
npm run dev
```

Open <http://localhost:5173>.

### Step 5 — Check it works

The badge at the top right should read **AI Agent Active** in green. Type
*"Show insights for Dr. Rajesh Mehta"* into the chat and press Enter.

### Common errors and fixes

| What you see | What it means | Fix |
|---|---|---|
| `'python' is not recognized` | Python is not on your PATH. | Reinstall and tick "Add Python to PATH", then open a new window. |
| `cannot be loaded because running scripts is disabled` | PowerShell blocks the activate script. | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, answer Y, and try again. |
| Badge reads **AI Key Missing** | The key in `.env` is missing or still the placeholder. | Edit `backend\.env`, then restart uvicorn — `.env` is only read at startup. |
| Badge reads **Backend Offline** | The backend is not running, or not on port 8000. | Check the first PowerShell window for errors. |
| `model_decommissioned` in the chat | Groq retired the model. | Set `GROQ_MODEL` in `.env` to a current tool-calling model from Groq's docs. |
| `[WinError 10048] only one usage of each socket address` | Port 8000 is already in use. | Close the other server, or use `--port 8001` and set `VITE_API_BASE_URL=http://localhost:8001/api`. |
| `npm install` fails on a permissions error | Antivirus or OneDrive is locking `node_modules`. | Close your editor, delete `node_modules`, and try again. |
| The page loads but no data appears | The backend is down, or CORS is blocking. | Press F12, open the Network tab, reload, and look for failed requests. |
| `ModuleNotFoundError: No module named 'fastapi'` | The virtual environment is not active. | Run `.\venv\Scripts\Activate.ps1` — look for `(venv)` in the prompt. |

---

## 8. Ten interview questions

**1. Why LangGraph rather than calling the LLM directly?**
A single call cannot *do* anything — it only produces text. Logging a visit needs
the model to decide a tool is required, the tool to run, the model to see the
result, and possibly another tool after that. LangGraph expresses that as a graph
with a loop between an agent node and a tool node, and its `MemorySaver`
checkpointer keeps each conversation's state between requests.

**2. How does the agent decide which tool to use?**
It does not use keyword rules. Each tool's name, arguments and docstring are sent
to the model as a tool definition, and the model replies with a structured
request to call one. The docstrings are therefore functional code, not comments —
rewording one changes the agent's behaviour.

**3. How do you avoid creating duplicate doctor records?**
The original code matched with `LIKE '%Dr. Sharma%'`, which never matches
"Dr. Priya Sharma", so a duplicate was created silently. `agent/hcp_matching.py`
now tries four tiers in order — exact, exact after stripping titles and
punctuation, every query word present in the stored name, then substring — and
stops at the first tier with hits. It returns *all* matches of that tier, so when
two Sharmas match the tool returns `needs_clarification` and the agent asks which
one. With no match it returns `needs_confirmation` and will not create a doctor
until the user confirms.

**4. The chat endpoint is `async`, yet the agent call is synchronous. Why is that
a problem, and how is it solved?**
An `async` function runs on the event loop, a single thread handling every
request. A blocking call inside it — the LangGraph run, which waits seconds on
Groq — stops every other request, not just that one. The fix is
`await asyncio.to_thread(agent.invoke, ...)`, which moves the blocking work to a
worker thread and leaves the loop free.

**5. Why does the response only contain the current turn's tool calls?**
The checkpointer returns the entire conversation, so looping over
`result["messages"]` reported every tool call ever made in that session — the
same interaction data was attached to every later reply, and the UI refreshed
needlessly. The endpoint now records how many messages existed before the call
and slices the list from there.

**6. Where does validation live, and why there?**
In `schemas.py`, as Pydantic validators. FastAPI runs them before the endpoint
function, so invalid data never reaches the business logic and the client gets a
422 naming the field. One subtlety: responses use `InteractionFields`, which has
no validators, because a row already in the database must always be readable even
if it predates a rule.

**7. How does the same code run on both SQLite and MySQL?**
Everything goes through SQLAlchemy, and the connection string comes from
`DATABASE_URL`. The catch was `check_same_thread`, a SQLite-only argument that
was passed unconditionally and made any MySQL connection fail.
`build_engine_kwargs()` now returns that for SQLite and `pool_pre_ping` plus
`pool_recycle` for MySQL — the latter because MySQL drops idle connections.

**8. What happens when Groq is down?**
Nothing that reads data breaks. `agent/llm.py`'s `complete()` catches every
exception and returns `None`, and each caller has a deterministic fallback:
follow-ups fall back to a sentiment-specific list, the summary to a plain
restatement of the fields, the sentiment analysis to advice based on the computed
trend. Responses carry `source: "llm"` or `"fallback"`, and the UI says when the
suggestions are the standard ones. The chat endpoint itself, which genuinely
needs the model, returns 502 — or 503 when no key is configured.

**9. How are the tests kept away from the real database and the real LLM?**
`tests/conftest.py` sets `DATABASE_URL` to a temporary SQLite file *before* the
app is imported, so the engine is built against it and `backend/crm_hcp.db` is
never opened; a test asserts this. Each test gets a freshly created schema. The
LLM is mocked two ways: `complete` is patched for the tools, and the whole agent
is replaced by a stub for the chat endpoint, so the 112 tests need no API key and
make no network call.

**10. The UI bug you are proudest of fixing?**
Selecting a doctor stored their `hcp_id`, but typing in the box afterwards only
updated the displayed name. The stale id survived, so an interaction could be
saved against a doctor the rep was not even looking at — a wrong clinical record
with no visible symptom. The fix is a `setHcpName` reducer that clears `hcp_id`
on every keystroke, which makes the invalid state unrepresentable: an id is
present only when it came from an explicit selection. Both a reducer test and a
component test cover it.
