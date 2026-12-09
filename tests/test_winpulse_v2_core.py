import unittest
import pandas as pd
from winpulse.data_sources import standings_from_results, team_form
from winpulse.model import estimate
from advanced_prediction_engine import estimate_first_half_intelligence

class WinpulseV2CoreTests(unittest.TestCase):
    def setUp(self):
        self.matches=pd.DataFrame([
            {"date":pd.Timestamp(f"2026-08-{day:02d}",tz="UTC"),"home":home,"away":away,"ft_home":hg,"ft_away":ag}
            for day,home,away,hg,ag in [
                (1,"Alpha","Beta",2,0),(8,"Beta","Alpha",1,1),(15,"Alpha","Gamma",3,1),
                (22,"Gamma","Beta",0,2),(29,"Beta","Gamma",2,2),(30,"Alpha","Beta",1,0),
                (31,"Gamma","Alpha",0,2),(2,"Beta","Alpha",0,1),(3,"Alpha","Gamma",2,0),(4,"Gamma","Beta",1,1)]
        ])
    def test_standings_are_computed_from_completed_scores(self):
        table=standings_from_results(self.matches)
        alpha=table[table.Squadra=="Alpha"].iloc[0]
        self.assertEqual(int(alpha.PG),7); self.assertEqual(int(alpha.Pt),19)
    def test_team_form_is_recent_first(self):
        self.assertEqual(team_form(self.matches,"Alpha")["matches"],5)
    def test_model_requires_minimum_sample(self):
        table=standings_from_results(self.matches)
        result=estimate("Alpha","Beta",table,self.matches)
        self.assertTrue(result["available"]); self.assertIn("1X",result["markets"])
    def test_first_half_parser_accepts_ht_result_score(self):
        rows = []
        for index in range(5):
            rows.append({"home": "Home FC", "away": f"Other {index}", "ht_result": "1-0"})
            rows.append({"home": f"Other {index}", "away": "Away FC", "ht_result": "0:1"})
        result = estimate_first_half_intelligence("Home FC", "Away FC", rows)
        self.assertTrue(result["available"])
        self.assertEqual(result["sample"], {"home": 5, "away": 5})

    def test_first_half_markets_use_halftime_scores_and_require_sample(self):
        rows=[]
        for i in range(6):
            rows.append({"home":"Alpha","away":f"Rival {i}","ht_home":1 if i%2==0 else 0,"ht_away":0})
            rows.append({"home":f"Rival {i}","away":"Beta","ht_home":0,"ht_away":1 if i%2==0 else 0})
        result=estimate_first_half_intelligence("Alpha","Beta",rows)
        self.assertTrue(result["available"])
        self.assertIn("Over 0.5 primo tempo",result["markets"])
        self.assertIn("1X primo tempo",result["markets"])
        self.assertAlmostEqual(result["markets"]["Over 0.5 primo tempo"]+result["markets"]["Under 0.5 primo tempo"],100.0,places=1)

    def test_first_half_without_halftime_scores_is_unavailable(self):
        result=estimate_first_half_intelligence("Alpha","Beta",[])
        self.assertFalse(result["available"])
        self.assertIn("insufficienti",result["reason"])

    def test_empty_standings_never_create_prediction(self):
        self.assertFalse(estimate("Alpha","Beta",pd.DataFrame())["available"])

if __name__=="__main__": unittest.main()
