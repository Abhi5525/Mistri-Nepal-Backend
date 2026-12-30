from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.models.timestamp_mixin import TimestampMixin
from app.core.db.database import Base
from app.modules.booking.models import Booking

if TYPE_CHECKING:
    from app.modules.auth.models import Role
    from app.modules.file.models import File 
    from app.modules.professional_applications.models import ProfessionalApplication
    from app.modules.professionals.models import ProfessionalProfile

class User(Base, TimestampMixin):
    __tablename__ = "user"

    id: Mapped[str] = mapped_column(String(13), primary_key=True, index=True)

    phone_number: Mapped[str] = mapped_column(
        String(10), unique=True, index=True, nullable=False
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=True
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    fcm_token: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # 🔥 Direct profile image reference (instead of filtering files by type)
    profile_image_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("file.file_id", ondelete="SET NULL"), nullable=True
    )

    # 🔥 Foreign key to Role (one role per user)
    role_id: Mapped[str] = mapped_column(
        ForeignKey("role.id"), nullable=False
    )

    # 🔥 Relationship (many users → one role)
    role: Mapped["Role"] = relationship(back_populates="users")
    files: Mapped[list["File"]] = relationship(
        back_populates="user", foreign_keys="[File.user_id]"
    )
    profile_image: Mapped[Optional["File"]] = relationship(
        foreign_keys=[profile_image_id]
    )
    professional_application: Mapped[Optional["ProfessionalApplication"]] = relationship(
        "ProfessionalApplication",
        back_populates="user",
        uselist=False,
        foreign_keys="[ProfessionalApplication.user_id]",
    )
    professional_profile: Mapped[Optional["ProfessionalProfile"]] = relationship(
        back_populates="user", uselist=False
    )
    bookings: Mapped[list["Booking"]] = relationship(
        "Booking",
        back_populates="booked_by",
    )
    
    last_login: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    def __repr__(self):
        return (
            f"<User(id={self.id}, phone_number='{self.phone_number}', "
            f"email='{self.email}', full_name='{self.full_name}')>"
        )