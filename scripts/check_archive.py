"""Replay the archived Ultra games and compare CSV results to the PGN."""
import csv
from pathlib import Path
from collections import Counter
import chess.pgn

folder = Path(__file__).resolve().parents[1] / 'benchmarks' / 'ultra-130'
with (folder/'results.csv').open() as stream:
    rows = list(csv.DictReader(stream))
assert len(rows) == 130
scores = Counter()
openings = {}
plies = 0
with (folder/'matches.pgn').open() as stream:
    for index, row in enumerate(rows, 1):
        game = chess.pgn.read_game(stream)
        assert game and not game.errors
        assert row['mode']=='ultra' and row['id']==str(index)==game.headers['Round']
        assert game.headers['Result']==row['result'] and game.headers['Termination']==row['why']
        white = row['white']=='True'
        assert game.headers['White' if white else 'Black']=='Satranç Lab / ultra'
        label = row['level'] if row['level']!='0' else 'Open'
        assert game.headers['Black' if white else 'White']=='Stockfish 19 / '+label
        score = .5 if row['result']=='1/2-1/2' else int(white==(row['result']=='1-0'))
        assert score==float(row['score'])
        scores[score]+=1
        board=game.board()
        moves=list(game.mainline_moves())
        start=int(game.headers['OpeningPlies'])
        assert len(moves)==start+int(row['plies'])
        pair=(row['level'],row['pair'])
        entry=openings.setdefault(pair,{})
        assert white not in entry
        entry[white]=moves[:start]
        for move in moves:
            assert board.is_legal(move)
            board.push(move)
            plies+=1
        if board.is_game_over():
            assert board.result()==row['result']
    assert chess.pgn.read_game(stream) is None
assert len(openings)==65 and all(pair[True]==pair[False] for pair in openings.values())
assert scores=={1:104,.5:24,0:2} and plies==14029
print('Verified 130 games, 65 opening pairs, 14,029 legal plies and matching scores')
