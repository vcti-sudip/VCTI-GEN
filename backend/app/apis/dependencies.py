from typing import Annotated

from fastapi import Depends

from app.core.config import get_settings


SettingsDep = Annotated[object, Depends(get_settings)]
