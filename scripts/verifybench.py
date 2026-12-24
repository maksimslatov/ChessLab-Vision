"""Verify the saved moves, adjudications, color schedule and statistics offline."""
import csv,io,json,sys,time,os
from pathlib import Path
import chess.pgn,chess.syzygy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src/python"))
import benchrun as run
from benchstats import summarize

def check(folder):
    cfg=json.loads((folder/'config.json').read_text())
    schedule=run.plan(cfg['mode'],cfg['level'],cfg['size'])
    games=run.records(folder)
    count=len(games)
    with (folder/'results.csv').open() as f:
        rows=list(csv.DictReader(f))
    stats=json.loads((folder/'summary.json').read_text())
    pgn=(folder/'matches.pgn').read_text()
    assert pgn==''.join(g['pgn']+'\n\n' for g in games)
    assert len(rows)==count and stats==summarize(games)
    total=0
    with (chess.syzygy.open_tablebase(str(run.TABLES)) if run.TABLES.is_dir() else chess.syzygy.Tablebase()) as tables:
        for serial,(record,row) in enumerate(zip(games,rows),1):
            mode,level,pair,white=schedule[serial-1]
            assert record['id']==serial
            assert all(row[key]==str(record[key]) for key in row)
            assert tuple(record[key] for key in ('mode','level','pair','white'))==(mode,level,pair,white)
            game=chess.pgn.read_game(io.StringIO(record['pgn']))
            assert not game.errors and int(game.headers['Round'])==serial
            assert game.headers['White' if white else 'Black']=='ChessLab Vision / '+mode
            moves=list(game.mainline_moves())
            board=run.opening(pair,level)
            start=board.ply()
            assert moves[:start]==board.move_stack and len(moves)==record['plies']+start
            for move in moves[start:]:
                assert board.is_legal(move)
                board.push(move)
            total+=len(moves)
            outcome=run.result_of(board,tables)
            if record['why']=='Time forfeit':
                assert cfg['kind']=='screen'
                outcome=('0-1' if board.turn else '1-0','Time forfeit')
            if not outcome and record['plies']==400:outcome=('1/2-1/2','400 ply cap')
            assert outcome==(record['result'],record['why']),serial
            assert game.headers['Result']==record['result']
            assert record['score']==(.5 if record['result']=='1/2-1/2' else int(white==(record['result']=='1-0')))
    print(count,'/',len(schedule),'games verified,',total,'plies',stats['total'],flush=True)
    return count,len(schedule),total

if __name__=='__main__':
    assert sys.argv[1].isalnum()
    folder=run.DATA/sys.argv[1]
    if '--finish' in sys.argv:
        while True:
            progress=json.loads((folder/'progress.json').read_text())
            if progress['state']=='complete':break
            if progress['state']!='running':sys.exit(0)
            os.kill(progress['pid'],0)
            time.sleep(15)
    n,target,plies=check(folder)
    if n==target:
        (folder/'Dogrulama.txt').write_text(f'{n} maç ve açılışlar dahil {plies} yarım hamle kontrol edildi. PGN, hamlelerin yasallığı, sonuçlar, renk dağılımı, CSV ve özet kayıtları tutarlı.\n')
