"""Build valid current-state requests for regression cases unrelated to conflicts.

Conflict/precondition tests must call the client directly with captured expectations.
"""
from urllib.parse import urlsplit


def patch_current(client, url, **kwargs):
    payload=dict(kwargs.get('json', {})); path=urlsplit(url)
    if '/api/inspections/' in path.path:
        if '/checklist/' in path.path:
            base, ident=path.path.rsplit('/',1)
            tasks=client.get(base+('?' + path.query if path.query else '')).json().get('tasks',[])
            payload.setdefault('expected_revision',next((t['revision'] for t in tasks if t['id']==ident),''))
        elif path.path.count('/')==3:
            current=client.get(url).json()
            payload.setdefault('expected',{key:current.get(key) for key in payload})
    return client.patch(url,**{**kwargs,'json':payload})


def save_points_current(client, url, **kwargs):
    payload=kwargs['json'];base=url.removesuffix('/accepted-points/save')
    current=client.get(base,params={'point_list_id':payload['point_list_id']}).json()
    by_id={p['id']:p for p in current.get('accepted_points',[])}
    rows=[]
    for row in payload['rows']:
        point=by_id.get(row['id'],{})
        rows.append({**row,'expected':row.get('expected',{key:point.get(key) for key in row if key!='id'})})
    return client.post(url,**{**kwargs,'json':{**payload,'rows':rows}})
