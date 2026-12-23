PY=../../.venv/Scripts/python.exe
$PY -c "import json,balloon; b=json.load(open('body.json',encoding='utf-8')); n=balloon.numbers(36,1,'side_by_side'); n.update(balloon_diameter_in=36, balloon_count=1); [b[k].update(value=v, source='balloon.py 36 1 side_by_side, an HB-392 copy for training and judging only, not her body') for k,v in n.items()]; open('proof/hb392/body_36in.json','w',encoding='utf-8',newline='\n').write(json.dumps(b, indent=1)+'\n')" < /dev/null
$PY train.py 4000000 < /dev/null
