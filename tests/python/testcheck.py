from vision import recognize, Image
import json
expected=json.load(open('tests/fixtures/expected.json'))
for key,board in expected.items():
    result=recognize(Image.open('tests/fixtures/'+key+'.jpg'))
    print(key,result['confidence'],result['board']==board,flush=True)
    assert result['board']==board and result['confidence']>=.9
import vision
import numpy as np
for key, board in expected.items():
    if key.endswith('base'):continue
    raw=np.array(Image.open('tests/fixtures/'+key+'.jpg'),dtype=np.float32)
    neutral=vision.neutralize_check(raw)
    assert neutral is not None,key
    retry=vision.classify(neutral)
    assert retry['board']==board and retry['confidence']>=.9,key
print('Red overlay fallback PASS')
