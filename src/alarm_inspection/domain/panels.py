"""Stable panel slots retain their associated Points Lists and equipment details."""
import json

PANEL_FIELDS = ('category', 'manufacturer', 'model', 'firmware')


def empty_panel():
    return {**dict.fromkeys(PANEL_FIELDS, ''), 'point_list_id': None, 'nfpa72': False, 'nfpa_form_id': None}


def inspection_panels(inspection, point_lists):
    """Project legacy lists into slots without changing source records on read."""
    panels = json.loads(inspection.panels_json or '[]')
    lists = {item.id: item for item in point_lists}
    linked = set()
    for panel in panels:
        panel.setdefault('nfpa72', False)
        panel.setdefault('nfpa_form_id', None)
        ident = panel.get('point_list_id')
        if ident in lists:
            panel['category'] = lists[ident].category
            linked.add(ident)
        else:
            panel['point_list_id'] = None
    for item in point_lists:
        if item.id not in linked:
            panels.append({**empty_panel(), 'category': item.category, 'point_list_id': item.id})
    return panels or [empty_panel()]


def equipment_field(task):
    """Recognize the retired NFPA equipment inputs without altering their history."""
    if task.section != 'nfpa72':
        return None
    name = ' '.join(task.text.casefold().split()).rstrip(':')
    return {'panel model': 'model', 'model': 'model', 'firmware': 'firmware',
            'firmware version': 'firmware', 'panel firmware': 'firmware',
            'panel firmware version': 'firmware'}.get(name)


def equipment_value(inspection, form_id, task):
    field = equipment_field(task)
    if field and form_id:
        for panel in json.loads(inspection.panels_json or '[]'):
            if panel.get('nfpa_form_id') == form_id:
                return field, panel.get(field, '')
    return field, None
