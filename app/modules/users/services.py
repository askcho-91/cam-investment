from uuid import UUID, uuid4

from app.modules.auth.services import create_user as auth_create_user
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.models import AccountDeletionRequest, User
from app.modules.users.schemas import (
    AccountDeletionRequestCreate,
    CreateUserSchema,
    UpdateUserSchema,
)
from app.core.dependencies import db_dependency


async def create_user(user_data: CreateUserSchema, db: db_dependency):
    """Creates a new user in the database and authentication system."""
    # Create user in the authentication system
    auth_user_id = None
    try:
        auth_user = await auth_create_user(
            email=user_data.email, password=user_data.password
        )

        if not auth_user:
            raise Exception("Failed to create user")
        auth_user_id = auth_user.id

        # Create user in the database
        new_user = User(
            email=user_data.email,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            auth_user_id=auth_user_id,
        )

        db.add(new_user)
        await db.commit()

        await db.refresh(new_user)

        return new_user
    except Exception as e:
        raise Exception(f"{str(e)}")


async def update_user(
    user: User, user_data: UpdateUserSchema, db: db_dependency
) -> User:
    result = await db.execute(select(User).where(User.id == user.id))
    stored_user = result.scalar_one_or_none()
    if not stored_user:
        raise ValueError("User not found")

    changes = user_data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(stored_user, field, value.strip())

    await db.commit()
    await db.refresh(stored_user)
    return stored_user


async def create_account_deletion_request(
    user: User, request_data: AccountDeletionRequestCreate, db: db_dependency
) -> AccountDeletionRequest:
    requester_id = UUID(str(user.id))
    existing = await db.execute(
        select(AccountDeletionRequest)
        .where(
            AccountDeletionRequest.requester_id_snapshot == requester_id,
            AccountDeletionRequest.status == "requested",
        )
        .order_by(AccountDeletionRequest.created_at.desc())
        .limit(1)
    )
    pending_request = existing.scalar_one_or_none()
    if pending_request:
        return pending_request

    request = AccountDeletionRequest(
        id=uuid4(),
        requester_user_id=requester_id,
        requester_id_snapshot=requester_id,
        reason=request_data.reason.strip() if request_data.reason else None,
        status="requested",
    )
    db.add(request)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        existing = await db.execute(
            select(AccountDeletionRequest)
            .where(
                AccountDeletionRequest.requester_id_snapshot == requester_id,
                AccountDeletionRequest.status == "requested",
            )
            .order_by(AccountDeletionRequest.created_at.desc())
            .limit(1)
        )
        pending_request = existing.scalar_one_or_none()
        if pending_request:
            return pending_request
        raise

    await db.refresh(request)
    return request
