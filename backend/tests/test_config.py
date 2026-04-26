import os
from config import settings

def test_directories_exist():
    assert os.path.exists(settings.upload_dir)
    assert os.path.exists(settings.cache_dir)
    assert os.path.exists(os.path.dirname(settings.db_path))