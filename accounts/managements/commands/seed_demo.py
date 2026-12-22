"""
Қорғауға арналған демо деректер:
  python manage.py seed_demo
Барлық демо пайдаланушылардың құпиясөзі: demo12345
"""
from datetime import date, timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import FriendRequest, Language, UserLanguage
from chat.models import Conversation, Message
from learning.models import SavedWord

User = get_user_model()
PASSWORD = "demo12345"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin12345"

DEMO_USERS = [
    {
        "username": "aruzhan", "full_name": "Аружан Серікова", "country": "Қазақстан, Астана", "gender": "female",
        "birth": date(2005, 4, 12), "occupation": "Студент, IT колледжі", "goal": "study",
        "native": "kk", "bio": "Ағылшын және неміс тілдерін үйреніп жүрмін. Болашақта Германияда оқығым келеді. Саяхаттағанды жақсы көремін!",
        "interests": "саяхат, кітап оқу, музыка", "topics": "технология, кино, саяхат",
        "availability": "Кешкі 19:00–22:00", "style": "text", "telegram": "@aruzhan_s", "instagram": "@aruzhan.travel",
        "langs": [("en", "learning", "B2"), ("de", "learning", "A2"), ("ru", "speaks", "C1")],
    },
    {
        "username": "john", "full_name": "John Miller", "country": "UK, London", "gender": "male",
        "birth": date(1998, 9, 3), "occupation": "Software developer", "goal": "travel",
        "native": "en", "bio": "Hi! I'm learning Kazakh because I want to travel around Central Asia next summer.",
        "interests": "саяхат, футбол, тарих", "topics": "travel, history, football",
        "availability": "Weekends", "style": "voice", "telegram": "@john_m",
        "langs": [("kk", "learning", "A2"), ("ru", "learning", "B1")],
    },
    {
        "username": "anna", "full_name": "Anna Schmidt", "country": "Germany, Berlin", "gender": "female",
        "birth": date(2001, 1, 22), "occupation": "Studentin, TU Berlin", "goal": "culture",
        "native": "de", "bio": "Ich lerne Englisch und Russisch. Let's practice together!",
        "interests": "музыка, кино, спорт", "topics": "music, movies, sport",
        "availability": "Evenings (CET)", "style": "video", "instagram": "@anna.berlin",
        "langs": [("en", "speaks", "C1"), ("ru", "learning", "A2"), ("kk", "learning", "A1")],
    },
    {
        "username": "carlos", "full_name": "Carlos García", "country": "Spain, Madrid", "gender": "male",
        "birth": date(1996, 6, 14), "occupation": "Chef", "goal": "career",
        "native": "es", "bio": "Estudio inglés y chino. Me gusta cocinar y viajar.",
        "interests": "тамақ дайындау, музыка, саяхат", "topics": "food, travel",
        "availability": "Mornings", "style": "any",
        "langs": [("en", "learning", "B1"), ("zh", "learning", "A1")],
    },
    {
        "username": "minji", "full_name": "Kim Min-ji", "country": "South Korea, Seoul", "gender": "female",
        "birth": date(2003, 11, 2), "occupation": "University student", "goal": "exam",
        "native": "ko", "bio": "안녕하세요! I'm preparing for IELTS and want to learn Russian.",
        "interests": "k-pop, кітап оқу, сурет салу", "topics": "k-pop, books, art",
        "availability": "After 20:00 KST", "style": "text", "instagram": "@minji.draws",
        "langs": [("en", "learning", "B2"), ("ru", "learning", "A1")],
    },
    {
        "username": "yuki", "full_name": "Yuki Tanaka", "country": "Japan, Tokyo", "gender": "female",
        "birth": date(2000, 3, 30), "occupation": "Photographer", "goal": "friends",
        "native": "ja", "bio": "日本語を教えます。I'm learning English and Kazakh.",
        "interests": "аниме, саяхат, фотография", "topics": "anime, photography",
        "availability": "Weekends", "style": "voice",
        "langs": [("en", "learning", "B1"), ("kk", "learning", "A1")],
    },
    {
        "username": "dana", "full_name": "Дана Ахметова", "country": "Қазақстан, Алматы", "gender": "female",
        "birth": date(1999, 8, 19), "occupation": "Маркетолог", "goal": "travel",
        "native": "kk", "bio": "Француз тілін үйреніп жүрмін, ағылшынша еркін сөйлеймін. Парижге баруды армандаймын!",
        "interests": "кино, кітап оқу, йога", "topics": "кино, сән, психология",
        "availability": "Кешкі уақыт", "style": "video", "telegram": "@dana_a",
        "langs": [("fr", "learning", "A2"), ("en", "speaks", "C1"), ("ru", "speaks", "C2")],
    },
    {
        "username": "liam", "full_name": "Liam Walker", "country": "Canada, Toronto", "gender": "male",
        "birth": date(1997, 12, 5), "occupation": "Teacher", "goal": "culture",
        "native": "en", "bio": "English teacher. Learning Spanish and Kazakh for fun 🙂",
        "interests": "кітап оқу, саяхат, хоккей", "topics": "education, books",
        "availability": "Evenings (EST)", "style": "video",
        "langs": [("es", "learning", "B1"), ("kk", "learning", "A1"), ("fr", "speaks", "B2")],
    },
    {
        "username": "aigerim", "full_name": "Айгерім Нұрланқызы", "country": "Қазақстан, Шымкент", "gender": "female",
        "birth": date(2004, 5, 9), "occupation": "Студент, филология", "goal": "culture",
        "native": "kk", "bio": "Корей тілі мен мәдениетіне қызығамын. Ағылшынша да жақсы сөйлеймін.",
        "interests": "k-pop, сурет салу, музыка", "topics": "корей драмалары, музыка",
        "availability": "Кез келген уақытта", "style": "text", "instagram": "@aigerim.nk",
        "langs": [("ko", "learning", "A2"), ("en", "speaks", "B2"), ("ru", "speaks", "C1")],
    },
    {
        "username": "mehmet", "full_name": "Mehmet Yılmaz", "country": "Türkiye, İstanbul", "gender": "male",
        "birth": date(1995, 2, 17), "occupation": "Engineer", "goal": "career",
        "native": "tr", "bio": "Merhaba! Learning English for work and Kazakh because it's similar to Turkish.",
        "interests": "футбол, саяхат, тарих", "topics": "engineering, football",
        "availability": "Weekends", "style": "any",
        "langs": [("en", "learning", "B2"), ("kk", "learning", "A1")],
    },
    {
        "username": "sofia", "full_name": "Sofia Rossi", "country": "Italia, Roma", "gender": "female",
        "birth": date(2002, 7, 25), "occupation": "Studentessa", "goal": "friends",
        "native": "it", "bio": "Ciao! I love languages and meeting people from different countries.",
        "interests": "музыка, тамақ дайындау, кино", "topics": "food, music, art",
        "availability": "Evenings", "style": "text", "instagram": "@sofia.roma",
        "langs": [("en", "learning", "B1"), ("ru", "learning", "A1")],
    },
    {
        "username": "lucas", "full_name": "Lucas Martin", "country": "France, Paris", "gender": "male",
        "birth": date(1999, 10, 11), "occupation": "Designer", "goal": "travel",
        "native": "fr", "bio": "Bonjour! Je peux t'aider avec le français. I'm learning English and Russian.",
        "interests": "дизайн, саяхат, кино", "topics": "design, cinema",
        "availability": "After 18:00 CET", "style": "voice",
        "langs": [("en", "learning", "B2"), ("ru", "learning", "A2")],
    },
]


class Command(BaseCommand):
    help = "Демо пайдаланушылар, чат, достар және сөздік деректерін жасайды"

    def handle(self, *args, **options):
        call_command("seed_languages")
        langs = {lang.code: lang for lang in Language.objects.all()}
        users = {}

        for data in DEMO_USERS:
            user, created = User.objects.get_or_create(
                username=data["username"], defaults={"email": f"{data['username']}@linguachat.kz"}
            )
            if created:
                user.set_password(PASSWORD)
                user.save()
            profile = user.profile
            profile.full_name = data["full_name"]
            profile.country = data["country"]
            profile.gender = data["gender"]
            profile.birth_date = data["birth"]
            profile.occupation = data["occupation"]
            profile.learning_goal = data["goal"]
            profile.native_language = langs[data["native"]]
            profile.bio = data["bio"]
            profile.interests = data["interests"]
            profile.favorite_topics = data["topics"]
            profile.availability = data["availability"]
            profile.chat_style = data["style"]
            profile.telegram = data.get("telegram", "")
            profile.instagram = data.get("instagram", "")
            profile.save()
            for code, kind, level in data["langs"]:
                UserLanguage.objects.update_or_create(
                    user=user, language=langs[code], defaults={"kind": kind, "level": level if kind == "learning" else ""}
                )
            users[data["username"]] = user

        # Чат
        aruzhan, john = users["aruzhan"], users["john"]
        conversation = Conversation.get_or_create_direct(aruzhan, john)
        if not conversation.messages.exists():
            now = timezone.now()
            dialog = [
                (john, "Hi Aruzhan! I saw you're learning English. I'm learning Kazakh 🙂"),
                (aruzhan, "Hi John! Great! Сәлем! Қалайсың?"),
                (john, "Жақсымын, рахмет! How do you say 'travel' in Kazakh?"),
                (aruzhan, "Саяхат 🙂 And how do you say 'кітап' in English?"),
                (john, "Book! By the way, my trip to Almaty was absolutely breathtaking."),
                (john, "Let's practice every evening?"),
            ]
            for index, (author, text) in enumerate(dialog):
                msg = Message.objects.create(
                    conversation=conversation,
                    author=author,
                    text=text,
                    created_at=now - timedelta(minutes=(len(dialog) - index) * 3),
                )
            conversation.updated_at = msg.created_at
            conversation.save(update_fields=["updated_at"])

        # Достар
        friendships = [
            ("john", "aruzhan", FriendRequest.ACCEPTED),
            ("aruzhan", "dana", FriendRequest.ACCEPTED),
            ("aigerim", "aruzhan", FriendRequest.ACCEPTED),
            ("anna", "aruzhan", FriendRequest.PENDING),   # Аружанға келген сұраныс
            ("mehmet", "aruzhan", FriendRequest.PENDING),
            ("aruzhan", "liam", FriendRequest.PENDING),   # Аружан жіберген сұраныс
            ("john", "liam", FriendRequest.ACCEPTED),
            ("minji", "aigerim", FriendRequest.ACCEPTED),
            ("yuki", "john", FriendRequest.ACCEPTED),
        ]
        for a, b, status in friendships:
            FriendRequest.objects.get_or_create(
                from_user=users[a], to_user=users[b],
                defaults={"status": status, "responded_at": timezone.now() if status != FriendRequest.PENDING else None},
            )

        # Сөздік
        words = [
            ("en", "travel", "/ˈtræv.əl/", "саяхат", "I love to travel with friends.", "Мен достарыммен саяхаттағанды жақсы көремін."),
            ("en", "book", "/bʊk/", "кітап", "This book is very interesting.", "Бұл кітап өте қызықты."),
            ("en", "friendship", "/ˈfrend.ʃɪp/", "достық", "Friendship is important.", "Достық — маңызды."),
            ("en", "improve", "/ɪmˈpruːv/", "жетілдіру", "I want to improve my English.", "Мен ағылшын тілімді жетілдіргім келеді."),
            ("de", "Haus", "[haʊ̯s]", "үй", "Das Haus ist groß.", "Үй үлкен."),
            ("de", "danke", "[ˈdaŋkə]", "рахмет", "Danke schön!", "Көп рахмет!"),
        ]
        for code, word, transcription, translation, example, example_tr in words:
            SavedWord.objects.get_or_create(
                user=aruzhan, word=word,
                defaults={
                    "language": langs[code], "translation": translation, "transcription": transcription,
                    "example": example, "examples": [{"text": example, "translation": example_tr}],
                },
            )

        # Фотолар (accounts/demo_photos бумасынан)
        call_command("demo_photos")

        # Демо әкімші тек жергілікті (DEBUG) режимде: белгілі құпиясөз нақты серверге түспеуі керек
        if settings.DEBUG and not User.objects.filter(username=ADMIN_USERNAME).exists():
            User.objects.create_superuser(ADMIN_USERNAME, "admin@linguachat.kz", ADMIN_PASSWORD)
            self.stdout.write(f"Әкімші: {ADMIN_USERNAME} / {ADMIN_PASSWORD} → /admin/")

        self.stdout.write(self.style.SUCCESS(f"Демо деректер дайын. Құпиясөз: {PASSWORD}"))
