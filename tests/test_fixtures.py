import pytest


@pytest.fixture
def sample_workspace_name():
    return "Test Workspace"

def test_workspace_name(sample_workspace_name):
    assert sample_workspace_name == "Test Workspace"