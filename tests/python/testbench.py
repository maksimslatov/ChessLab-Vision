"""Offline tournament regression checks. No real engine or user events."""
import json,io,tempfile,unittest
from unittest.mock import patch,MagicMock
from pathlib import Path
import benchrun as br
import benchstats as bs
import chess.pgn

class Tournament(unittest.TestCase):
    def test_schedule(self):
        plan=br.plan('ultra','all','full')
        self.assertEqual(len(plan),700)
        self.assertEqual(len(br.plan('all','all','full')),4200)
        for level,n in br.LEVELS.items():
            self.assertEqual(sum(l==level for m,l,i,c in plan),n)
        for i in range(0,700,2):
            mode,level,pair,color=plan[i]
            self.assertTrue(color)
            self.assertEqual(plan[i+1],(mode,level,pair,False))
            self.assertTrue(br.opening(pair,level).is_valid())

    def test_estimate(self):
        games=[dict(pair=i,score=.5,white=c,level=3000,seconds=1,why='draw',frames=0) for i in range(50) for c in (True,False)]
        games+=[dict(games[0],pair=51,score=1),dict(games[1],level=0,score=0),dict(games[0],level=0,score=0)]
        r=bs.stats(games)
        self.assertEqual((r['pairs'],r['rating'],r['w'],r['l']),(50,3000,1,2))
        self.assertTrue(r['low']<3000<r['high'])
        self.assertIsNone(bs.invert([3000],1))
        self.assertEqual(bs.invert([2000,3000],.5),2500)

    def test_resume(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(br,'DATA',Path(tmp)),patch.object(br.chess.engine.SimpleEngine,'popen_uci',return_value=MagicMock()),patch.object(br.chess.syzygy,'open_tablebase'):
            dest=br.DATA/'Test'
            cfg=dict(kind='engine',mode='ultra',level='3190',size='2',seconds=60)
            def fake(engines,tb,spec,serial,screen,status):
                if serial==1:(dest/'pause').touch()
                m,l,i,c=spec
                return dict(mode=m,level=l,pair=i,white=c,id=serial,score=.5,result='1/2-1/2',why='draw',seconds=1,frames=0,pgn='[Round "'+str(serial)+'"]\n\n1/2-1/2')
            with patch.object(br,'play',side_effect=fake):
                br.execute(dest,cfg)
                self.assertEqual(json.loads((dest/'progress.json').read_text())['state'],'paused')
                self.assertEqual(len(br.records(dest)),1)
                br.execute(dest,cfg)
                self.assertEqual(json.loads((dest/'progress.json').read_text())['state'],'complete')
                self.assertEqual(len(br.records(dest)),2)
                self.assertIn("Tournament results",(dest/"Report.md").read_text())
                self.assertIn("Turnuva sonuçları",(dest/"Rapor.md").read_text())
                self.assertEqual(len((dest/'results.csv').read_text().splitlines()),3)
                self.assertEqual((dest/'matches.pgn').read_text().count('[Round '),2)
                self.assertEqual(json.loads((dest/'summary.json').read_text())['modes']['ultra']['pairs'],1)
    def test_red(self):
        from screenbench import Screen
        s=Screen(60)
        s.verify(chess.Board('1r5r/2R5/4k3/2b1Pp2/p4P2/2P4p/1P2N1K1/3R4 w - - 0 63'),True,.9)
        for c in [True,False]:s.verify(chess.Board(),c,.9)
if __name__=='__main__':unittest.main()
