from pathlib import Path
import concurrent.futures, hashlib, re, subprocess
base='https://tablebase.lichess.ovh/tables/standard/'
folder=Path.home()/'Library/Application Support/ChessLabVision/Syzygy'
folder.mkdir(parents=True,exist_ok=True)
def read(url):
 return subprocess.check_output(['curl','-fsSL','--max-time','75','--retry','2',base+url])
hashes={f:h for h,f in (row.split() for row in read('sha256').decode().splitlines() if row.strip())}
def fetch(name):
 file=folder/name
 if file.exists() and hashlib.sha256(file.read_bytes()).hexdigest()==hashes[name]:return True
 try:
  chunk=read('3-4-5-'+('wdl' if name.endswith('w') else 'dtz')+'/'+name)
  if hashlib.sha256(chunk).hexdigest()!=hashes[name]:raise ValueError('checksum')
  file.write_bytes(chunk)
 except Exception as e:
  print('Unavailable',name,e,flush=True);return False
 return True
names=sorted((n for n in hashes if re.fullmatch(r'K[QRBNP]*vK[QRBNP]*\.rtb[wz]',n) and len(n.split('.')[0])<=6),key=lambda n:(len(n),n[-1],n))
print('Total',len(names),flush=True)
with concurrent.futures.ThreadPoolExecutor(4) as pool:
 ok=list(pool.map(fetch,names))
print('Verified',sum(ok),len(names),sum(p.stat().st_size for p in folder.glob('*.rtb?')))
