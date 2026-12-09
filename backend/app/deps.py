from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from .database import get_db
from .models import User
from .security import decode_token

bearer = HTTPBearer(auto_error=False)


async def user_from_token(db: AsyncSession, token: str) -> User | None:
    user_id = decode_token(token)
    if user_id is None:
        return None
    return await db.get(User, user_id)


async def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    if creds is None:
        raise HTTPException(401, "Кіру қажет")
    user = await user_from_token(db, creds.credentials)
    if user is None:
        raise HTTPException(401, "Токен жарамсыз немесе мерзімі аяқталған")
    return user


async def require_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(403, "Тек әкімшіге рұқсат етілген")
    return user