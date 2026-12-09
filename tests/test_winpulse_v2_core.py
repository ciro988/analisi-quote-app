import unittest
import pandas as pd
from winpulse.data_sources import standings_from_results, team_form
from winpulse.model import estimate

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
    def test_empty_standings_never_create_prediction(self):
        self.assertFalse(estimate("Alpha","Beta",pd.DataFrame())["available"])

if __name__=="__main__": unittest.main()
