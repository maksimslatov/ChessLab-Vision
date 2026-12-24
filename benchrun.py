"""Paired offline matches, independent Stockfish processes, durable per-game records."""
import sys, os, time, signal, json, random, math, fcntl, traceback
from pathlib import Path
from benchstats import export
from datetime import datetime
import chess, chess.engine, chess.pgn, chess.syzygy
HOME=Path.home()
ROOT=HOME/'Library/Application Support/ChessLabVision'
ENGINES=[ROOT/'stockfish', HOME/'Library/Application Support/org.encroissant.app/engines/stockfish/stockfish-macos-universal', Path('/opt/homebrew/bin/stockfish')]
SF=next((p for p in ENGINES if p.is_file() and os.access(p,os.X_OK)),ENGINES[0])
TABLES=ROOT/'Syzygy'
DATA=ROOT/'Turnuvalar'
MODES={'ultra':(80,100,160),'bullet':(160,220,400),'blitz':(400,850,1500),'standard':(500,700,1300),'deep':(2000,2500,5000),'max':(5000,8000,15000)}
LEVELS={2000:50,2400:50,2800:100,3000:100,3190:200,0:200}
LINES=[
'e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6','e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6','d4 Nf6 c4 e6 Nc3 Bb4 e3 O-O',
'c4 e5 Nc3 Nf6 g3 d5 cxd5 Nxd5','d4 d5 c4 e6 Nc3 Nf6 Bg5 Be7','e4 c6 d4 d5 Nc3 dxe4 Nxe4 Bf5',
'e4 e6 d4 d5 Nc3 Nf6 e5 Nfd7','e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6','d4 Nf6 c4 g6 Nc3 Bg7 e4 d6',
'Nf3 d5 g3 Nf6 Bg2 e6 O-O Be7','e4 c5 Nf3 Nc6 d4 cxd4 Nxd4 g6','d4 d5 c4 c6 Nf3 Nf6 Nc3 dxc4',
'e4 e5 Nf3 Nf6 Nxe5 d6 Nf3 Nxe4','e4 d5 exd5 Qxd5 Nc3 Qa5 d4 Nf6','d4 Nf6 c4 e6 g3 d5 Bg2 Be7',
'e4 c5 Nf3 e6 d4 cxd4 Nxd4 Nc6','d4 Nf6 c4 g6 Nc3 d5 cxd5 Nxd5','c4 c5 Nc3 Nc6 Nf3 Nf6 g3 g6',
'e4 e6 d4 d5 Nd2 c5 exd5 exd5','e4 c6 d4 d5 e5 Bf5 Nf3 e6','d4 d5 Bf4 Nf6 e3 e6 Nf3 c5',
'e4 e5 Nc3 Nf6 f4 d5 fxe5 Nxe4','e4 c5 Nc3 Nc6 g3 g6 Bg2 Bg7','d4 Nf6 c4 e6 Nf3 b6 g3 Ba6']
def opening(pair,level):
    # Keep the same opening and alternating colors across profiles.
    b=chess.Board()
    index=(pair+list(LEVELS).index(level)*5)%len(LINES)
    for san in LINES[index].split():b.push_san(san)
    if pair>=len(LINES):
        rng=random.Random(131*pair+level)
        for _ in range(2):
            quiet=[m for m in b.legal_moves if not b.is_capture(m) and not b.gives_check(m) and not b.is_attacked_by(not b.turn,m.to_square)]
            if not quiet:break
            b.push(rng.choice(quiet))
    return b

def plan(mode,level,size):
    selected=list(MODES) if mode=='all' else [mode]
    levels=list(LEVELS) if level=='all' else [int(level)]
    counts={l:LEVELS[l] if size=='full' else int(size) for l in levels}
    return [(m,l,i,color) for i in range(max(counts.values())//2) for m in selected for l in levels if i<counts[l]//2 for color in [True,False]]
def budget(b,mode):
    low,normal,high=MODES[mode]
    moves=list(b.legal_moves)
    if len(moves)==1:return 0
    if b.is_check() or len(moves)<=5 or any(m.promotion or b.piece_type_at(m.to_square)==chess.QUEEN for m in moves):return high
    return low if b.fullmove_number<=6 else normal

def save(path,obj):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False))
    tmp.replace(path)
def result_of(b,tb):
    out=b.outcome()
    if out:return out.result(),out.termination.name
    if b.is_repetition(3) or b.is_fifty_moves():return '1/2-1/2','Repetition / 50 moves'
    if len(b.piece_map())<=5 and not b.castling_rights and b.halfmove_clock==0:
        try:wdl=tb.probe_wdl(b)
        except KeyError:return None
        return ('1/2-1/2' if abs(wdl)<2 else ('1-0' if b.turn==(wdl>0) else '0-1')),'Syzygy'
    return None

def play(engines,tb,spec,serial,screen,status):
    mode,level,pair,white=spec
    b=opening(pair,level)
    start=b.ply()
    engines[1].configure({'UCI_LimitStrength':bool(level),**({'UCI_Elo':level} if level else {})})
    tic=time.monotonic()
    elapsed=[0.,0.]
    frames=0
    end=None
    while not end:
        if stopping():return None
        end=result_of(b,tb)
        if end:break
        if b.ply()-start>=400:
            end=('1/2-1/2','400 ply cap');break
        actor=0 if b.turn==white else 1
        startmove=time.monotonic()
        if screen and actor==0:
            frames+=screen.read(b,white,mode)
        ms=budget(b,mode)
        move=engines[actor].play(b,chess.engine.Limit(time=ms/1000),game=serial).move if ms else next(iter(b.legal_moves))
        if move not in b.legal_moves:raise RuntimeError('Motor geçersiz hamle döndürdü')
        if screen and actor==0:
            frames+=screen.confirm(b,move,white,mode)
        elapsed[actor]+=time.monotonic()-startmove
        if screen and elapsed[actor]>=screen.seconds:
            end=('0-1' if b.turn==chess.WHITE else '1-0','Time forfeit');break
        b.push(move)
        status(b.ply()-start)
    result,why=end
    score=0.5 if result=='1/2-1/2' else int(white==(result=='1-0'))
    game=chess.pgn.Game.from_board(b)
    names=['ChessLab Vision / '+mode,'Stockfish / '+(str(level) if level else 'Open')]
    game.headers.update(Event='ChessLab Vision',Site='Local',Date=datetime.now().strftime('%Y.%m.%d'),Round=str(serial),
        White=names[0 if white else 1],Black=names[1 if white else 0],Result=result,Termination=why,
        TimeControl=str(screen.seconds) if screen else '-',OpeningPlies=str(start))
    return dict(id=serial,mode=mode,level=level,pair=pair,white=white,score=score,result=result,why=why,
                plies=b.ply()-start,seconds=round(time.monotonic()-tic,3),elapsed=elapsed,frames=frames,pgn=str(game))
def stopping():
    return interrupted or (run/'pause').exists()
interrupted=False
def stop(*_):
    global interrupted
    interrupted=True
def records(run):
    return [json.loads(p.read_text()) for p in sorted((run/'games').glob('*.json'))]
def execute(folder,config):
    global run
    run=folder
    (run/'games').mkdir(parents=True,exist_ok=True)
    lock=(DATA/'active.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    old=run/'config.json'
    if old.exists():
        if json.loads(old.read_text())!=config:raise ValueError('Ayarlar farklı')
    else:save(old,config)
    jobs=plan(config['mode'],config['level'],config['size'])
    games=records(run)
    assert all(g['id']==i+1 and tuple(g[k] for k in ('mode','level','pair','white'))==jobs[i] for i,g in enumerate(games))
    (run/'pause').unlink(missing_ok=True)
    export(run,games)
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    progress=dict(total=len(jobs),done=len(games),state='running',pid=os.getpid(),ply=0)
    def report(ply=0,force=False):
        if not force and time.monotonic()-report.last<.65:return
        report.last=time.monotonic()
        progress.update(ply=ply,updated=time.time())
        save(run/'progress.json',progress)
    report.last=0;report(force=True)
    engines=[]
    try:
        screen=None
        if config['kind']=='screen':
            from screenbench import Screen
            screen=Screen(config['seconds'])
        tb=chess.syzygy.open_tablebase(str(TABLES)) if TABLES.is_dir() else chess.syzygy.Tablebase()
        for i in range(2):
            e=chess.engine.SimpleEngine.popen_uci(str(SF),timeout=25)
            engines.append(e)
            opts={'Threads':max(1,min(10,(os.cpu_count() or 2)-2)),'Hash':1024,'Skill Level':20,'UCI_LimitStrength':False}
            if TABLES.is_dir() and any(TABLES.glob('*.rtbw')):
                opts.update(SyzygyPath=str(TABLES),SyzygyProbeLimit=5)
            e.configure(opts)
            e.ping()
        (run/'matches.pgn').write_text(''.join(g['pgn']+'\n\n' for g in games))
        for i in range(len(games),len(jobs)):
            if stopping():break
            mode,level,_,white=jobs[i]
            progress.update(mode=mode,level=level,white=white);report(force=True)
            game=play(engines,tb,jobs[i],i+1,screen,report)
            if game is None:break
            save(run/'games'/('%05d.json'%(i+1)),game)
            with (run/'matches.pgn').open('a') as fh:fh.write(game['pgn']+'\n\n')
            games.append(game)
            export(run,games)
            progress['done']=len(games)
            report(force=True)
        progress['state']='complete' if len(games)==len(jobs) else 'paused'
    except BaseException as e:
        progress.update(state='error',error=str(e)[:260])
        (run/'error.log').write_text(traceback.format_exc())
        raise
    finally:
        report(force=True)
        for e in engines:
            try:e.quit()
            except Exception:e.close()
        lock.close()
def remove_finished_job():
    # launchctl submit can restart even a cleanly exited job. Retire only
    # this panel-created job after its files are flushed and engines closed.
    if sys.platform!='darwin' or os.getppid()!=1:return
    import subprocess,re
    ctl='/bin/launchctl'
    jobs=subprocess.run([ctl,'list'],capture_output=True,text=True)
    for line in jobs.stdout.splitlines():
        fields=line.split()
        if len(fields)!=3 or fields[0]!=str(os.getpid()):continue
        label=fields[2]
        if re.fullmatch(r'io[.]github[.]maksimslatov[.]ChessLabVision[.]run[0-9A-Fa-f-]{36}',label):
            sys.stdout.flush()
            sys.stderr.flush()
            os.execv(ctl,[ctl,'remove',label])

if __name__=='__main__':
    kind,mode,level,size,secs,identity=sys.argv[1:]
    if kind not in ('engine','screen') or mode not in [*MODES,'all'] or level not in [*map(str,LEVELS),'all'] or size not in ('2','10','50','full') or secs not in ('60','180','600') or not identity.isalnum():raise ValueError
    try:
        execute(DATA/identity,dict(kind=kind,mode=mode,level=level,size=size,seconds=int(secs)))
    finally:
        remove_finished_job()
