import base64
import hashlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import build_site


class CoverStorageTests(unittest.TestCase):
    def test_migration_and_carry_forward(self):
        buf = io.BytesIO()
        Image.new('RGB', (8, 8)).save(buf, 'JPEG')
        jpeg = buf.getvalue()
        p = {'title': 'Archived', 'cover': {'preview': build_site.INLINE + base64.b64encode(jpeg).decode()}}
        with tempfile.TemporaryDirectory() as tmp:
            first, second = (Path(tmp) / x for x in ['first', 'second'])
            for d in [first, second]:
                (d / 'images').mkdir(parents=True)
            build_site.materialize_covers([p], first)
            src = p['cover']['preview']
            self.assertEqual(src, '/images/' + hashlib.sha256(jpeg).hexdigest() + '.jpg')
            with patch.object(build_site, 'fetch', return_value=jpeg) as fetch:
                build_site.materialize_covers([p, p], second)
                fetch.assert_called_once()
            self.assertEqual((second / src[1:]).read_bytes(), jpeg)
            (second / src[1:]).unlink()
            with patch.object(build_site, 'fetch', return_value=b'error page'):
                with self.assertRaisesRegex(ValueError, 'checksum'):
                    build_site.materialize_covers([p], second)
            self.assertFalse((second / src[1:]).exists())
