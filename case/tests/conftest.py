import pytest

from typecase import params


@pytest.fixture
def p():
    return params.load()
