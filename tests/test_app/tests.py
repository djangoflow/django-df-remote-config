import pytest
from django.test import Client
from django.urls import reverse
from rest_framework.test import APIClient

from df_remote_config.models import ConfigAttribute, ConfigPart
from df_remote_config.settings import api_settings

pytestmark = pytest.mark.django_db


def test_new_legal_part_uses_schema_defaults(client: APIClient) -> None:
    ConfigPart.objects.create(name="legal")

    response = client.get("/api/v1/remote-config/?part=legal")

    assert response.json()["part"] == {"terms_of_service": "", "privacy_policy": ""}


def test_admin_adds_legal_part_with_defaults(admin_client: Client) -> None:
    response = admin_client.post(
        reverse("admin:df_remote_config_configpart_add"),
        {"name": "legal", "sequence": 1000},
    )

    assert response.status_code == 302
    assert ConfigPart.objects.get().json == {
        "terms_of_service": "",
        "privacy_policy": "",
    }


def test_app_launch_defaults_are_independent() -> None:
    first = ConfigPart.objects.create(name="app_launch")
    second = ConfigPart.objects.create(name="app_launch")

    first.json["app_version"]["latest"] = "1.2.0"
    assert second.json == {"app_version": {"required": "0.0.0", "latest": "0.0.0"}}


def test_custom_schema_does_not_inherit_built_in_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(
        api_settings.PARTS["legal"], "SCHEMA", "df_remote_config.schema.DEFAULT_SCHEMA"
    )
    assert ConfigPart.objects.create(name="legal").json == {}


def test_explicit_empty_json_and_later_edits_are_preserved() -> None:
    part = ConfigPart.objects.create(name="legal", json={})
    part.refresh_from_db()
    assert part.json == {}

    part = ConfigPart.objects.create(name="legal")
    part.json = {}
    part.save()
    part.refresh_from_db()
    assert part.json == {}


def test_defaults_follow_a_name_set_before_save() -> None:
    part = ConfigPart()
    part.name = "legal"
    part.save()
    assert part.json == {"terms_of_service": "", "privacy_policy": ""}


def test_json_assigned_before_first_save_takes_precedence() -> None:
    part = ConfigPart()
    part.name = "legal"
    part.json = {}
    part.save()
    assert part.json == {}


def test_remote_config_returns_200(client: APIClient) -> None:
    ConfigPart.objects.create(name="legal", json={"message": "test"})

    response = client.get("/api/v1/remote-config/?part=legal")

    assert response.status_code == 200
    assert response.json()["part"] == {"message": "test"}


@pytest.mark.parametrize(
    "part_name,attribute_name,attribute_value,search_value,is_success",
    [
        ("legal", "param", "test1", "test1", True),
        ("legal", "param", "test1", "test2", False),
    ],
)
def test_remote_config_attribute_filtering(
    part_name: str,
    attribute_name: str,
    attribute_value: str,
    search_value: str,
    is_success: bool,
    client: APIClient,
) -> None:
    data = {"message": "test"}
    part = ConfigPart.objects.create(name=part_name, json=data)
    attr = ConfigAttribute.objects.create(name=attribute_name, value=attribute_value)
    part.attributes.add(attr)

    response = client.get(
        "/api/v1/remote-config/",
        {
            "part": part_name,
            attribute_name: search_value,
        },
    )

    if is_success:
        assert response.status_code == 200
        assert response.json()["part"] == data
    else:
        assert response.status_code == 404
