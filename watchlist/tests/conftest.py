import factory
import pytest
from django.contrib.auth import get_user_model


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = get_user_model()

    username = factory.Sequence(lambda number: f"watchlist-user-{number}")


@pytest.fixture
def owner():
    return UserFactory()


@pytest.fixture
def other_owner():
    return UserFactory()


@pytest.fixture
def authenticated_client(client, owner):
    client.force_login(owner)
    return client
