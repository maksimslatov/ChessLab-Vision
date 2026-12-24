import subprocess,time,statistics,pathlib
from benchrun import SF as sf
for n in [1,4,8,10,6,2]:
 with subprocess.Popen([sf],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1) as p:
  def command(x,stop):
   print(x,file=p.stdin,flush=True)
   lines=[]
   for s in p.stdout:
    if s.startswith(stop):return lines
    if ' nodes ' in s and ' depth ' in s:lines.append(s.split())
  command('uci','uciok')
  command(f'setoption name Threads value {n}\nsetoption name Hash value 256\nsetoption name UCI_LimitStrength value false\nsetoption name Skill Level value 20\nsetoption name MultiPV value 1\nisready','readyok')
  counts=[];depths=[];ms=[]
  for line in ['e2e4','e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4','d2d4 g8f6 c2c4 e7e6 b1c3 f8b4','e2e4 e7e5 g1f3 b8c6 f1b5','d2d4 d7d5 c2c4','c2c4 e7e5 b1c3']:
   command('ucinewgame\nisready','readyok')
   t=time.monotonic()
   out=command('position startpos moves '+line+'\ngo movetime 160','bestmove')[-1]
   ms.append(round((time.monotonic()-t)*1e3))
   counts.append(int(out[out.index('nodes')+1]));depths.append(int(out[out.index('depth')+1]))
  print(n,'threads',round(statistics.median(counts)),'nodes',statistics.mean(depths),'avg depth',statistics.median(ms),'ms',flush=True)
  print('quit',file=p.stdin,flush=True)
