"""Offline smoke check. Only temporary synthetic inputs are read."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile
from environment import FEATURES, doctor


def check():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        draft = folder / 'synthetic.docx'
        with ZipFile(draft, 'w') as archive:
            archive.writestr('word/document.xml', '''<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>
<w:p><w:r><w:t>Introduction</w:t></w:r></w:p>
<w:p><w:r><w:t>The fictional sample contains twelve observations.</w:t></w:r></w:p>
<w:sectPr/></w:body></w:document>''')
        subprocess.run([sys.executable, '-B', Path(__file__).with_name('project.py'),
                        '--root', folder, '--paper', draft], check=True, stdout=subprocess.DEVNULL)
        latest = json.loads((folder/'review-results/latest.json').read_text(encoding='utf-8'))
        report = Path(latest['report'])
        if (json.loads(report.read_text(encoding='utf-8'))['deep']['phase'] != 'discovery'
                or not report.with_suffix('.md').is_file()):
            raise ValueError('Synthetic review check failed')
    result = {}
    for key in FEATURES:
        try:
            doctor(key)
            result[key] = True
        except ValueError:
            result[key] = False
    return result


if __name__ == '__main__':
    print(json.dumps(check()))
