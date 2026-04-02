from django.forms.models import model_to_dict

DEFAULT_EXCLUDED_FIELDS = {'created_at', 'updated_at'}


def snapshot_instance(instance, excluded_fields=None):
    excluded_fields = set(excluded_fields or DEFAULT_EXCLUDED_FIELDS)
    fields = [field.name for field in instance._meta.fields if field.name not in excluded_fields]
    return model_to_dict(instance, fields=fields)


def build_diff(before, after):
    before = before or {}
    after = after or {}
    changes = {}
    for key in sorted(set(before) | set(after)):
        if before.get(key) != after.get(key):
            changes[key] = {
                'before': before.get(key),
                'after': after.get(key),
            }
    return changes


def build_created_diff(instance):
    after = snapshot_instance(instance)
    return {
        field: {
            'before': None,
            'after': value,
        }
        for field, value in after.items()
    }


def build_instance_diff(instance, before=None):
    after = snapshot_instance(instance)
    return build_diff(before, after)

