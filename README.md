# linguachat
This is my course project

This is my course project

# LinguaChat 🌍💬

**Learn languages. Connect with people.**

LinguaChat is a multilingual language-exchange web app. It matches people who can teach each other their languages and gives them one place to chat, call and build vocabulary.

## Goal

Knowing a language and using it are different things: many learners study grammar but have no one to practise with. LinguaChat pairs complementary learners. For example, a Kazakh speaker learning English is matched with an English speaker who wants to learn Kazakh, so both benefit from the same conversation.

## How it works

1. **Sign up** with a username and email.
2. **Fill in your profile:** native language, languages you speak or are learning (with A1–C2 levels for the latter), interests and learning goal.
3. **Find partners.** Users are ranked by compatibility and can be filtered by language, role, level and text.
4. **Connect:** send a friend request or start a chat.
5. **Practise** through text, voice messages, video calls and screen sharing.
6. **Remember new words:** look them up, save them and review them with flashcards and quizzes.

## Features

- **Partner matching** based on languages and shared interests.
- **Real-time chat** over WebSockets, with a typing indicator, unread counters and a polling fallback.
- **Voice messages** recorded in the browser.
- **Video calls and screen sharing** using WebRTC.
- **Dictionary and translator** with translations into your native language, transcription, meaning and examples. A word selected in a chat message is explained in context when an AI key is configured.
- **Personal vocabulary** with progress statistics, flashcards and test mode.
- **Profiles and friends:** avatar, banner, friend requests.
- **Trilingual interface:** Kazakh, Russian and English.
- **Admin panel** for users, languages, chats and saved words.

### Matching algorithm

| Condition | Points |
|---|---|
| Partner speaks a language you are learning | +3 per language |
| Partner is learning a language you speak | +3 per language |
| Both of the above (a two-way exchange) | +3 bonus |
| Shared interest | +1 each |

Partners with higher scores are listed first.

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, Django 5.1 |
| Real time | Django Channels, Daphne, Redis 7 |
| Database | PostgreSQL 16 (Docker) or SQLite (local) |
| Frontend | HTML, CSS, client-side logic written in Python via [Brython](https://brython.info) |
| Calls | WebRTC |
| Translation | Google Translate, with MyMemory as a fallback |
| AI explanations (optional) | Google Gemini, OpenAI or Anthropic Claude |
| Deployment | Docker, Docker Compose |

## Getting started

### Option 1: Docker (recommended)

Requires [Docker Desktop](https://www.docker.com/products/docker-desktop/). Run inside the project folder:

```bash
docker compose up --build
```

Open **http://localhost:8000**. Database setup and demo data are loaded automatically.

To stop, press `Ctrl+C` and run `docker compose down`. Use `docker compose down -v` to also delete the database.

### Option 2: Local Python

Requires Python 3.12. PostgreSQL and Redis are not needed in this mode.

```bash
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS / Linux (use instead of the line above)

pip install -r requirements.txt
python manage.py migrate
python manage.py seed_languages
python manage.py seed_demo
python manage.py runserver
```

Open **http://127.0.0.1:8000**.

> The default interface language is Kazakh. If your browser does not switch it automatically, choose **ENG** in the language menu.

## Demo accounts

| Role | Login | Password |
|---|---|---|
| User | `aruzhan` | `demo12345` |
| User | `john` | `demo12345` |
| Administrator (`/admin/`) | `admin` | `admin12345` |

Other demo users: `anna`, `carlos`, `minji`, `yuki`, `dana`, `liam`, `aigerim`, `mehmet`, `sofia`, `lucas` (same password).

These credentials are for local demonstration only.

## Two-minute tour

1. Log in as `aruzhan` and open the partner search to see ranked matches.
2. In a second browser (or a private window), log in as `john`.
3. Open the chat between them on both sides and exchange messages. They appear without reloading.
4. Start a video call from the chat page. Both users must have the chat open.
5. Select a word in a message to translate it, then save it to the vocabulary.
6. Open the learning tools and try the flashcards.

## Optional: AI explanations

Basic translation works without any API key. To enable AI explanations:

1. Copy `.env.example` to `.env`.
2. Add one key: `GEMINI_API_KEY` ([free key](https://aistudio.google.com/apikey)), `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`.
3. Restart the app.

## Tests

```bash
python manage.py test
```

## Project structure

```
config/      settings, URL routing, ASGI (HTTP + WebSocket)
core/        home, privacy and terms pages
accounts/    registration, profiles, friends, matching
chat/        conversations, messages, WebSocket consumer
learning/    dictionary, vocabulary, practice, AI integration
templates/   HTML templates
static/      CSS, browser-side Python, Brython runtime
locale/      interface translations
```

## Current limitations

- The provided setup runs Django's development server in debug mode. Production use needs its own secret key and passwords, `DEBUG` turned off, and proper serving of static and media files.
- Video calls use a public STUN server only. Some strict networks need a TURN server (`WEBRTC_ICE_SERVERS` in `.env`).
- Camera, microphone and screen sharing work only on `localhost` or over HTTPS.
- Translation relies on external services, so it needs an internet connection. Looked-up text is sent to those services.
