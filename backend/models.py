from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class CreateUserRequest(BaseModel):
    username: str
    password: str
    role: str = "user"


class ApiConfigUpdate(BaseModel):
    provider: str
    api_key: str = ""
    api_base_url: str = ""
    model_name: str


class ChatMessage(BaseModel):
    content: str


class ChatRequest(BaseModel):
    message: str
