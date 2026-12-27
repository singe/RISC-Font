"""Keep the screen drawing path but disable the four automatic GSUB passes."""
from fontTools.ttLib import TTFont
from pathlib import Path
from tempfile import TemporaryDirectory
import os,subprocess
with TemporaryDirectory() as tmp:
    alt=Path(tmp)/'control.ttf'
    f=TTFont('CarbonCopy113.ttf')
    feature=f['GSUB'].table.FeatureList.FeatureRecord[0].Feature
    del feature.LookupListIndex[-4:]
    f.save(alt)
    subprocess.run(['./with-font','/usr/bin/python3','test_qt.py','control'],
                   env=dict(os.environ,CARBON_FONT=str(alt)),check=True)
subprocess.run(['./with-font','/usr/bin/python3','test_qt.py','live'],check=True)
