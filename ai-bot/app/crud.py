from sqlalchemy.future import select
from app.models import User, FileRecord
from app.auth import hash_password

async def get_user_by_username(db, username: str):
    result = await db.execute(select(User).filter(User.username == username))
    return result.scalars().first()

async def create_user(db, username: str, password: str):
    user = User(username=username, hashed_password=hash_password(password))
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user

async def save_file_record(db, user_id, original, cleaned, steps):
    record = FileRecord(user_id=user_id, original_filename=original, cleaned_filename=cleaned, cleaning_steps=str(steps))
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record

async def get_history(db, user_id):
    result = await db.execute(select(FileRecord).filter(FileRecord.user_id == user_id))
    return result.scalars().all()
