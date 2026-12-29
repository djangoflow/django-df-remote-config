
# Django DF Remote Config

Module for managing frontend application confiuration


/remote_config/?part=legal&bundle_id=com.roblevine.saferide&...

{
"auth": {},
"app_config": {},
"app_launch": {}
}


## Installation:

- Install the package

```
pip install django-df-remote-config
```


- Include default `INSTALLED_APPS` from `df_remote_config.defaults` to your `settings.py`

```python
from df_remote_config.defaults import DF_REMOTE_CONFIG_INSTALLED_APPS

INSTALLED_APPS = [
    ...
    *DF_REMOTE_CONFIG_INSTALLED_APPS,
    ...
]

```


## Initial configuration

Creating a part in the admin or with `ConfigPart.objects.create(name="legal")`
starts it with a copy of the matching entry in `df_remote_config.schema.PART_DEFAULTS`.
The built-in `legal` part starts with empty `terms_of_service` and `privacy_policy`
strings. The `app_launch` part starts with `app_version.required` and
`app_version.latest` set to `"0.0.0"`.

Parts with a custom `SCHEMA` or no matching entry start with `{}`.
Passing `json` explicitly, even `json={}`, takes precedence. Existing parts
keep their saved values.


## Development

Installing dev requirements:

```
pip install -e .[test]
```

Installing pre-commit hook:

```
pre-commit install
```

Running tests:

```
pytest
```
