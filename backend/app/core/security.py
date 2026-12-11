from passlib.context import CryptContext
from app.core.security import hash_password, verify_password

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

h = hash_password("test123")
print(h)  # a long scrambled string, different every time you run this
print(verify_password("test123", h))   # True
print(verify_password("wrong", h))     # False