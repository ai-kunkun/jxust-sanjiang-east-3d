"""Optional local rebuild of the committed procedural cloud optical map."""
from pathlib import Path
import os,subprocess,tempfile
from PIL import Image

here=Path(__file__).parent.resolve()
with tempfile.TemporaryDirectory() as work:
    binary=Path(work)/'cumulus'
    subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-O3','-pthread',
        str(here/'cumulus.cpp'),'-o',str(binary)],check=True)
    pixels=subprocess.check_output([str(binary)])
    im=Image.frombytes('RGB',(4096,896),pixels)
    im.save(here.parent/'assets/cumulus.webp','WEBP',quality=92,method=5)
    print('Saved cumulus.webp, 4096×896')
