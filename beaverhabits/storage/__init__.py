from beaverhabits.storage.images import FileImageStorage
from beaverhabits.storage.local import LocalStorage
from beaverhabits.storage.session_memory import SessionDictStorage

session_storage = SessionDictStorage()
local_storage = LocalStorage()
image_storage = FileImageStorage()
