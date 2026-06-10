from fastapi import HTTPException, status
from passlib.context import CryptContext
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, create_refresh_token, decode_token
from app.models.user import User
from app.schemas.auth import LoginRequest, RefreshTokenRequest, RegisterRequest, TokenPair

password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def register(self, payload: RegisterRequest) -> User:
        """Register a new user account.

        This method owns the registration business rules:
        1. Check whether the email or phone already exists.
        2. Hash the plain password before writing anything to MySQL.
        3. Create the user and commit the transaction.

        JWT issuance belongs to the login endpoint, so register returns public user data only.
        """
        existing_user = self._find_existing_user(payload)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="account_already_registered",
            )

        user = User(
            email=str(payload.email) if payload.email else None,
            phone=payload.phone,
            display_name=payload.display_name,
            password_hash=password_context.hash(payload.password),
        )

        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def login(self, payload: LoginRequest) -> TokenPair:
        """Authenticate a user and issue JWT tokens.

        The login account can be either email or phone. We deliberately return the
        same error for missing account and wrong password so attackers cannot use
        this endpoint to enumerate registered users.
        """
        user = self._find_user_by_account(str(payload.account))
        if not user or not user.is_active:
            raise self._invalid_credentials()

        if not password_context.verify(payload.password, user.password_hash):
            raise self._invalid_credentials()

        return TokenPair(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
            token_type="bearer",
        )

    def refresh(self, payload: RefreshTokenRequest) -> TokenPair:
        """Exchange a valid refresh token for a new token pair.

        This first version uses stateless JWT refresh tokens. It still checks that
        the token is a refresh token and that the user still exists and is active.
        A later endpoint can add a MySQL refresh token table for revocation/logout.
        """
        try:
            token_payload = decode_token(payload.refresh_token, expected_type="refresh")
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(exc),
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc

        user = self.get_user_by_id(str(token_payload["sub"]))
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="user_not_found_or_inactive",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return TokenPair(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
            token_type="bearer",
        )

    def get_user_by_id(self, user_id: str) -> User | None:
        """Load a user by primary key for authenticated routes."""
        return self.db.get(User, user_id)

    def _find_existing_user(self, payload: RegisterRequest) -> User | None:
        """Find an existing account by email or phone.

        Email and phone are optional, but the schema guarantees that at least one is present.
        We build conditions dynamically to avoid adding None comparisons into SQL.
        """
        conditions = []
        if payload.email:
            conditions.append(User.email == str(payload.email))
        if payload.phone:
            conditions.append(User.phone == payload.phone)

        statement = select(User).where(or_(*conditions))
        return self.db.scalar(statement)

    def _find_user_by_account(self, account: str) -> User | None:
        """Find a user by email or phone for the login endpoint."""
        statement = select(User).where(or_(User.email == account, User.phone == account))
        return self.db.scalar(statement)

    def _invalid_credentials(self) -> HTTPException:
        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid_credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
