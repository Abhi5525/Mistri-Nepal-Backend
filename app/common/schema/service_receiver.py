from pydantic import BaseModel, Field


class ServiceReceiver(BaseModel):
    """Basic information about whom the booking is being made for."""

    name: str = Field(
        ..., min_length=1, description="Name of the person receiving the service"
    )
    address: str = Field(
        ..., min_length=1, description="Address of the person receiving the service"
    )
    relationship: str = Field(
        ...,
        min_length=1,
        description=(
            "Relationship of the booker with the service receiver "
            "(e.g. Self, Mother, Tenant)"
        ),
    )
