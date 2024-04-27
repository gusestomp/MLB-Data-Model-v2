import json

f = open('json_data/short_test.json','r',encoding='utf-8')
mlb_data_obj = json.load(f)

# for i in mlb_data_obj['dates']:
#     # PRINTING HERE BREAKS UP THE DATA BY DAY
#     for x in i['games']:
#         # PRINTING HERE BREAKS THE DATA UP BY GAME
#         break

"""
DATES OF GAMES
TEAMS
STADIUMS
"""


class Game:
    def __init__(self, gameDate, gamePk):
        self.gameDate = gameDate
        self.gamePk = gamePk

class Teams:
    def __init__(self, away_name, home_name):
        self.away_name, self.home_name = away_name, home_name


