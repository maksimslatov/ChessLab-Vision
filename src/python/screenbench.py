"""Controlled off-screen board fixture. It does not access the user's display or mouse."""
import time
from PIL import Image,ImageDraw
from pathlib import Path
import chess
import vision

class Screen:
    def __init__(self,seconds):
        self.seconds=seconds
        self.pieces={p.stem:Image.open(p).convert('RGBA') for p in (Path(__file__).parent/'benchpieces').glob('*.png')}
        self.board_image=Image.new('RGB',(640,640))
        draw=ImageDraw.Draw(self.board_image)
        for i in range(64):
            x,y=80*(i%8),80*(i//8)
            draw.rectangle((x,y,x+79,y+79),fill='#72938a' if (i%8+i//8)%2 else '#efeada')
        vision.recognize(self.render(chess.Board(),True))

    @staticmethod
    def xy(sq,white):
        x,y=chess.square_file(sq),chess.square_rank(sq)
        return ((x if white else 7-x)*80+40,(7-y if white else y)*80+40)
    def render(self,b,white):
        im=self.board_image.copy()
        for sq,piece in b.piece_map().items():
            x,y=self.xy(sq,white)
            if piece.piece_type==chess.KING and b.is_check() and b.turn==piece.color:
                ImageDraw.Draw(im).rectangle((x-40,y-40,x+39,y+39),fill='#ff3838')
            sprite=self.pieces[('w' if piece.color else 'b')+piece.symbol().upper()]
            im.paste(sprite,(x-36,y-36),sprite)
        return im
    def verify(self,b,white,confidence):
        frame=self.render(b,white)
        read=vision.recognize(frame)
        truth=''.join(b.piece_at(i^56).symbol() if b.piece_at(i^56) else '.' for i in range(64))
        if read['board']!=truth or read['confidence']<confidence:
            raise RuntimeError('Görüntü doğrulanamadı. Maç skora eklenmedi. '+b.fen())
    def read(self,b,white,mode):
        interval={'ultra':.06,'bullet':.08,'blitz':.08}.get(mode,.16)
        time.sleep(interval/2)
        start=time.monotonic()
        self.verify(b,white,.60)
        time.sleep(max(0,interval-(time.monotonic()-start)))
        self.verify(b,white,.60)
        return 2
    def confirm(self,b,move,white,mode):
        self.verify(b,white,.90)
        for sq in (move.from_square,move.to_square):
            x,y=self.xy(sq,white)
            recovered=chess.square(x//80,7-y//80) if white else chess.square(7-x//80,y//80)
            if recovered!=sq:raise RuntimeError('Kare eşleşmedi.')
        time.sleep(5*(.018 if mode in ['ultra','bullet','blitz'] else .065))
        return 1
