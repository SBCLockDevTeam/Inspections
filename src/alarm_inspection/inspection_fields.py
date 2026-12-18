"""Persist native field labels/order/new-inspection defaults independently of answers."""
from datetime import datetime, timezone
from sqlalchemy import text
from alarm_inspection.domain.inspection_fields import NATIVE_FIELDS, STORE_TYPES, native_input_types
from alarm_inspection.storage import AppSetting

PREFIX = 'inspection_field:'


def definition_lock(session):
    # Serialize short definition mutations, including initially unsaved native settings.
    if session.get_bind().dialect.name == 'postgresql':
        session.execute(text('SELECT pg_advisory_xact_lock(7242031)'))
    elif session.get_bind().dialect.name == 'sqlite':
        session.connection().exec_driver_sql('BEGIN IMMEDIATE')


def native_fields(session):
    settings = {row.key: row.value for row in session.query(AppSetting).filter(AppSetting.key.like(PREFIX + '%'))}
    fields = []
    for index, (key, label, kind, limit) in enumerate(NATIVE_FIELDS):
        saved = {name: settings[PREFIX + key + ':' + name] for name in ('text', 'position', 'default_value', 'input_type') if PREFIX + key + ':' + name in settings}
        input_type = saved.get('input_type', kind)
        option_prefix = PREFIX + key + ':option:'
        options = [settings[name] for name in sorted(settings) if name.startswith(option_prefix)]
        if input_type == 'dropdown' and key == 'store_type' and not options:
            options = STORE_TYPES
        fields.append({'id': 'builtin:' + key, 'native_field': key, 'section': 'store_data',
                       'text': saved.get('text', label), 'input_type': input_type, 'active': True,
                       'allowed_input_types': native_input_types(key, kind),
                       'options': options if input_type == 'dropdown' else [], 'max_length': limit,
                       'default_value': saved.get('default_value', ''), 'position': int(saved.get('position', index - len(NATIVE_FIELDS)))})
    return fields


def save_native_options(session, field, options):
    # A complete list can exceed the 1000-character limit of a single setting.
    prefix = PREFIX + field + ':option:'
    existing = {row.key: row for row in session.query(AppSetting).filter(AppSetting.key.startswith(prefix))}
    for index, option in enumerate(options):
        key = prefix + f'{index:02d}'
        row = existing.pop(key, None)
        if row is None:
            row = AppSetting(key=key)
            session.add(row)
        row.value = option
        row.updated_at = datetime.now(timezone.utc)
    for row in existing.values():
        session.delete(row)


def save_native_field(session, field):
    for name in ('text', 'position', 'default_value', 'input_type'):
        key = PREFIX + field['native_field'] + ':' + name
        row = session.get(AppSetting, key)
        if row is None:
            row = AppSetting(key=key)
            session.add(row)
        row.value = str(field[name])
        row.updated_at = datetime.now(timezone.utc)
