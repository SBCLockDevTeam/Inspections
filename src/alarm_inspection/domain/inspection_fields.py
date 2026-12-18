"""Presentation settings for existing native inspection properties, not checklist copies."""
from datetime import date
from alarm_inspection.domain.inspection_names import normalize_city, normalize_state

STORE_TYPES = ['Walmart - Supercenter', 'Walmart - Neighborhood Market', "Sam's Club"]
NATIVE_FIELDS = [
    ('store_number', 'Store Number', 'textbox', 100),
    ('store_type', 'Store Type', 'dropdown', 80),
    ('address', 'Address', 'textbox', 500),
    ('city', 'City', 'textbox', 120),
    ('state', 'State', 'textbox', 2),
    ('manager_name', 'Manager Name', 'textbox', 120),
    ('store_phone_number', 'Store Phone Number', 'textbox', 80),
    ('inspector_name', 'Inspector', 'textbox', 120),
    ('start_date', 'Start Date', 'date', 10),
    ('completion_date', 'End Date', 'date', 10),
    ('due_date', 'Due By', 'date', 10),
]


def native_input_types(field, kind):
    if kind == 'date':
        return ('date', 'dropdown')
    if field in ('city', 'state'):
        return ('textbox', 'dropdown')
    return ('checkbox', 'textbox', 'dropdown')


def validate_native_value(field, value):
    definition = next(item for item in NATIVE_FIELDS if item[0] == field)
    value = value.strip()
    if len(value) > definition[3]:
        raise ValueError(f'Value must be at most {definition[3]} characters.')
    if value and definition[2] == 'date':
        if date.fromisoformat(value).isoformat() != value:
            raise ValueError('Choose a date in YYYY-MM-DD format.')
    if value and field == 'state':
        value = normalize_state(value)
        if not value:
            raise ValueError('Enter a valid two-letter state abbreviation.')
    if value and field == 'city':
        value = normalize_city(value)
        if not value:
            raise ValueError('Enter a valid city.')
    return value
