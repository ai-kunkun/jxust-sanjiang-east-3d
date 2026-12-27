"""Extract the Chinese building signs from a local copy of Ma Shan Zheng (OFL)."""
from pathlib import Path
import argparse
from fontTools.ttLib import TTFont
from fontTools import subset
import json
project = Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('source',type=Path,help='MaShanZheng-Regular.ttf')
args=p.parse_args()
src=TTFont(args.source,lazy=True,recalcTimestamp=False)
labels=json.loads((project/'data/places.json').read_text())
places=''.join(x['name'] for x in labels)
chars=set(map(ord, '江西理工大学国际交流中心北华门东园悯农堂三江校区文明校史馆风华园正茂园第栋公寓求是致远鼎新楼匠心鹏程日新校园志存高远责任在行道金色环缘实验室自强不息图书馆学生宿舍行政办公体育医院 0123456789'+places))
chars.discard(ord('昇'))  # Not in this font. Rendered by system fonts in the map interface.
missing=chars-set(src.getBestCmap())
if missing:raise ValueError('Missing glyphs '+''.join(map(chr,missing)))
sub=subset.Subsetter()
sub.populate(unicodes=chars)
sub.subset(src)
for name in src['name'].names:
    if name.nameID in (1,4,6):
        name.string='JiangliCalligraphySubset'.encode(name.getEncoding())
src.save(project/'models/fonts/Inscription.ttf')
print('Wrote the OFL sign subset with',len(chars),'characters')
