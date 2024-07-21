# manual_mlbMain.py

from db_config import db_config
import pprint as pp
from datetime import datetime as dt, timedelta
import requests as rq
import httpx
# USED FOR INSERTING INTO POSTGRES DATABASE
import psycopg2
from psycopg2 import Error
from psycopg2.extras import execute_values, execute_batch
from psycopg2.extensions import AsIs
# USED FOR CONVERTING TIME FROM UTC -> LOCAL
from dateutil import tz, parser
from decimal import Decimal
from simple_term_menu import TerminalMenu
from math import inf
import pytz


headers = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4.1 Safari/605.1.15'
}

"""
- Base MLB API: https://statsapi.mlb.com/api/v1/
    -> Today Schedule: https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1
    -> Date Range Schedule: https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={YYYY-MM-DD}&endDate={YYYY-MM-DD}
    -> Game: https://statsapi.mlb.com/api/v1.1/game/{gameID}/feed/live


- Default DraftKings API: https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/
- Full Game Lines (493) - Moneyline, Run Line, Total: https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/84240?format=json
- First 5 Innings (729) - Moneyline, Run Line, Total: https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/84240/categories/729?format=json
- X Inning - Team Totals: https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/84240/categories/729/subcategories/12859?format=json
"""


def check_and_update_strings(**kwargs):
    """
    Takes any number of keyword arguments (string variables) and sets the blank ones to None.
    Returns a dictionary with the updated variables.
    """
    updated_vars = {}

    def isStringBlank(string):
        """
        Returns True if the input string is blank (empty or contains only whitespace characters),
        False otherwise.
        """
        if not string or string.isspace():
            return True
        else:
            return False

    for var_name, var_value in kwargs.items():
        if isStringBlank(var_value):
            updated_vars[var_name] = None
        else:
            updated_vars[var_name] = var_value

    return updated_vars


def getClosestF5TotalRunsLine(over, under):
    """
    This function finds the closest F5 total runs line(s) given two dictionaries, 'over' and 'under', representing the over and under odds for various total run lines.

    Args:
        over (dict): A dictionary where the keys are the total run lines and the values are the corresponding over odds.
        under (dict): A dictionary where the keys are the total run lines and the values are the corresponding under odds.

    Returns:
        tuple: A tuple containing two dictionaries:
            1. closest_over: A dictionary containing the closest over odds, where the keys are the total run lines and the values are the corresponding over odds.
            2. closest_under: A dictionary containing the closest under odds, where the keys are the total run lines and the values are the corresponding under odds.

    The function calculates the absolute difference between each odds value and 110 (the standard odds value), and finds the line(s) where the sum of the over and under absolute differences is minimized. If multiple lines have the same minimum sum of absolute differences, all of those lines are included in the returned dictionaries.
    """

    def abs_diff(odds):
        return abs(odds + 110)

    closest_lines = []
    min_diff_sum = inf

    for line in set(over.keys()) & set(under.keys()):
        over_diff = abs_diff(over[line])
        under_diff = abs_diff(under[line])
        diff_sum = over_diff + under_diff

        if diff_sum < min_diff_sum:
            min_diff_sum = diff_sum
            closest_lines = [(line, over[line], under[line])]
        elif diff_sum == min_diff_sum:
            closest_lines.append((line, over[line], under[line]))

    closest_over = {line: odds_over for line, odds_over, _ in closest_lines}
    closest_under = {line: odds_under for line, _, odds_under in closest_lines}

    return closest_over, closest_under


def getClosestF5RunlineLine(away, home):
    """
    This function finds the closest F5 runline odds for both the away and home teams given two dictionaries, 'away' and 'home', representing the away and home runline odds.

    Args:
        away (dict): A dictionary where the keys are the runline values and the values are the corresponding away odds.
        home (dict): A dictionary where the keys are the runline values and the values are the corresponding home odds.

    Returns:
    tuple: A tuple containing two tuples:
        1. The first tuple contains the away runline value and the corresponding away odds that are closest to -110.
        2. The second tuple contains the home runline value and the corresponding home odds that are closest to -110.

    The function calculates the absolute difference between each odds value and -110 (the standard runline odds value) for both the away and home dictionaries. It then finds the indices of the values with the minimum absolute difference for each dictionary. If the chosen runline values are the same for both away and home, the function swaps the away index to ensure different runline values are returned.
    """

    away_keys = list(away.keys())
    away_values = list(away.values())
    home_keys = list(home.keys())
    home_values = list(home.values())

    # Find the index of the value closest to -110 in each dictionary
    away_diffs = [abs(value + 110) for value in away_values]
    away_idx = away_diffs.index(min(away_diffs))
    home_diffs = [abs(value + 110) for value in home_values]
    home_idx = home_diffs.index(min(home_diffs))

    # Ensure the chosen keys are different
    if away_keys[away_idx] == home_keys[home_idx]:
        away_idx = 1 - away_idx

    away_key = away_keys[away_idx]
    away_line = away_values[away_idx]
    home_key = home_keys[home_idx]
    home_line = home_values[home_idx]

    return (away_key, away_line), (home_key, home_line)


def convertNameToID(teamName):
    """
    Convert a given name to an ID.

    Parameters: name (str): The name to be converted to an ID.
    Returns: str: The ID generated from the provided name.
    """
    conversionDict = {"ARI": 109, "ATL": 144, "BAL": 110, "BOS": 111, "CHC": 112, "CWS": 145, "CIN": 113, "CLE": 114, "COL": 115, "DET": 116, "MIA": 146, "HOU": 117, "KC": 118, "LAA": 108, "LAD": 119, "MIL": 158, "MIN": 142, "NYM": 121, "NYY": 147, "OAK": 133, "PHI": 143, "PIT": 134, "SD": 135, "SEA": 136, "SFG": 137, "STL": 138, "TB": 139, "TEX": 140, "TOR": 141, "WAS": 120, "NY Mets": 121, "NY Yankees": 147, "LA Angels":  108, "LA Dodgers": 119, "CHI White Sox": 145, "CHI Cubs": 112, "SF": 137}

    for k, v in conversionDict.items():
        if k == teamName:
            return v
    else:
        print(f'Team id not found for {teamName}!')
        return 69


#! [PARTIALLY DONE] GET ALL STATS FOR ALL PLAYERS WHO PLAYED IN A GIVEN GAME
def getSingleGamePlayerStats(gameURLAPI, theGameID, awayTeamName, homeTeamName):
    """Summary:
    HELPER FUNCTION THAT RETRIEVES A SINGULAR GAME'S PLAYER DATA (WILL EVENTUALLY WILL ADD TO DATABASE)
    Args:
        gameURLAPI (STRING): STRING THAT IS USED TO CALL THE MLB'S API DATA
        theGameID (INT): A UNIQUE ID GIVEN TO ANY GAME USED TO CALL MLB'S API DATA
    """
    baseURL = f'https://statsapi.mlb.com'
    useThisURL = baseURL + gameURLAPI

    response = rq.request("GET", useThisURL).json()
    awayPlayers = response.get('liveData').get('boxscore').get('teams').get('away').get('players')
    homePlayers = response.get('liveData').get('boxscore').get('teams').get('home').get('players')

    # print(f'AWAY PLAYERS: {str(numAwayPlayers)}\nHOME players: {str(numHomePlayers)}')
    tempAwayPitchers, tempHomePitchers = [], []
    tempAwayBatters, tempHomeBatters = [], []

    # LOOP THROUGH BOTH AWAY AND HOME PLAYERS STATS AT THE SAME TIME
    for (awayKey, awayVal), (homeKey, homeVal) in zip(awayPlayers.items(), homePlayers.items()):
        # GET POSITION NUMBER OF BOTH AWAY AND HOME PLAYERS
        awayPosition = awayVal['position']['abbreviation']
        homePosition = homeVal['position']['abbreviation']
        # IF BOTH AWAY AND HOME PLAYERS ARE PITCHERS
        if awayPosition == 'P' and homePosition == 'P':
            awayPerson, homePerson = awayVal['person'], homeVal['person']
            awayPName, awayPID = awayPerson['fullName'], awayPerson['id']
            homePName, homePID = homePerson['fullName'], homePerson['id']
            awayPitchingStats = awayVal['stats']['pitching']
            homePitchingStats = homeVal['stats']['pitching']

            if len(awayPitchingStats) != 0 and len(homePitchingStats) != 0:
                tempAwayPitchers.append(awayPName)
                tempHomePitchers.append(homePName)

            elif len(awayPitchingStats) != 0 or len(homePitchingStats) != 0:
                if len(awayPitchingStats) != 0:
                    tempAwayPitchers.append(awayPName)
                else:
                    print(
                        f'{awayPName} [{awayPID}] did not pitch today for {homeTeamName}.')

                if len(homePitchingStats) != 0:
                    tempHomePitchers.append(homePName)
                else:
                    print(
                        f'{homePName} [{homePID}] did not pitch today for {homeTeamName}.')

            elif len(awayPitchingStats) == 0 and len(homePitchingStats) == 0:
                print(
                    f'{awayPName} [{awayPID}] did not pitch today for {awayTeamName}.')
                print(
                    f'{homePName} [{homePID}] did not pitch today for {homeTeamName}.')

            else:
                print('oh shit something not good happened in length of pitcher stats')

        # IF EITHER AWAY OR HOME PLAYER IS A PITCHER
        elif awayPosition == 'P' or homePosition == 'P':
            # IF AWAY PLAYER IS P, THEN HOME PLAYER IS POSITION PLAYER
            if awayPosition == 'P':
                awayPerson, homePerson = awayVal['person'], homeVal['person']
                awayPName, awayPID = awayPerson['fullName'], awayPerson['id']
                homeBName, homeBID = homePerson['fullName'], homePerson['id']
                awayPitchingStats = awayVal['stats']['pitching']

                homeBattingStats = homeVal['stats']['batting']
                # CHECK TO SEE IF GAME STATS ARE EMPTY
                if len(awayPitchingStats) != 0:
                    print(f'{awayPName} [{awayPosition}] has ID: {awayPID}')
                    pp.pprint(awayPitchingStats)
                    tempAwayPitchers.append(awayPName)
                else:
                    print(
                        f'{awayPName} [{awayPosition}] has ID: {awayPID}. (DID NOT PLAY)')

                if len(homeBattingStats) != 0:
                    print(f'{homeBName} [{homePosition}] has ID: {homeBID}')
                    pp.pprint(homeBattingStats)
                    tempHomeBatters.append(homeBName)
                else:
                    print(
                        f'{homeBName} [{homePosition}] has ID: {homeBID} (DID NOT PLAY)')

            if homePosition != 'P':
                awayPerson, homePerson = awayVal['person'], homeVal['person']
                awayBName, awayBID = awayPerson['fullName'], awayPerson['id']
                homePName, homePID = homePerson['fullName'], homePerson['id']
            # IF HOME PLAYER IS P, THEN AWAY PLAYER IS POSITION PLAYER
                awayBattingStats = awayVal['stats']['batting'],
                homePitchingStats = homeVal['stats']['pitching']

                # CHECK TO SEE IF GAME STATS ARE EMPTY
                if len(awayBattingStats) != 0:
                    print(f'{awayBName} [{awayPosition}] has ID: {awayBID}')
                    pp.pprint(awayBattingStats)
                    tempAwayBatters.append(awayBName)
                else:
                    print(
                        f'{awayBName} [{awayPosition}] has ID: {awayBID}. (DID NOT PLAY)')

                if len(homePitchingStats) != 0:
                    print(f'{homePName} [{homePosition}] has ID: {homePID}')
                    tempHomePitchers.append(homePName)
                else:
                    print(
                        f'{homePName} [{homePosition}] has ID: {homePID} (DID NOT PLAY)')

        # IF BOTH PLAYERS ARE POSITION PLAYERS
        else:
            awayPerson, homePerson = awayVal['person'], homeVal['person']
            awayBattingStats, homeBattingStats = awayVal['stats']['batting'], homeVal['stats']['batting']
            awayBName, awayBID = awayPerson['fullName'], awayPerson['id']
            homeBName, homeBID = homePerson['fullName'], homePerson['id']

            # CHECK TO SEE IF GAME STATS ARE EMPTY
            if len(awayBattingStats) != 0:
                print(f'{awayBName} [{awayPosition}] has ID: {awayBID}')
                pp.pprint(awayBattingStats)
                tempAwayBatters.append(awayBName)
            else:
                print(
                    f'{awayBName} [{awayPosition}] has ID: {awayBID} (DID NOT PLAY)')

            if len(homeBattingStats) != 0:
                print(f'{homeBName} [{homePosition}] has ID: {homeBID}')
                pp.pprint(homeBattingStats)
                tempHomeBatters.append(homeBName)
            else:
                print(
                    f'{homeBName} [{homePosition}] has ID: {homeBID} (DID NOT PLAY)')

    print('\n\nAWAY PITCHERS:', tempAwayPitchers)
    print('AWAY BATTERS:', tempAwayBatters, '\n\n')
    print('HOME PITCHERS:', tempHomePitchers)
    print('HOME BATTERS:', tempHomeBatters, '\n\n')


def returnListOfIDs(startDateString, endDateString=None):
    if endDateString == None:
        url = f'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={startDateString}&endDate={startDateString}'
    else:
        url = f'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={startDateString}&endDate={endDateString}'

    response = rq.request("GET", url).json()
    data = response.get('dates')

    gameIDList = []
    for thing in data:
        for i in thing.get('games'):
            # IF A GIVEN GAME'S STATUS IS FINAL
            if i.get('status').get('statusCode') == 'F':
                gameID = int(i.get('gamePk'))
                gameIDList.append(gameID)

    print('The length of gameID list (returnListOfIDs) is:', len(gameIDList))
    return gameIDList


def getGameRosterIDs(gameLink):
    gameLink = '/api/v1.1/game/746450/feed/live'
    gameURL = f'https://statsapi.mlb.com{gameLink}'

    r = rq.request("GET", gameURL).json()
    awayPitchers, homePitchers = r.get('liveData').get('boxscore').get('teams').get('away').get('pitchers'), r.get('liveData').get('boxscore').get('teams').get('home').get('pitchers')
    pitchersList = awayPitchers + homePitchers

    awayBatters, homeBatters = r.get('liveData').get('boxscore').get('teams').get('away').get('batters'), r.get('liveData').get('boxscore').get('teams').get('home').get('batters')
    battersList = awayBatters + homeBatters

    return pitchersList, battersList


# def getGamePlayerStats(gameLink):
def getGamePlayerStats():
    # FOR TESTING
    gameLink = '/api/v1.1/game/746450/feed/live'
    gameURL = f'https://statsapi.mlb.com{gameLink}'

    # helper function: gets a list of pitchers and batters (respectively) who saw action in the game
    pitchersList, battersList = getGameRosterIDs('asdf')
    pitchersLength, battersLength = len(pitchersList), len(battersList)
    totalLength = pitchersLength + battersLength
    print(f'Helper function returns {totalLength} total players. {pitchersLength} pitchers and {battersLength} batters.\n')

    pitchersCount, battersCount = 0, 0
    allPitcherTuple, allBatterTuple = (), ()

    r = rq.request("GET", gameURL).json()

    gameID = int(r.get('gameData').get('game').get('pk'))

    # 52 total  (26 each)
    awayD, homeD = r.get('liveData').get('boxscore').get('teams').get('away').get('players'), r.get('liveData').get('boxscore').get('teams').get('home').get('players')

    # -- iterate through all of the away players in the json
    for awayID, awayVals in awayD.items():
        awayID = int(awayID.strip('ID'))
        if awayID in pitchersList:
            awayPStats = awayVals.get('stats').get('pitching')
            #! FIGURE OUT PLAYER POSITIONS
            primary_pos, secondary_pos, tertiary_pos = 0, 0, 0

            innings_pitched, runs_allowed, earned_runs_allowed, pitch_count, strikes_thrown, balls_thrown, batters_faced, hits, doubles, triples, home_runs, walks, int_walks, hit_by_pitch, strikeouts, save_opportunities, saves, saves_blown, holds, earned_win, earned_loss, started_game, ended_game, complete_game = 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, False, False, False, False, False

            # -- iterate through a given player's pitching game stats and retrieve necessary data
            for k, v in awayPStats.items():
                if k == 'inningsPitched':
                    innings_pitched = float(v)
                elif k == 'runs':
                    runs_allowed = int(v)
                elif k == 'earnedRuns':
                    earned_runs_allowed = int(v)
                elif k == 'numberOfPitches':
                    pitch_count = int(v)
                elif k == 'strikes':
                    strikes_thrown = int(v)
                elif k == 'balls':
                    balls_thrown = int(v)
                elif k == 'battersFaced':
                    batters_faced = v
                elif k == 'hits':
                    hits = int(v)
                elif k == 'doubles':
                    doubles = int(v)
                elif k == 'triples':
                    triples = int(v)
                elif k == 'homeRuns':
                    home_runs = int(v)
                elif k == 'baseOnBalls':
                    walks = int(v)
                elif k == 'intentionalWalks':
                    int_walks = int(v)
                elif k == 'hitByPitch':
                    hit_by_pitch = int(v)
                elif k == 'strikeOuts':
                    strikeouts = int(v)
                elif k == 'saveOpportunities':
                    save_opportunities = int(v)
                elif k == 'saves':
                    saves = int(v)
                elif k == 'blownSaves':
                    saves_blown = int(v)
                elif k == 'holds':
                    holds = int(v)
                if k == 'wins' and v == 1:
                    earned_win = True
                if k == 'losses' and v == 1:
                    earned_loss = True
                if k == 'gamesStarted' and v == 1:
                    started_game = True
                if k == 'gamesFinished' and v == 1:
                    ended_game = True
                if k == 'completeGames' and v == 1:
                    complete_game = True

            tempTuple = (gameID, awayID, innings_pitched, runs_allowed, earned_runs_allowed, pitch_count, strikes_thrown, balls_thrown, batters_faced, hits, doubles, triples, home_runs, walks, int_walks, hit_by_pitch, strikeouts, save_opportunities, saves, saves_blown, holds, earned_win, earned_loss, started_game, ended_game, complete_game),
            allPitcherTuple += tempTuple
            pitchersCount += 1

        if awayID in battersList:
            awayBStats = awayVals.get('stats').get('batting')
            #! FIGURE OUT PLAYER POSITIONS
            primary_pos, secondary_pos, tertiary_pos = 0, 0, 0

            plate_appearances, at_bats, hits, doubles, triples, home_runs, runs, rbis, strikeouts, walks, int_walks, hit_by_pitch, stolen_bases, caught_stealing, sac_flies, sac_bunts, left_on_base, gidp = 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0

            for k, v in awayBStats.items():
                if k == "plateAppearances":
                    plate_appearances = int(v)
                elif k == "atBats":
                    at_bats = int(v)
                elif k == "hits":
                    hits = int(v)
                elif k == "doubles":
                    doubles = int(v)
                elif k == "triples":
                    triples = int(v)
                elif k == "homeRuns":
                    home_runs = int(v)
                elif k == "runs":
                    runs = int(v)
                elif k == "rbi":
                    rbis = int(v)
                elif k == "strikeOuts":
                    strikeouts = int(v)
                elif k == "baseOnBalls":
                    walks = int(v)
                elif k == "intentionalWalks":
                    int_walks = int(v)
                elif k == "hitByPitch":
                    hit_by_pitch = int(v)
                elif k == "stolenBases":
                    stolen_bases = int(v)
                elif k == "caughtStealing":
                    caught_stealing = int(v)
                elif k == "sacFlies":
                    sac_flies = int(v)
                elif k == "sacBunts":
                    sac_bunts = int(v)
                elif k == "leftOnBase":
                    left_on_base = int(v)
                elif k == "groundIntoDoublePlay":
                    gidp = int(v)

            tempTuple = (gameID, awayID, plate_appearances, at_bats, hits, doubles, triples, home_runs, runs, rbis, strikeouts, walks, int_walks, hit_by_pitch, stolen_bases, caught_stealing, sac_flies, sac_bunts, left_on_base, gidp),
            allBatterTuple += tempTuple
            battersCount += 1

    # -- iterate through all of the home players in the json
    for homeID, homeVals in homeD.items():
        homeID = int(homeID.strip('ID'))
        if homeID in pitchersList:
            homePStats = homeVals.get('stats').get('pitching')
            #! FIGURE OUT PLAYER POSITIONS
            primary_pos, secondary_pos, tertiary_pos = 0, 0, 0

            innings_pitched, runs_allowed, earned_runs_allowed, pitch_count, strikes_thrown, balls_thrown, batters_faced, hits, doubles, triples, home_runs, walks, int_walks, hit_by_pitch, strikeouts, save_opportunities, saves, saves_blown, holds, earned_win, earned_loss, started_game, ended_game, complete_game = 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, False, False, False, False, False

            # -- iterate through a given player's pitching game stats and retrieve necessary data
            for k, v in homePStats.items():
                if k == 'inningsPitched':
                    innings_pitched = float(v)
                elif k == 'runs':
                    runs_allowed = int(v)
                elif k == 'earnedRuns':
                    earned_runs_allowed = int(v)
                elif k == 'numberOfPitches':
                    pitch_count = int(v)
                elif k == 'strikes':
                    strikes_thrown = int(v)
                elif k == 'balls':
                    balls_thrown = int(v)
                elif k == 'battersFaced':
                    batters_faced = v
                elif k == 'hits':
                    hits = int(v)
                elif k == 'doubles':
                    doubles = int(v)
                elif k == 'triples':
                    triples = int(v)
                elif k == 'homeRuns':
                    home_runs = int(v)
                elif k == 'baseOnBalls':
                    walks = int(v)
                elif k == 'intentionalWalks':
                    int_walks = int(v)
                elif k == 'hitByPitch':
                    hit_by_pitch = int(v)
                elif k == 'strikeOuts':
                    strikeouts = int(v)
                elif k == 'saveOpportunities':
                    save_opportunities = int(v)
                elif k == 'saves':
                    saves = int(v)
                elif k == 'blownSaves':
                    saves_blown = int(v)
                elif k == 'holds':
                    holds = int(v)
                if k == 'wins' and v == 1:
                    earned_win = True
                if k == 'losses' and v == 1:
                    earned_loss = True
                if k == 'gamesStarted' and v == 1:
                    started_game = True
                if k == 'gamesFinished' and v == 1:
                    ended_game = True
                if k == 'completeGames' and v == 1:
                    complete_game = True

            tempTuple = (gameID, homeID, innings_pitched, runs_allowed, earned_runs_allowed, pitch_count, strikes_thrown, balls_thrown, batters_faced, hits, doubles, triples, home_runs, walks, int_walks, hit_by_pitch, strikeouts, save_opportunities, saves, saves_blown, holds, earned_win, earned_loss, started_game, ended_game, complete_game),
            allPitcherTuple += tempTuple
            pitchersCount += 1

        if homeID in battersList:
            homeBStats = homeVals.get('stats').get('batting')
            #! FIGURE OUT PLAYER POSITIONS
            primary_pos, secondary_pos, tertiary_pos = 0, 0, 0

            plate_appearances, at_bats, hits, doubles, triples, home_runs, runs, rbis, strikeouts, walks, int_walks, hit_by_pitch, stolen_bases, caught_stealing, sac_flies, sac_bunts, left_on_base, gidp = 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0

            for k, v in homeBStats.items():
                if k == "plateAppearances":
                    plate_appearances = int(v)
                elif k == "atBats":
                    at_bats = int(v)
                elif k == "hits":
                    hits = int(v)
                elif k == "doubles":
                    doubles = int(v)
                elif k == "triples":
                    triples = int(v)
                elif k == "homeRuns":
                    home_runs = int(v)
                elif k == "runs":
                    runs = int(v)
                elif k == "rbi":
                    rbis = int(v)
                elif k == "strikeOuts":
                    strikeouts = int(v)
                elif k == "baseOnBalls":
                    walks = int(v)
                elif k == "intentionalWalks":
                    int_walks = int(v)
                elif k == "hitByPitch":
                    hit_by_pitch = int(v)
                elif k == "stolenBases":
                    stolen_bases = int(v)
                elif k == "caughtStealing":
                    caught_stealing = int(v)
                elif k == "sacFlies":
                    sac_flies = int(v)
                elif k == "sacBunts":
                    sac_bunts = int(v)
                elif k == "leftOnBase":
                    left_on_base = int(v)
                elif k == "groundIntoDoublePlay":
                    gidp = int(v)

            tempTuple = (gameID, homeID, plate_appearances, at_bats, hits, doubles, triples, home_runs, runs, rbis, strikeouts, walks, int_walks, hit_by_pitch, stolen_bases, caught_stealing, sac_flies, sac_bunts, left_on_base, gidp),
            allBatterTuple += tempTuple
            battersCount += 1

    # Ensure that all players and stats have been accounted for
    if battersLength == battersCount and pitchersLength == pitchersCount:
        print('woohoo!')
        #! IMPLEMENT INSERTING INTO DB TABLES!


def getTeams26ManRoster(startSearchDate, endSearchDate=None):
    if endSearchDate == None:
        # Call helper function that gets a list containing every (MLB) game ID for a given day
        gameIDlist = returnListOfIDs(startSearchDate)
    else:
        gameIDlist = returnListOfIDs(startSearchDate, endSearchDate)

    # print('[getTeamGameRoster] will search for:', len(gameIDlist), 'games on:', startSearchDate)

    totalPlayerCount, numGames, allPlayerTuple = 0, 0, ()

    # Loop through each game id in the list
    for gID in gameIDlist:
        gameURL = f'https://statsapi.mlb.com/api/v1.1/game/{gID}/feed/live'
        response = rq.request("GET", gameURL).json()
        data = response.get('gameData').get('players')
        playerID, playerFN, playerLN, playerBatHand, playerThrowHand, playerDOB = '', '', '', '', '', ''
        gamePlayerCount, playerTuple = 0, ()

        # Loop through each (mlb) player in a given game [p_id: p_data]
        for mlbID, playerInfoDict in data.items():
            gamePlayerCount += 1
            totalPlayerCount += 1
            for k, v in playerInfoDict.items():
                if k == 'id':
                    playerID = v
                elif k == 'firstName':
                    playerFN = v
                elif k == 'lastName':
                    playerLN = v
                elif k == 'birthDate':
                    playerDOB = dt.strptime(v, "%Y-%m-%d")
                elif k == 'throwHand' or k == 'pitchHand':
                    playerThrowHand = v.get('code')
                elif k == 'batHand' or k == 'batSide':
                    playerBatHand = v.get('code')

            tempTuple = (playerID, playerFN, playerLN, playerBatHand, playerThrowHand, playerDOB),
            playerTuple += tempTuple

        # print(f'{gamePlayerCount} players used in game: {gID}\n')

        numGames += 1
        allPlayerTuple += playerTuple

    # CONNECT TO THE POSTGRESQL SERVER
    conn = psycopg2.connect(**db_config)  # type: ignore
    # CREATE A CURSOR
    cur = conn.cursor()

    insertManySQL = """
    INSERT INTO players (player_id, first_name, last_name, bat_hand, throw_hand, birthdate)
    VALUES (%s, %s, %s, %s, %s, %s)
    ON CONFLICT (player_id) DO UPDATE SET
        first_name = EXCLUDED.first_name,
        last_name = EXCLUDED.last_name,
        bat_hand = EXCLUDED.bat_hand,
        throw_hand = EXCLUDED.throw_hand,
        birthdate = EXCLUDED.birthdate;
    """

    try:
        # Executing the SQL statement with the data
        cur.executemany(insertManySQL, allPlayerTuple)
        conn.commit()

    except (Exception, psycopg2.Error) as error:
        print(f'\nOops! Error adding in getTeamGameRoster function:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'[getTeamGameRoster]: Updated {totalPlayerCount} in the player table')


def getGameInfo(gameURLAPI):
    """
    A function that retrieves game information from a given API URL.

    Parameters: gameURLAPI (str): The URL of the game API.
    Returns: tuple: A tuple containing attendance (int), is_doubleheader (bool), weatherConditions (str), and weatherTemperature (int)
    """

    useThisURL = f'https://statsapi.mlb.com{gameURLAPI}'

    response = rq.request("GET", useThisURL).json()
    attendance = response.get('gameData').get('gameInfo').get('attendance')
    weatherConditions = response.get('gameData').get('weather').get('condition')
    weatherTemperature = response.get('gameData').get('weather').get('temp')
    weatherTemperature = int(weatherTemperature)
    return attendance, weatherConditions, weatherTemperature


def getGameBoxScore(gameURLAPI):
    """
    Get the box score information from the provided game URL API endpoint.

    Parameters: gameURLAPI (str): The API endpoint URL for the specific game.

    Returns: None

    """
    useThisURL = f'https://statsapi.mlb.com{gameURLAPI}'
    response = rq.request("GET", useThisURL).json()
    tempGameID = response.get('gameData').get('game').get('pk')
    gameID = int(tempGameID)
    boxScores = response.get('liveData').get('linescore').get('innings')
    bsTuple = ()
    for thing in boxScores:
        innNum, awayScore, awayHits, awayErrors, awayLOB, homeScore, homeHits, homeErrors, homeLOB = 0, 0, 0, 0, 0, 0, 0, 0, 0
        for k, v in thing.items():
            # Get the away team's box score information
            if k == 'away':
                awayScore = v.get('runs')
                awayHits = v.get('hits')
                awayErrors = v.get('errors')
                awayLOB = v.get('leftOnBase')
            # Get the home team's box score information
            elif k == 'home':
                homeScore = v.get('runs')
                homeHits = v.get('hits')
                homeErrors = v.get('errors')
                homeLOB = v.get('leftOnBase')
            # Get the inning number
            elif k == 'num':
                innNum = v

        tempTuple = (gameID, innNum, awayScore, awayHits, awayErrors, awayLOB, homeScore, homeHits, homeErrors, homeLOB),
        bsTuple += tempTuple

    conn = psycopg2.connect(**db_config)  # type: ignore
    # CREATE A CURSOR
    cur = conn.cursor()
    updateManySQL = """
        INSERT INTO box_scores (game_id, inning_number, home_team_runs,
                                away_team_runs, home_team_hits, away_team_hits, home_team_errors,
                                away_team_errors, home_left_on_base, away_left_on_base)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (game_id, inning_number) DO NOTHING
        """

    try:
        # Executing the SQL statement with the data
        execute_batch(cur, updateManySQL, bsTuple)
        conn.commit()

    except (Exception, psycopg2.DatabaseError) as error:
        print(f'Oops! Something went wrong with the box scores:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()


def getGameOdds(gameDict):
    """
    A function that retrieves game odds from a specified URL and processes the data to extract moneyline, run line, and total odds for each game. The function connects to a PostgreSQL server to update the odds table with the extracted data.

    Parameters: gameDict (dict): A dictionary containing the game IDs and their corresponding URLs.
    Returns: None
    """

    url = "https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/84240?format=json"

    try:
        with httpx.Client(http2=False) as client:
            response = client.get(url, headers=headers).json()
            eventGroupings = response.get('eventGroup').get('offerCategories')
    except AttributeError as e:
        print('There are no full game lines available right now!')
        return

    oddsTuple, numGames, liveGames, nonStd = (), 0, 0, 0

    # GETS GAME IDS THAT ARE NOT LIVE
    nonLiveGames = list(gameDict.keys())

    #! GETS FULL GAME MONEYLINE, RUN LINE AND TOTAL ODDS
    for event in eventGroupings:
        group = str(event.get('name'))
        if group == "Game Lines":
            subGroup = event.get('offerSubcategoryDescriptors')
            for subEvent in subGroup:
                games = str(subEvent.get('name'))
                if games == "Game":
                    # GET ARRAY CONTAINING 3 DICTIONARIES (RUN LINE, TOTAL, MONEYLINE) AND LOOP THROUGH EACH ONE
                    subGames = subEvent.get('offerSubcategory').get('offers')
                    for lines in subGames:
                        # CREATE ALL NECESSARY VARIABLES FOR PROPER DATABASE INSERTION
                        awayName, homeName, awayML, homeML, awayRL, homeRL, awayRLodds, homeRLodds, totalNum, overOdds, underOdds = '', '', '', '', '', '', '', '', '', '', ''
                        dkID = int(lines[0].get('eventId'))

                        # -- IF CURRENT GAME IS NOT LIVE
                        if dkID in nonLiveGames:
                            # -- ITERATE THROUGH EACH LISTED GAME'S SUB-ATTRIBUTES (RUNLINES, MONEYLINES, TOTALS)
                            for gameLines in lines:
                                subLines = gameLines.get('outcomes')
                                betType = str(gameLines.get('label'))

                                # -- RUN LINES
                                if betType == 'Run Line':
                                    # SEPARATE THE DATA BY AWAY AND HOME
                                    for i, thing in enumerate(subLines):
                                        # -- AWAY RUNLINE DATA
                                        if i == 0:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    awayRL = v
                                                    awayRL = Decimal(awayRL)
                                                elif k == 'oddsAmerican':
                                                    awayRLodds = v
                                                elif k == 'label':
                                                    awayName = v
                                                elif k == 'hidden':
                                                    awayRL, awayRLodds = None, None
                                        # -- HOME RUNLINE DATA
                                        else:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    homeRL = v
                                                    homeRL = Decimal(homeRL)
                                                elif k == 'oddsAmerican':
                                                    homeRLodds = v
                                                elif k == 'label':
                                                    homeName = v
                                                elif k == 'hidden':
                                                    homeRL, homeRLodds = None, None

                                # -- OVER/UNDER
                                elif betType == 'Total':
                                    # -- SEPARATE THE DATA BY OVER AND UNDER
                                    for i, thing in enumerate(subLines):
                                        # -- FIRST ITERATION -- OVER DATA
                                        if i == 0:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    totalNum = v
                                                    totalNum = Decimal(totalNum)
                                                elif k == 'oddsAmerican':
                                                    overOdds = v
                                                elif k == 'hidden':
                                                    overOdds = None
                                        # -- SECOND ITERATION -- UNDER DATA
                                        else:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    if totalNum != v:
                                                        print('BIG PROBLEM, FULL GAME TOTALS DO NOT MATCH')
                                                elif k == 'oddsAmerican':
                                                    underOdds = v
                                                elif k == 'hidden':
                                                    underOdds = None

                                # -- MONEYLINE
                                elif betType == 'Moneyline':
                                    # -- SEPARATE THE DATA BY AWAY AND HOME
                                    for i, thing in enumerate(subLines):
                                        # -- AWAY MONEYLINE DATA
                                        if i == 0:
                                            for k, v in thing.items():
                                                if k == 'oddsAmerican':
                                                    awayML = v
                                                elif k == 'label':
                                                    awayName = v
                                        # -- HOME MONEYLINE DATA
                                        else:
                                            for k, v in thing.items():
                                                if k == 'oddsAmerican':
                                                    homeML = v
                                                elif k == 'label':
                                                    homeName = v

                                # -- SOME OTHER TYPE OF BETTING MARKET (NOT GOOD)
                                elif betType == 'None':
                                    nonStd += 1

                                # -- FAILSAFE
                                else:
                                    print('wtf happened here in getGameOdds function!')

                            # Make sure that away and home team names have been set
                            if len(awayName) != 0 or len(homeName) != 0:
                                if awayRL == "" or homeRL == "":
                                    awayRL, awayRLodds, homeRL, homeRLodds = None, None, None, None
                                if (totalNum == "" and overOdds == "") or (totalNum == "" and underOdds == ""):
                                    totalNum, overOdds, underOdds = None, None, None
                                if awayML == "" or homeML == "":
                                    awayML, homeML = None, None

                                # print(f'DK GAME ID: {dkID} - {awayName} vs {homeName}\n{awayName}: {awayRL} @ {awayRLodds} || o{totalNum} @ {overOdds} || ML @ {awayML}\n{homeName}: {homeRL} @ {homeRLodds} || u{totalNum} @ {underOdds} || ML @ {homeML}\n')
                                numGames += 1
                                tempTuple = (dkID, homeML, awayML, homeRL, homeRLodds, awayRL, awayRLodds, totalNum, overOdds, underOdds),
                                oddsTuple += tempTuple

                        # -- IF CURRENT GAME IS LIVE (used for testing)
                        elif dkID not in nonLiveGames:
                            # -- ITERATE THROUGH EACH LISTED GAME'S SUB-ATTRIBUTES (RUNLINES, MONEYLINES, TOTALS)
                            for gameLines in lines:
                                subLines = gameLines.get('outcomes')
                                betType = str(gameLines.get('label'))

                                # -- RUN LINES
                                if betType == 'Run Line':
                                    # -- SEPARATE THE DATA BY AWAY AND HOME
                                    for i, thing in enumerate(subLines):
                                        # -- AWAY RUNLINE DATA
                                        if i == 0:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    awayRL = v
                                                    awayRL = Decimal(awayRL)
                                                elif k == 'oddsAmerican':
                                                    awayRLodds = v
                                                elif k == 'label':
                                                    awayName = v
                                        # -- HOME RUNLINE DATA
                                        else:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    homeRL = v
                                                    homeRL = Decimal(homeRL)
                                                elif k == 'oddsAmerican':
                                                    homeRLodds = v
                                                elif k == 'label':
                                                    homeName = v

                                # -- OVER/UNDER
                                elif betType == 'Total':
                                    # -- SEPARATE THE DATA BY OVER AND UNDER
                                    for i, thing in enumerate(subLines):
                                        # -- FIRST ITERATION -- OVER DATA
                                        if i == 0:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    totalNum = v
                                                    totalNum = Decimal(totalNum)
                                                elif k == 'oddsAmerican':
                                                    overOdds = v
                                        # -- SECOND ITERATION -- UNDER DATA
                                        else:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    if totalNum != v:
                                                        print('BIG PROBLEM, FULL GAME TOTALS DO NOT MATCH')
                                                elif k == 'oddsAmerican':
                                                    underOdds = v

                                # -- MONEYLINE
                                elif betType == 'Moneyline':
                                    # -- SEPARATE THE DATA BY AWAY AND HOME
                                    for i, thing in enumerate(subLines):
                                        # -- AWAY MONEYLINE DATA
                                        if i == 0:
                                            for k, v in thing.items():
                                                if k == 'oddsAmerican':
                                                    awayML = v
                                        # -- HOME MONEYLINE DATA
                                        else:
                                            for k, v in thing.items():
                                                if k == 'oddsAmerican':
                                                    homeML = v

                                # -- SOME OTHER TYPE OF BETTING MARKET (NOT GOOD)
                                elif betType == 'None':
                                    nonStd += 1
                                # -- FAILSAFE
                                else:
                                    print('wtf happened here in getGameOdds function!')

                            if len(awayName) != 0 or len(homeName) != 0:
                                # print(f'---- GAME CURRENTLY LIVE ----\nDK GAME ID: {dkID} - {awayName} vs {homeName}\n{awayName}: {awayRL} @ {awayRLodds} || o{totalNum} @ {overOdds} || ML @ {awayML}\n{homeName}: {homeRL} @ {homeRLodds} || u{totalNum} @ {underOdds} || ML @ {homeML}\n')
                                liveGames += 1

                        # -- FAILSAFE IN CASE OF SOMETHING WENT WRONG
                        else:
                            print('SOS SOS SOS')

    # CONNECT TO THE POSTGRESQL SERVER
    conn = psycopg2.connect(**db_config)  # type: ignore
    # CREATE A CURSOR
    cur = conn.cursor()

    udpateManySQL = """
    UPDATE odds
    SET
        moneyline_home = %s,
        moneyline_away = %s,
        spread_home = %s,
        spread_home_odds = %s,
        spread_away = %s,
        spread_away_odds = %s,
        over_under = %s,
        over_odds = %s,
        under_odds = %s
    WHERE odds_id = %s;
    """
    try:
        update_tuples = [
            (
                item[1],  # moneyline_home
                item[2],  # moneyline_away
                item[3],  # spread_home
                item[4],  # spread_home_odds
                item[5],  # spread_away
                item[6],  # spread_away_odds
                item[7],  # over_under
                item[8],  # over_odds
                item[9],  # under_odds
                item[0],  # odds_id
            )
            for item in oddsTuple
        ]

        # Executing the SQL statement with the data
        execute_batch(cur, udpateManySQL, update_tuples)
        conn.commit()

    except (Exception, psycopg2.Error) as error:
        print(f'\nOops! Error adding in getGameOdds function:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'[getGameOdds]: Updated {numGames} full game odds in the odds table')


def getF5Odds(gameDict):
    """ Summary:
    A function that scrapes and updates the database with f5 moneylines, run line, and totals

    Parameters: gameDict (dict): A dictionary containing the game IDs and their corresponding URLs.
    Returns: None
    """
    numGames, liveGames, oddsF5Tuple = 0, 0, ()
    # url = 'https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/84240/categories/729?format=json'
    url = 'https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/84240/categories/1626?format=json'

    # Failsafe incase no F5 lines are available
    try:
        with httpx.Client(http2=False) as client:
            response = client.get(url, headers=headers).json()
            f5OfferCategories = response.get('eventGroup').get('offerCategories')
    except AttributeError as e:
        print('There are no F5 lines available right now!')
        return

    # FUNCTION: GETS GAME IDS THAT ARE NOT LIVE
    nonLiveGames = list(gameDict.keys())

    # print(f'There are {len(nonLiveGames)} upcoming games (NOT LIVE) on DK website')

    # LOOP FOR F5 RUN LINES, TOTALS AND MONEYLINES
    for offerCategory in f5OfferCategories:
        if str(offerCategory.get('name')) == "1st X Innings":
            subcategoryDescriptor = offerCategory.get('offerSubcategoryDescriptors')
            for subCategory in subcategoryDescriptor:
                if str(subCategory.get('name')) == "1st 5 Innings":
                    offerSubCategory = subCategory.get('offerSubcategory')
                    if (str(offerSubCategory.get('name'))) == "1st 5 Innings":
                        offers = offerSubCategory.get('offers')
                        for game in offers:
                            gameID = int(game[0].get('eventId'))
                            #! NOT SURE IF WORKING -- SHOULD ONLY LOOK AT NON-LIVE GAMES
                            if gameID in nonLiveGames:
                                awayF5MLodds, homeF5MLodds = 0, 0
                                awayF5RN, homeF5RN, awayF5RNodds, homeF5RNodds = 0, 0, 0, 0
                                f5TotalNum, f5UnderOdds, f5OverOdds = 0, 0, 0

                                # -- ITERATE THROUGH F5 ML, RUNLINE, TOTAL
                                for gameOffer in game:
                                    # -- FIRST 5 MONEYLINE
                                    if str(gameOffer.get('label')) == '1st 5 Innings':
                                        # GET AWAY AND HOME DATA SEPARATELY
                                        awayf5ML = gameOffer.get('outcomes')[0]
                                        homef5ML = gameOffer.get('outcomes')[1]

                                        # ITERATE THROUGH EACH DICT SEPERATELY
                                        for (awayKey, awayVal), (homeKey, homeVal) in zip(awayf5ML.items(), homef5ML.items()):
                                            if awayKey == 'oddsAmerican' and homeKey == 'oddsAmerican':
                                                awayF5MLodds, homeF5MLodds = int(awayVal), int(homeVal)

                                    # -- F5 RUN LINE
                                    elif str(gameOffer.get('label')) == 'Run Line - 1st 5 Innings':
                                        f5RunLineLines = gameOffer.get('outcomes')
                                        tempAwayOdds, tempHomeOdds = {}, {}
                                        for i, thing in enumerate(f5RunLineLines):
                                            # -- ONLY AWAY LINES
                                            if i % 2 == 0:
                                                awayOdds, awayLine = 0, 0
                                                for k, v in thing.items():
                                                    if k == 'oddsAmerican':
                                                        awayOdds = int(v)
                                                    elif k == 'line':
                                                        awayLine = float(v)
                                                if awayLine in [-0.5, 0.5]:
                                                    tempAwayOdds.update({awayLine: awayOdds})

                                            # -- ONLY HOME LINES
                                            else:
                                                homeOdds, homeLine = 0, 0
                                                for k, v in thing.items():
                                                    if k == 'oddsAmerican':
                                                        homeOdds = int(v)
                                                    elif k == 'line':
                                                        homeLine = float(v)
                                                if homeLine in [-0.5, 0.5]:
                                                    tempHomeOdds.update({homeLine: homeOdds})

                                        # -- CALL HELPER FUNCTION TO CHOOSE THE CORRECT F5 RUN LINE
                                        rlAway, rlHome = getClosestF5RunlineLine(tempAwayOdds, tempHomeOdds)
                                        awayF5RN, awayF5RNodds = rlAway
                                        homeF5RN, homeF5RNodds = rlHome

                                    # -- F5 TOTAL RUNS
                                    elif str(gameOffer.get('label')) == 'Total Runs - 1st 5 Innings':
                                        f5TotalLines = gameOffer.get('outcomes')
                                        tempUnderTotal, tempOverTotal = {}, {}
                                        for i, thing in enumerate(f5TotalLines):
                                            # -- ONLY OVER LINES
                                            if i % 2 == 0:
                                                overLine, overOdds = 0, 0
                                                for k, v in thing.items():
                                                    if k == 'oddsAmerican':
                                                        overOdds = int(v)
                                                    elif k == 'line':
                                                        overLine = float(v)
                                                tempOverTotal.update({overLine: overOdds})

                                            else:
                                                underLine, underOdds = 0, 0
                                                for k, v in thing.items():
                                                    if k == 'oddsAmerican':
                                                        underOdds = int(v)
                                                    elif k == 'line':
                                                        underLine = float(v)
                                                tempUnderTotal.update({underLine: underOdds})

                                        # -- ENSURE THAT BOTH TOTAL RUN DICTS ARE THE SAME LENGTH
                                        if len(tempOverTotal) == len(tempUnderTotal):
                                            totalOver, totalUnder = getClosestF5TotalRunsLine(tempOverTotal, tempUnderTotal)
                                            if list(totalOver.keys())[0] != list(totalUnder.keys())[0]:
                                                print(f'FOR SOME REASON {gameID} F5 TOTAL RUN LINE IS NOT THE SAME!!')
                                            else:
                                                f5TotalNum = list(totalOver.keys())[0]
                                                f5OverOdds = list(totalOver.values())[0]
                                                f5UnderOdds = list(totalUnder.values())[0]
                                        else:
                                            print(f'FOR SOME REASON {gameID} F5 TOTAL RUNS ARE NOT THE SAME LENGTH!')

                                tempF5Tuple = (gameID, awayF5MLodds, homeF5MLodds, awayF5RN, awayF5RNodds, homeF5RN, homeF5RNodds, f5TotalNum, f5OverOdds, f5UnderOdds),
                                oddsF5Tuple += tempF5Tuple
                                numGames += 1

                            else:
                                print(f'{gameID} is currently live and can not be added to the database.\n')
                                liveGames += 1

    totalGames = numGames + liveGames

    # CONNECT TO THE POSTGRESQL SERVER
    conn = psycopg2.connect(**db_config)  # type: ignore
    # CREATE A CURSOR
    cur = conn.cursor()

    udpateManySQL = """
    UPDATE odds
    SET
        f5_moneyline_away = %s,
        f5_moneyline_home = %s,
        f5_spread_away = %s,
        f5_spread_away_odds = %s,
        f5_spread_home = %s,
        f5_spread_home_odds = %s,
        f5_over_under = %s,
        f5_over_odds = %s,
        f5_under_odds = %s
    WHERE odds_id = %s;
    """

    try:
        update_tuples = [
            (
                item[1],  # f5_moneyline_away
                item[2],  # f5_moneyline_home
                item[3],  # f5_spread_away
                item[4],  # f5_spread_away_odds
                item[5],  # f5_spread_home
                item[6],  # f5_spread_home_odds
                item[7],  # f5_over_under
                item[8],  # f5_over_odds
                item[9],  # f5_under_odds
                item[0],  # odds_id
            )
            for item in oddsF5Tuple
        ]

        # Executing the SQL statement with the data
        execute_batch(cur, udpateManySQL, update_tuples)
        conn.commit()

    except (Exception, psycopg2.Error) as error:
        print(f'ERROR IN getF5Odds FUNCTION:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'[getF5Odds]: Updated {numGames} F5 game odds in the odds table.\n')


def searchPastGames(searchFromDate=None, searchToDate=None):
    """
    A function that searches for past games based on the provided date range or defaults to yesterday's games.
    Parameters:
        searchFromDate (str): The starting date of the search range in the format 'YYYY-MM-DD'. Default is None.
        searchToDate (str): The ending date of the search range in the format 'YYYY-MM-DD'. Default is None.
    Returns:
        list: A list of gameIDs for the past games found.
    """
    yesterdayDate = dt.today() - timedelta(days=1)
    yesterdayDate = yesterdayDate.strftime('%Y-%m-%d')

    # NO FUNCTION PARAMETERS GIVEN -- CHECK YESTERDAY'S GAMES
    if searchFromDate is None and searchToDate is None:
        url = f'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={yesterdayDate}&endDate={yesterdayDate}'

    # 1 FUNCTION PARAMETER GIVEN -- CHECK THE GIVEN DATE'S GAMES
    elif searchFromDate is not None and searchToDate is None:
        searchDate = dt.strptime(searchFromDate, '%Y-%m-%d').strftime('%Y-%m-%d')
        url = f'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={searchDate}&endDate={searchDate}'

    # 2 FUNCTION PARAMETERS GIVEN -- CHECK ALL GAMES BETWEEN THE TWO DATES (INCLUSIVE)
    else:
        searchFrom = dt.strptime(searchFromDate, '%Y-%m-%d').strftime('%Y-%m-%d')  # type: ignore
        searchTo = dt.strptime(searchToDate, '%Y-%m-%d').strftime('%Y-%m-%d')  # type: ignore
        url = f'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={searchFrom}&endDate={searchTo}'

    response = rq.request("GET", url).json()
    data = response.get('dates')

    gameCounter = 0
    gamesTuple = ()
    gameIDs = []
    for thing in data:
        gameID, awayID, homeID, venueID, seasonID, game_attendance, gameTemperature, gameLink, gameWeather, is_doubleheader, awayRuns, homeRuns = 0, 0, 0, 0, 0, 0, 0, '', '', False, 0, 0
        inProgressGames = 0
        daGames = thing.get('games')
        for i in daGames:
            # If a given game is 'Final'
            if i.get('status').get('statusCode') == 'F':
                gameCounter += 1

                gameID = int(i.get('gamePk'))
                awayID = int(i.get('teams').get('away').get('team').get('id'))
                homeID = int(i.get('teams').get('home').get('team').get('id'))
                venueID = int(i.get('venue').get('id'))
                awayRuns = int(i.get('teams').get('away').get('score'))
                gameLink = i.get('link')
                homeRuns = int(i.get('teams').get('home').get('score'))
                seasonID = int(i.get('season'))
                tDHeader = i.get('doubleHeader')
                if tDHeader == 'Y':
                    is_doubleheader = True

                gameIDs.append(gameLink)

                # function: Call helper function to get
                game_attendance, gameWeather, gameTemperature = getGameInfo(gameLink)
                # function: Call helper function to get a given game's box score data
                getGameBoxScore(gameLink)

                # function: Call helper function to get
                # getPlayersWhoPlayed(gameLink)

                # If given game is rescheduled for some reason
                if isinstance(i.get('rescheduledFrom'), str) == True:
                    # FORMAT GAMETIME TIMESTAMP FOR DATABASE (UTC)
                    actualDate = str(i.get('gameDate'))
                    actualDate = dt.strptime(actualDate, '%Y-%m-%dT%H:%M:%SZ')

                    # FORMAT RESCHEDULE TIMESTAMP FOR DATABASE (UTC)
                    #! NEED TO FIGURE OUT BETTER WAY TO DO THIS.. DOESN'T TAKE INTO ACCOUNT GAMES THAT ARE POSTPONED MULTIPLE TIMES
                    scheduleDate = str(i.get('rescheduledFrom'))
                    scheduleDate = dt.strptime(scheduleDate, '%Y-%m-%dT%H:%M:%SZ')

                # If given game is not rescheduled, scheduled and actual date are the same
                elif isinstance(i.get('rescheduledFrom'), str) == False:
                    # FORMAT GAMETIME TIMESTAMP FOR DATABASE (UTC)
                    actualDate = str(i.get('gameDate'))
                    actualDate = dt.strptime(actualDate, '%Y-%m-%dT%H:%M:%SZ')
                    scheduleDate = actualDate

                tempTuple = (gameID, seasonID, homeID, awayID, scheduleDate, actualDate, is_doubleheader, venueID, game_attendance, gameWeather, gameTemperature, awayRuns, homeRuns),
                gamesTuple += tempTuple

            # If a given game is 'In Progress'
            elif i.get('status').get('statusCode') == 'I':
                inProgressGames += 1
                #! I THINK IT SHOULD UPDATE BOXSCORES AND POSSIBLY LIVE ODDS (IN THE FUTURE)

    # CONNECT TO THE POSTGRESQL SERVER
    conn = psycopg2.connect(**db_config)  # type: ignore
    # CREATE A CURSOR
    cur = conn.cursor()

    insertManySQL = """
        INSERT INTO games
        (game_id, season_id, home_team_id, away_team_id, scheduled_date, actual_date, is_doubleheader, venue_id, attendance, weather, temperature_f, away_runs_scored, home_runs_scored)
        VALUES (%s, %s, %s,  %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (game_id) DO UPDATE SET
        game_id = EXCLUDED.game_id, season_id = EXCLUDED.season_id, home_team_id = EXCLUDED.home_team_id, away_team_id = EXCLUDED.away_team_id, scheduled_date = EXCLUDED.scheduled_date, actual_date = EXCLUDED.actual_date, is_doubleheader = EXCLUDED.is_doubleheader, venue_id = EXCLUDED.venue_id, attendance = EXCLUDED.attendance, weather = EXCLUDED.weather, temperature_f = EXCLUDED.temperature_f, away_runs_scored = EXCLUDED.away_runs_scored, home_runs_scored = EXCLUDED.home_runs_scored
        """
    try:
        # Executing the SQL statement with the data
        cur.executemany(insertManySQL, gamesTuple)
        conn.commit()

    except (Exception, psycopg2.DatabaseError) as error:
        print(f'ERROR IN GET searchPastGames FUNCTION:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'[searchPastGames]: Updated {gameCounter} games in games table. {inProgressGames} games are live')
            return gameIDs


def searchFutureGame():
    """
    A function that searches for future MLB games, retrieves game information, and inserts relevant data into a PostgreSQL database.

    Arguments: None
    Returns: None
    """
    today, tomorrow = dt.today(), dt.today() + timedelta(days=1)
    today, tomorrow = today.strftime('%Y-%m-%d'), tomorrow.strftime('%Y-%m-%d')
    url = f'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={today}&endDate={tomorrow}'
    fromZone = tz.gettz('UTC')
    dupeGames, numGames, matchingNumGames, bookmakerID, idsTuple = 0, 0, 0, 'draftkings', ()
    # -- Calls helper function to get DK game ids
    dkGameDict = getDKGameIDS()

    response = rq.request("GET", url).json()

    gameDates = response.get('dates')
    for date in gameDates:
        allGames = date.get('games')
        # ITERATE THROUGH ALL GAMES (FROM MLB)
        for game in allGames:
            if game.get('gamePk') != None and game.get('link') != None:
                # IF A GIVEN GAME IS SCHEDULED
                if game.get('status').get('statusCode') == 'S':
                    numGames += 1
                    # GET DATA FROM THE MLB TO BE INSERTED INTO THE 'games' DATABASE
                    mlbGameID = int(game.get('gamePk'))
                    awayTeamID = int(game.get('teams').get('away').get('team').get('id'))
                    homeTeamID = int(game.get('teams').get('home').get('team').get('id'))

                    # THE FOLLOWING USED FOR FORMATTING GAMETIME TIMESTAMP CORRECTLY FOR DATABASE (UTC)
                    scheduledGameTimeUTC = str(game.get('gameDate'))
                    scheduledGameTimeUTC = dt.strptime(scheduledGameTimeUTC, '%Y-%m-%dT%H:%M:%SZ')

                    # LOOP THROUGH DK DICTIONARY CONTAINING TEAMS AND DATE FOR A GIVEN GAME
                    for dkGameID, dkGameVals in dkGameDict.items():
                        DK_ID_dict = []
                        for v in dkGameDict[dkGameID].values():
                            # APPEND DICT VALUES INTO SEPARATE LIST
                            DK_ID_dict.append(v)

                        # ENSURE THAT THE AWAY AND HOME TEAMS MATCH
                        if DK_ID_dict[0] is awayTeamID and DK_ID_dict[1] is homeTeamID:
                            # ENSURE THAT THE SCHEDULED DATE MATCHES
                            if scheduledGameTimeUTC.date() == DK_ID_dict[2].date():
                                matchingNumGames += 1
                                tempTuple = (dkGameID, mlbGameID, bookmakerID),
                                idsTuple += tempTuple
                                # print(f'{DK_ID_dict[0]} vs {DK_ID_dict[1]}\n{scheduledGameTimeUTC.date()} vs {DK_ID_dict[2].date()}\nDK ID: {dkGameID}\nMLB ID: {mlbGameID}\n')

    # CONNECT TO THE POSTGRESQL SERVER
    conn = psycopg2.connect(**db_config)  # type: ignore
    # CREATE A CURSOR
    cur = conn.cursor()

    insertQuery = 'INSERT INTO odds (odds_id, game_id, bookmaker_name) VALUES (%s,%s,%s) RETURNING odds_id, game_id;'

    try:
        cur.executemany(insertQuery, idsTuple)
        conn.commit()

    except (Exception, psycopg2.DatabaseError) as error:

        if error.pgcode == '23505':  # type: ignore
            dupeGames += 1
            conn.rollback()
        else:
            print(f'ERROR IN searchFutureGames FUNCTION:\n{error}')
            conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            # print(f'[searchFutureGame()]: Matched {matchingNumGames} IDs together. {dupeGames} dupe games.')


def getDKGameIDS():
    """
    A function to retrieve upcoming game IDs from a DraftKings API endpoint and organize them into a dictionary.

    Arguments: None
    Returns: Dict of upcoming games with corresponding team IDs and game dates
    """

    url = "https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/84240?format=json"

    with httpx.Client(http2=False) as client:
        response = client.get(url, headers=headers).json()

    gameGroups = response.get('eventGroup').get('events')
    numGames = 0
    slateDict = {}
    fromZone = tz.gettz('UTC')

    # FOR EACH GAME (DK DATA)
    for event in gameGroups:
        numGames += 1
        gameDict = {}

        # GET INFO FROM DK ABOUT GAMES
        oddsID_DK = int(event.get('eventId'))
        gameDate = str(event.get('startDate'))
        gameDate = str(gameDate).replace('.0000000Z', '').replace('T', ' ')
        gameDate = dt.strptime(gameDate, '%Y-%m-%d %H:%M:%S')
        gameDate = gameDate.replace(tzinfo=fromZone)

        # GET NAME OF TEAM AND CALL FUNCTION TO GET MATCHING MLB TEAM ID
        awayTeamID = convertNameToID(event.get('teamShortName1'))
        homeTeamID = convertNameToID(event.get('teamShortName2'))

        # IF THE GAME HAS NOT YET STARTED
        if event.get('eventStatus').get('state') == 'NOT_STARTED':
            gameDict['A'], gameDict['H'], gameDict['D'] = awayTeamID, homeTeamID, gameDate
        else:
            continue
        slateDict[oddsID_DK] = gameDict

    # print(f'[getDKGameIDS() function]: {numGames} upcoming games on DK\n')
    return slateDict


def main():
    # rightNow = dt.today()
    rightNow = dt.now()
    yesterdayDate = rightNow - timedelta(days=1)

    rnYR, rnM, rnD = str(rightNow.year), str(rightNow.month).zfill(2), str(rightNow.day).zfill(2)
    yestYR, yestM, yestD = str(yesterdayDate.year), str(yesterdayDate.month).zfill(2), str(yesterdayDate.day).zfill(2)
    rnDateString = f'{rnYR}-{rnM}-{rnD}'
    yestDateString = f'{yestYR}-{yestM}-{yestD}'
    openingDay = '2024-03-28'

    # getPlayersWhoPlayed('/api/v1.1/game/746450/feed/live')
    # return

    def userFunctionMenu():
        submenu2_options = ["searchFutureGames()", "searchPastGames()", "getGameOdds()", "getF5Odds()", "getTeams26ManRoster()", "getPlayersWhoPlayed()", "Back"]
        submenu2_terminal_menu = TerminalMenu(submenu2_options, title="Run Single Functions Menu")
        while True:
            submenu2_choice = submenu2_terminal_menu.show()
            # * searchFutureGames()
            if submenu2_choice == 0:
                searchFutureGame()

            # * searchPastGames(userInput)
            elif submenu2_choice == 1:
                userInput = input('Enter a date to search for [YYYY-MM-DD]: ')
                if userInput == '':
                    searchPastGames()
                else:
                    searchPastGames(userInput)

            # * getGameOdds()
            elif submenu2_choice == 2:
                tempDict = getDKGameIDS()
                getGameOdds(tempDict)

            # * getF5Odds()
            elif submenu2_choice == 3:
                tempDict = getDKGameIDS()
                getF5Odds(tempDict)

            # * getTeamGameRoster()
            elif submenu2_choice == 4:
                userInput = input('Enter a date to search for [YYYY-MM-DD]: ')
                if userInput == '':
                    getTeams26ManRoster()
                else:
                    getTeams26ManRoster(userInput)
            # * getPlayersWhoPlayed()
            elif submenu2_choice == 5:
                getGamePlayerStats("test")

            # * Back
            elif submenu2_choice == len(submenu2_options) - 1:
                break

    def yesterdayMenu():
        submenu1_options = ["Search today's games", "Search yesterday's games", "Search a specific day's games", "Search a date range", "Back"]
        submenu1_terminal_menu = TerminalMenu(submenu1_options, title="Check past games Menu")
        while True:
            submenu1_choice = submenu1_terminal_menu.show()
            # * Search today's games
            if submenu1_choice == 0:
                searchPastGames(yestDateString)
            # * Search yesterday's games
            elif submenu1_choice == 1:
                searchPastGames(yestDateString)
            # * Search a specific day's games
            elif submenu1_choice == 2:
                search_date = input('Enter a date for your search [YYYY-MM-DD]: ')
                searchPastGames(search_date)
            # * Search a range of dates
            elif submenu1_choice == 3:
                search_date1 = input('Enter a starting date for your search [YYYY-MM-DD]: ')
                search_date2 = input('Enter an ending date for your search [YYYY-MM-DD]: ')
                searchPastGames(search_date1, search_date2)
            # * Back
            elif submenu1_choice == len(submenu1_options) - 1:
                break

    main_menu_title = "  MLB Main Menu.\n  Press Q or Esc to quit. \n"
    main_menu_items = ["Run everything at once", "Advanced Previous Game Search", "Get Future Game Odds", "Run Player Test Function", "Show Functions Menu", "[TEST] playersWhoPlayed function", "Quit"]
    main_menu_exit = False

    main_menu = TerminalMenu(
        menu_entries=main_menu_items,
        title=main_menu_title,
        clear_screen=False,
    )

    while not main_menu_exit:
        main_sel = main_menu.show()
        # * Run everything at once
        if main_sel == 0:
            searchPastGames(yestDateString, rnDateString)
            getTeams26ManRoster(yestDateString, rnDateString)
            searchFutureGame()
            tempDict = getDKGameIDS()
            getGameOdds(tempDict)
            getF5Odds(tempDict)
            main_menu_exit = True

        # * Advanced Previous Game Search
        elif main_sel == 1:
            yesterdayMenu()

        # * Get Future Game Odds
        elif main_sel == 2:
            searchFutureGame()
            tempDict = getDKGameIDS()
            getGameOdds(tempDict)

        # * Run Player Test Function
        elif main_sel == 3:
            choice = input('Enter search date [YYYY-MM-DD]: ')
            getTeams26ManRoster(choice)

        # * Single Functions Menu
        elif main_sel == 4:
            userFunctionMenu()

        # * test playersWhoPlayed() function!
        elif main_sel == 5:
            getGamePlayerStats()
            main_menu_exit = True

        # * Quit
        elif main_sel == 6 or main_sel == None:
            main_menu_exit = True
            print("Goodbye!")


if __name__ == '__main__':
    main()
else:
    print('OOPSIE SOMETHING BAD HAPPENED!')
