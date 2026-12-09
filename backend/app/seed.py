import asyncio

from sqlalchemy import select

from .config import settings
from .database import Base, SessionLocal, engine
from .models import Room, User
from .security import hash_password

DEFAULT_ROOMS = [
    ("Ағылшын: күнделікті әңгіме", "en", "A2",
     "Таңертеңгі жоспар, тамақ, жұмыс — қарапайым тақырыптар"),
    ("English: travel and culture", "en", "B1",
     "Саяхат, әдет-ғұрып, қызықты жерлер туралы"),
    ("Орысша сөйлесейік", "ru", "A2", "Орыс тілін жаңа бастағандарға арналған бөлме"),
    ("Deutsch für Anfänger", "de", "A1", "Алғашқы сөздер мен қарапайым сұрақтар"),
    ("Türkçe sohbet", "tr", "A2", "Түрік тілінде еркін сөйлесу"),
    ("한국어 연습", "ko", "A1", "Корей тілі: танысу және сәлемдесу"),
    ("Қазақша әңгіме клубы", "kk", "A1",
     "Қазақ тілін үйреніп жатқандарға арналған бөлме"),
]

DEMO_USERS = [
    ("aigerim", "Айгерім", "kk", "en", "B1",
     "Ағылшын тілін үйреніп жатырмын, саяхатты жақсы көремін"),
    ("john", "John", "en", "kk", "A2", "I live in Almaty and want to learn Kazakh"),
    ("sarah", "Sarah", "en", "ru", "B1", "Teacher from London, learning Russian"),
    ("madina", "Мадина", "kk", "ru", "B1", ""),
    ("sergey", "Сергей", "ru", "kk", "A1", "Қазақ тілін жаңа бастадым"),
]


async def init_db() -> None:
    for _ in range(20):
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            break
        except Exception:  # дерекқор әлі іске қосылып жатыр
            await asyncio.sleep(2)
    else:
        raise RuntimeError("Дерекқорға қосыла алмадым")

    async with SessionLocal() as db:
        admin = await db.scalar(select(User).where(User.username == settings.ADMIN_USERNAME))
        if admin is None:
            db.add(
                User(
                    username=settings.ADMIN_USERNAME,
                    display_name="Әкімші",
                    password_hash=hash_password(settings.ADMIN_PASSWORD),
                    native_lang="kk",
                    learning_lang="en",
                    level="B2",
                    is_admin=True,
                )
            )
        if await db.scalar(select(Room.id).limit(1)) is None:
            for name, lang, level, desc in DEFAULT_ROOMS:
                db.add(Room(name=name, language=lang,
                       level=level, description=desc))
        if settings.SEED_DEMO and await db.scalar(select(User.id).where(User.username == "aigerim")) is None:
            demo_hash = hash_password("demo123")
            for username, display, native, learning, level, bio in DEMO_USERS:
                db.add(
                    User(
                        username=username,
                        display_name=display,
                        password_hash=demo_hash,
                        native_lang=native,
                        learning_lang=learning,
                        level=level,
                        bio=bio,
                    )
                )
        await db.commit()
