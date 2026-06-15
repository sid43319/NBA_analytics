import sys
import unittest
from pathlib import Path

import pandas as pd


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import analyze as Analyze
import trades


class NetRatingFallbackTests(unittest.TestCase):
    def setUp(self):
        self.players = pd.DataFrame(
            {
                "PLAYER_NAME": ["A", "B"],
                "SEASON": ["2023-24", "2023-24"],
                "AGE": [25, 25],
                "GP": [70, 70],
                "PTS": [1750.0, 1050.0],
                "REB": [350.0, 350.0],
                "AST": [490.0, 280.0],
                "STL": [84.0, 56.0],
                "BLK": [35.0, 28.0],
                "FGA": [1300.0, 900.0],
                "FTA": [400.0, 250.0],
                "MIN": [2400.0, 2000.0],
                "PLUS_MINUS": [350.0, -140.0],
            }
        )

    def test_traditional_csv_uses_explicit_fallback(self):
        result = Analyze.compute_trade_value(self.players)
        self.assertEqual(set(result["model_profile"]), {"traditional_plus_minus"})
        self.assertAlmostEqual(result.loc[0, "PLUS_MINUS_PER_GAME"], 5.0)

    def test_advanced_data_uses_net_rating_profile(self):
        advanced = self.players.assign(
            NET_RATING=[8.0, -3.0],
            USG_PCT=[0.28, 0.20],
            PIE=[0.18, 0.10],
            AST_PCT=[0.35, 0.20],
            DEF_RATING=[5.0, 2.0],
        )
        result = Analyze.compute_trade_value(advanced)
        self.assertEqual(set(result["model_profile"]), {"advanced_net_rating"})

    def test_missing_net_rating_is_not_faked_as_zero(self):
        stats = trades.extract_player_stats_for_comparison(self.players, "A", "2023-24")
        self.assertIsNone(stats["net_rating"])

        trade_row = pd.Series(
            {"pts": 25.0, "reb": 5.0, "ast": 7.0, "net_rating": 15.0,
             "ts_pct": 0.60, "player_age": 25}
        )
        distance_without_net = trades._compute_similarity(stats, trade_row)
        stats["net_rating"] = 0.0
        distance_with_fake_zero = trades._compute_similarity(stats, trade_row)
        self.assertLess(distance_without_net, distance_with_fake_zero)

    def test_per_game_source_is_not_divided_twice(self):
        per_game_players = self.players.copy()
        per_game_players[["PTS", "REB", "AST"]] = (
            per_game_players[["PTS", "REB", "AST"]]
            .div(per_game_players["GP"], axis=0)
        )
        stats = trades.extract_player_stats_for_comparison(
            per_game_players, "A", "2023-24"
        )
        self.assertAlmostEqual(stats["pts"], 25.0)
        self.assertAlmostEqual(stats["reb"], 5.0)
        self.assertAlmostEqual(stats["ast"], 7.0)


if __name__ == "__main__":
    unittest.main()
