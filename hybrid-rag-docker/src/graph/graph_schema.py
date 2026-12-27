from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# Allowed entity types
EntityType = Literal[
    "Scheme",
    "Crop",
    "Location",
    "Benefit",
    "Eligibility",
    "Authority",
    "Beneficiary",
    "Equipment"
]


# Allowed relationship types
RelationshipType = Literal[
    "SUPPORTS",
    "AVAILABLE_IN",
    "EXCLUDES_LOCATION",
    "PROVIDES",
    "HAS_ELIGIBILITY",
    "CONTACT",
    "TARGETS",
    "SUPPORTS_EQUIPMENT"
]


class Entity(BaseModel):

    model_config = ConfigDict(extra="forbid")

    local_id: str = Field(
        description="Unique temporary identifier within this extraction"
    )

    name: str = Field(
        description="Explicit entity name found in the source"
    )

    entity_type: EntityType

    description: str = Field(
        description="Source-supported information about the entity"
    )

    evidence: str = Field(
        description="Exact supporting text copied from the chunk"
    )


class Relationship(BaseModel):

    model_config = ConfigDict(extra="forbid")

    source_id: str = Field(
        description="Temporary ID of the source entity"
    )

    target_id: str = Field(
        description="Temporary ID of the destination entity"
    )

    relationship_type: RelationshipType

    evidence: str = Field(
        description="Exact supporting text copied from the chunk"
    )


class GraphExtraction(BaseModel):

    model_config = ConfigDict(extra="forbid")

    entities: list[Entity]

    relationships: list[Relationship]