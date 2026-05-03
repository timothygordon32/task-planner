import os
import pytest
from dotenv import load_dotenv


@pytest.fixture(scope="session")
def api_key():
    load_dotenv()
    key = os.getenv("TODOIST_API_KEY")
    if not key:
        pytest.skip("TODOIST_API_KEY not set in .env")
    return key
