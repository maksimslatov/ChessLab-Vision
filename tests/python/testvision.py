"""Smoke test the actual model without reading a display."""
import chess
from screenbench import Screen
reader = Screen(60)
board = chess.Board()
for san in ('e4','e5','Nf3','Nc6'):
    board.push_san(san)
    for white in (True,False):
        reader.verify(board,white,.9)
print('Both board orientations passed')
