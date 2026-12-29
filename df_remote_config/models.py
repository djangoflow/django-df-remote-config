from copy import deepcopy
from typing import Any, Self

from django.db import models
from django.utils.module_loading import import_string
from model_utils.models import TimeStampedModel

from df_remote_config.fields import NoMigrationsChoicesField
from df_remote_config.schema import DEFAULT_SCHEMA, PART_DEFAULTS, PART_SCHEMAS
from df_remote_config.settings import api_settings


class ConfigAttribute(models.Model):  # type: ignore
    name = models.CharField(max_length=255)
    value = models.CharField(max_length=255)

    def __str__(self) -> str:
        return f"{self.name}={self.value}"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["name", "value"],
                name="configattribute_name_value_uniq",
            ),
        ]


class ConfigPartQuerySet(models.QuerySet):
    def filter_attributes(self, attributes: dict[str, str]) -> Self:
        if not attributes:
            return self

        attribute_condition = models.Q()
        for name, value in attributes.items():
            attribute_condition |= models.Q(name=name, value=value)
        return self.filter(
            attributes__in=ConfigAttribute.objects.filter(attribute_condition)
        )


class ConfigPart(TimeStampedModel):
    objects = ConfigPartQuerySet.as_manager()
    name = NoMigrationsChoicesField(
        max_length=255, choices=[(part, part) for part in api_settings.PARTS]
    )
    sequence = models.PositiveIntegerField(default=1000)
    attributes = models.ManyToManyField(ConfigAttribute, blank=True)
    json = models.JSONField(blank=True, default=dict)
    _empty_json: dict | None = None

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if not args and "json" not in kwargs:
            if self.name:
                self.json = self.get_default_json()
            else:
                # Model forms set the name later. Keep the original dict so an
                # explicit assignment, including {}, still takes precedence.
                self._empty_json = self.json

    def save(self, **kwargs: Any) -> None:
        if self._state.adding and self.json == {} and self.json is self._empty_json:
            self.json = self.get_default_json()
        super().save(**kwargs)

    def get_default_json(self) -> dict:
        if "SCHEMA" in api_settings.PARTS.get(self.name, {}):
            return {}
        return deepcopy(PART_DEFAULTS.get(self.name, {}))

    def __str__(self) -> str:
        return f"ConfigPart<{self.id}>: {self.name}"

    def get_schema(self) -> dict:
        # If the schema is not defined in the settings, use the default schema
        if "SCHEMA" not in api_settings.PARTS[self.name]:
            return PART_SCHEMAS.get(self.name, DEFAULT_SCHEMA)

        return import_string(api_settings.PARTS[self.name]["SCHEMA"])

    class Meta:
        ordering = ("sequence",)
