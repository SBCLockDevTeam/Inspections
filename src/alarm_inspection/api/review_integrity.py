"""Server-owned previews and strict approval of every source row."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from io import BytesIO
from uuid import uuid4

from fastapi import HTTPException
from alarm_inspection.domain.points import normalize_point, decide_point
from alarm_inspection.intake.points_list import parse_xlsx
from alarm_inspection.storage import PointListPreview


def create_preview(session, user_id, category, content):
    rows = parse_xlsx(BytesIO(content))
    now = datetime.now(timezone.utc)
    session.query(PointListPreview).filter(PointListPreview.expires_at < now).delete(synchronize_session=False)
    ident = str(uuid4())
    session.add(PointListPreview(id=ident, user_id=user_id, category=category,
        sha256=hashlib.sha256(content).hexdigest(), rows_json=json.dumps(rows),
        expires_at=now + timedelta(hours=24)))
    return ident, rows


def approve_preview(session, user_id, ident, category, content, decisions):
    preview = session.query(PointListPreview).filter_by(id=ident, user_id=user_id).with_for_update().first()
    if preview is None:
        raise HTTPException(409, 'The preview expired or is unavailable. Preview the file again.')
    expires = preview.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires <= datetime.now(timezone.utc):
        raise HTTPException(409, 'The preview expired or is unavailable. Preview the file again.')
    if preview.category != category or preview.sha256 != hashlib.sha256(content).hexdigest():
        raise HTTPException(409, 'The file or panel Type changed. Preview the file again.')
    sources = {row['source_row']: row for row in json.loads(preview.rows_json)}
    if not isinstance(decisions, list) or len(decisions) != len(sources):
        raise HTTPException(422, 'Every preview row requires an explicit acceptance or deletion.')
    seen, addresses = set(), set()
    for row in decisions:
        if not isinstance(row, dict):
            raise HTTPException(422, 'Invalid review decision.')
        key = row.get('source_row')
        if type(key) is not int or key not in sources or key in seen:
            raise HTTPException(422, 'Review rows must match the preview exactly.')
        seen.add(key)
        if row.get('address') != sources[key]['address']:
            raise HTTPException(422, 'Point addresses cannot change during upload review.')
        if type(row.get('accepted')) is not bool or type(row.get('deleted')) is not bool:
            raise HTTPException(422, 'Each row requires explicit Accepted and Deleted flags.')
        text, location = row.get('text'), row.get('location', '')
        reason = row.get('reason', 'technician review')
        if not isinstance(text, str) or len(text) > 500 or not isinstance(location, str) or len(location) > 500 or not isinstance(reason, str) or len(reason) > 200:
            raise HTTPException(422, 'Review text and location must be text of at most 500 characters; reasons at most 200.')
        if row['deleted']:
            if row['accepted']:
                raise HTTPException(422, 'Deleted rows cannot also be accepted.')
            continue
        text, location = row.get('text'), row.get('location', '')
        address = normalize_point(row.get('address'))
        if not row['accepted'] or address is None or not 1 <= address <= 255:
            raise HTTPException(422, 'Accept a valid point address or delete the Review row.')
        if not isinstance(text, str) or not text.strip() or len(text) > 500 or not isinstance(location, str) or len(location) > 500:
            raise HTTPException(422, 'Accepted rows require a description; description and location are limited to 500 characters.')
        if not decide_point({'point': address, 'text': text}).accepted:
            raise HTTPException(422, 'Replace placeholder descriptions before accepting a row.')
        if address in addresses:
            raise HTTPException(422, 'Duplicate point addresses require correction before acceptance.')
        addresses.add(address)
    if not addresses:
        raise HTTPException(422, 'At least one accepted point is required.')
    # Consumed in the same transaction as the accepted list; retries cannot duplicate it.
    session.delete(preview)
    return {'preview_id': ident, 'sha256': preview.sha256, 'source_rows': list(sources.values()), 'decisions': decisions}
