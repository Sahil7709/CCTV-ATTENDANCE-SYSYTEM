from pydantic import BaseModel


class CameraInfo(BaseModel):
    id: int
    name: str
    source_type: str
    active: bool
    connected: bool
