"""Persist native field labels/order/new-inspection defaults independently of answers."""
from datetime import datetime, timezone
from sqlalchemy import text
from alarm_inspection.domain.inspection_fields import NATIVE_FIELDS, STORE_TYPES
from alarm_inspection.storage import AppSetting

PREFIX = 'inspection_field:'
STORE_TYPE_OPTION_PREFIX = PREFIX + 'store_type:option:'


def definition_lock(session):
    # Serialize short definition mutations, including initially unsaved native settings.
    if session.get_bind().dialect.name == 'postgresql':
        session.execute(text('SELECT pg_advisory_xact_lock(7242031)'))
    elif session.get_bind().dialect.name == 'sqlite':
        session.connection().exec_driver_sql('BEGIN IMMEDIATE')


def native_fields(session):
    settings = {row.key: row.value for row in session.query(AppSetting).filter(AppSetting.key.like(PREFIX + '%'))}
    store_types = [settings[key] for key in sorted(settings) if key.startswith(STORE_TYPE_OPTION_PREFIX)]
    fields = []
    for index, (key, label, kind, limit) in enumerate(NATIVE_FIELDS):
        saved = {name: settings[PREFIX + key + ':' + name] for name in ('text', 'position', 'default_value') if PREFIX + key + ':' + name in settings}
        fields.append({'id': 'builtin:' + key, 'native_field': key, 'section': 'store_data',
                       'text': saved.get('text', label), 'input_type': kind, 'active': True,
                       'options': (store_types or STORE_TYPES) if key == 'store_type' else [], 'max_length': limit,
                       'default_value': saved.get('default_value', ''), 'position': int(saved.get('position', index - len(NATIVE_FIELDS)))})
    return fields


def save_store_types(session, options):
    # A complete list can exceed the 1000-character limit of a single setting.
    existing = {row.key: row for row in session.query(AppSetting).filter(AppSetting.key.startswith(STORE_TYPE_OPTION_PREFIX))}
    for index, option in enumerate(options):
        key = STORE_TYPE_OPTION_PREFIX + f'{index:02d}'
        row = existing.pop(key, None)
        if row is None:
            row = AppSetting(key=key)
            session.add(row)
        row.value = option
        row.updated_at = datetime.now(timezone.utc)
    for row in existing.values():
        session.delete(row)


def save_native_field(session, field):
    for name in ('text', 'position', 'default_value'):
        key = PREFIX + field['native_field'] + ':' + name
        row = session.get(AppSetting, key)
        if row is None:
            row = AppSetting(key=key)
            session.add(row)
        row.value = str(field[name])
        row.updated_at = datetime.now(timezone.utc)
