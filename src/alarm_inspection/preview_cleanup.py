"""Remove only expired, unreferenced legacy preview copies; default is dry-run."""
import argparse
import time
from pathlib import Path
from alarm_inspection.api.common import UPLOAD_ROOT
from alarm_inspection.storage import SourceFile, PointList, open_store


def cleanup(store, root=UPLOAD_ROOT, apply=False, retention_days=7):
    with store() as session:
        protected = {str(Path(path).resolve()) for (path,) in session.query(SourceFile.path).all()}
        protected.update(str(Path(path).resolve()) for (path,) in session.query(PointList.path).all())
    cutoff = time.time() - retention_days * 86400
    count = size = 0
    for path in root.glob('preview-*'):
        if path.is_symlink() or not path.is_file() or str(path.resolve()) in protected:
            continue
        info = path.stat()
        if info.st_mtime >= cutoff:
            continue
        count += 1; size += info.st_size
        if apply:
            path.unlink()
    return {'files': count, 'bytes': size, 'applied': apply}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    print(cleanup(open_store(), apply=args.apply))
