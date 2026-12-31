# Imported 2026-12-25 from Free Delivery canonical snapshot (619-entry final-source.zip,
# sha256 459beed5...), path/config adaptations only; see docs/FREE-DELIVERY-INTEGRATION.md.
"""Finishing and entrance matte: python source/p3_street_finish.py [street_H alley_H street_V alley_V].
The matte is traced from the projected physical inner front vault, never hand-aligned.
"""
from pathlib import Path
from PIL import Image, ImageDraw
import json,sys
from exterior_finish import finish
import config as _config
root=_config.art_dir().parent
for shot in sys.argv[1:] or ('street_H','alley_H','street_V','alley_V'):
 p=root/'art'/('p3_'+shot)
 meta=json.loads(p.with_suffix('.json').read_text())
 if shot.startswith('alley'):
  w,h=meta['dimensions'];mask=Image.new('L',(w*2,h*2))
  ImageDraw.Draw(mask).polygon([(round(x*w*2),round(y*h*2)) for x,y in meta['anchors']['aperture_top_left_origin']],fill=255)
  mask.resize((w,h),Image.Resampling.LANCZOS).save(p.parent/(p.name+'_aperture.png'))
 raw=p.parent/(p.name+'_raw.jpg')
 if raw.exists():finish(raw,p.with_suffix('.jpg'),'street')
