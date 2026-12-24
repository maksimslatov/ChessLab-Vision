"""Local Apple Silicon inference for the installed ChessQueries Lite checkpoint."""
import sys, io, json, base64
from PIL import Image
import numpy as np
import mlx.core as mx
from mlx.nn import gelu

from pathlib import Path
model=Path.home()/'Library/Application Support/ChessLabVision/chessq-lite-v4.safetensors'
if not model.is_file():
    model=Path('/Applications/en-croissant.app/Contents/Resources/vision/chessq-lite-v4.safetensors')
weights = mx.load(str(model))
def linear(x, name):
    return x @ weights[name+'.weight'].T + weights[name+'.bias']
def norm(x,name,eps=1e-5):
    return mx.fast.layer_norm(x,weights[name+'.weight'],weights[name+'.bias'],eps)
def attend(q,k,v,heads):
    width=384//heads
    def split(t):
        return t.reshape(1,-1,heads,width).transpose(0,2,1,3)
    out=mx.fast.scaled_dot_product_attention(split(q),split(k),split(v),scale=width**-0.5)
    return out.transpose(0,2,1,3).reshape(-1,384)

pe=weights['encoder.pos_embed'][0].astype(mx.float32)
# Bicubic positional resampling, half-pixel centered.
t=(np.arange(46)+0.5)*37/46-0.5
d=np.abs(t[:,None]-np.arange(37))
a=-0.75
resample=mx.array(np.where(d<=1,(a+2)*d**3-(a+3)*d**2+1,np.where(d<2,a*(d**3-5*d**2+8*d-4),0)),mx.float32)
pos=(resample @ pe[1:].reshape(37,37,384).transpose(2,0,1) @ resample.T).transpose(1,2,0)
pos=mx.concatenate([pe[:1],pos.reshape(-1,384)]).astype(mx.float16)
queries=weights['queries.square_id.weight'][weights['queries.square_ids']]
for key in ['file','rank','color']:
    queries=queries+weights['queries.'+key+'_emb.weight'][weights['queries.'+key+'_idx']]
def classify(img):
    img=(img/255-[.485,.456,.406])/[.229,.224,.225]
    patches=mx.array(img.reshape(46,14,46,14,3).transpose(0,2,4,1,3).reshape(2116,-1),mx.float16)
    x=patches@weights['encoder.patch_embed.proj.weight'].reshape(384,-1).T+weights['encoder.patch_embed.proj.bias']
    x=mx.concatenate([weights['encoder.cls_token'][0],x])+pos
    for i in range(12):
        prefix=f'encoder.blocks.{i}.'
        z=norm(x,prefix+'norm1',1e-6)
        q,k,v=mx.split(linear(z,prefix+'attn.qkv'),3,axis=-1)
        x=x+linear(attend(q,k,v,6),prefix+'attn.proj')*weights[prefix+'ls1.gamma']
        z=gelu(linear(norm(x,prefix+'norm2',1e-6),prefix+'mlp.fc1'))
        x=x+linear(z,prefix+'mlp.fc2')*weights[prefix+'ls2.gamma']
    memory=norm(x,'encoder.norm',1e-6)
    x=queries
    for i in range(4):
        prefix=f'decoder.layers.{i}.'
        for j,layer in enumerate(['self_attn','multihead_attn']):
            name=prefix+layer+'.'
            kv=x if j==0 else memory
            def project(y,n):
                r=slice(n*384,(n+1)*384)
                return y@weights[name+'in_proj_weight'][r].T+weights[name+'in_proj_bias'][r]
            z=attend(project(x,0),project(kv,1),project(kv,2),8)
            x=norm(x+linear(z,name+'out_proj'),prefix+'norm'+str(j+1))
        z=linear(mx.maximum(linear(x,prefix+'linear1'),0),prefix+'linear2')
        x=norm(x+z,prefix+'norm3')
    probs=np.asarray(mx.softmax(linear(norm(x,'norm'),'head').astype(mx.float32),axis=-1))
    return dict(board=''.join('.PNBRQKpnbrqk'[i] for i in probs.argmax(1)),confidence=round(float(probs.max(1).min()),3))

def neutralize_check(img):
    # Suppress localized red highlights while retaining the light/dark piece edges.
    r,g,b=img.transpose(2,0,1)
    excess=r-np.maximum(g,b)
    mask=(excess>42)&(r>105)
    if not 90<=mask.sum()<=img.shape[0]*img.shape[1]*0.055:
        return None
    out=img.copy()
    gray=(0.54*r+0.28*g+0.18*b)[mask,None]
    out[mask]=gray
    return out

def recognize(image):
    img=np.asarray(image.convert('RGB').resize((644,644),Image.Resampling.BICUBIC),dtype=np.float32)
    raw=classify(img)
    def valid(result):
        board=result['board']
        return board.count('K')==1 and board.count('k')==1
    neutral=neutralize_check(img)
    if neutral is None:
        return raw
    # A solid red check marker can move the predicted king by a square
    # even with high confidence. Only override it on localized evidence.
    if valid(raw) and raw['confidence']>=0.90:
        y,x=np.where(img[:,:,0]!=neutral[:,:,0])
        if len(x)<200 or np.ptp(x)>95 or np.ptp(y)>95:
            return raw
        i=int(y.mean()*8/644)*8+int(x.mean()*8/644)
        if raw['board'][i] in 'kK' or raw['board'][63-i] in 'kK':
            return raw
        retry=classify(neutral)
        a,b=raw['board'],retry['board']
        if valid(retry) and retry['confidence']>=0.90 and any(b[j] in 'kK' for j in [i,63-i]) and sorted(a)==sorted(b) and sum(u!=v for u,v in zip(a,b))==2:
            return retry
        return raw
    if neutral is not None:
        retry=classify(neutral)
        if valid(retry) and retry['confidence']>=0.90 and (
            not valid(raw) or retry['board']==raw['board'] or raw['confidence']<0.60
        ):
            return retry
    return raw

if __name__=='__main__':
    for line in sys.stdin:
        try:
            image=Image.open(io.BytesIO(base64.b64decode(line)))
            print(json.dumps(recognize(image)),flush=True)
        except Exception as e:
            print(json.dumps(dict(error=str(e))),flush=True)
