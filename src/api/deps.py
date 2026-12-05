from enum import Enum
from pydantic import BaseModel
from ingestion.config import Settings
from fastapi import HTTPException, Header

class Role(str, Enum):
    CUSTOMER = "customer"
    RECEPTIONIST = "receptionist"

class PermissionCard(BaseModel):  
    role: Role                     
    stores: list[str]              
    tools: list[str]              


def check_token_valid(x_token: str) -> bool:
    return x_token == Settings.RECEPTIONIST_TOKEN



def get_permission_card(x_token: str | None = Header(default=None)) -> PermissionCard:
    if not x_token:
        return PermissionCard(
            role=Role.CUSTOMER, 
            stores=["user_store"], 
            tools=["vector_search", "check_price", "check_availability", "book_appointment"]
        )
    if check_token_valid(x_token):
        return PermissionCard(
            role=Role.RECEPTIONIST, 
            stores=["receptionist_store", "user_store"], 
            tools=["vector_search", "lookup_appointment", "check_price"]
        )

    raise HTTPException(status_code=401, detail="Invalid token")

if __name__ == "__main__":
    print(get_permission_card())
