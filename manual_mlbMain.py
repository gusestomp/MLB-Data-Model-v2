# manual_mlbMain.py

from datetime import datetime as dt
from datetime import timedelta
from decimal import Decimal
from math import inf

import httpx
import pprint as pp

# USED FOR INSERTING INTO POSTGRES DATABASE
import psycopg2
import requests as rq

# USED FOR CONVERTING TIME FROM UTC -> LOCAL
from dateutil import tz
from psycopg2.extras import execute_batch
from simple_term_menu import TerminalMenu

from db_config import db_config

headers = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4.1 Safari/605.1.15'}

""" API ENDPOINTS
=> Base MLB API: https://statsapi.mlb.com/api/v1/
    -> Today Schedule: https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1
    -> Date Range Schedule: https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={YYYY-MM-DD}&endDate={YYYY-MM-DD}
    -> Game: https://statsapi.mlb.com/api/v1.1/game/{gameID}/feed/live
    -> Venues: https://statsapi.mlb.com/api/v1/venues

=> Template DraftKings API Endpoint Link: https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/84240/categories/{categoryID}/subcategories/{sub_categoryID}?format=json
    -> Full Game Lines (Moneyline, Run Line, Total): https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/84240?format=json
    -> First 5 Innings (729) - Moneyline, Run Line, Total: https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/84240/categories/729?format=json
    -> Team Totals (724) - https://sportsbook-nash.draftkings.com/api/sportscontent/dkusco/v1/leagues/84240/categories/724/subcategories/68210?format=json
    -> X Inning - Team Totals: https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/84240/categories/1626/subcategories/15628?format=json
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

    It calculates the absolute difference between each odds value and -110 (the standard runline odds value) for both the away and home dictionaries. It then finds the indices of the values with the minimum absolute difference for each dictionary. If the chosen runline values are the same for both away and home, the function swaps the away index to ensure different runline values are returned.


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
    conversionDict = {
        'ARI': 109,
        'ATL': 144,
        'BAL': 110,
        'BOS': 111,
        'CHC': 112,
        'CWS': 145,
        'CIN': 113,
        'CLE': 114,
        'COL': 115,
        'DET': 116,
        'MIA': 146,
        'HOU': 117,
        'KC': 118,
        'LAA': 108,
        'LAD': 119,
        'MIL': 158,
        'MIN': 142,
        'NYM': 121,
        'NYY': 147,
        'OAK': 133,
        'PHI': 143,
        'PIT': 134,
        'SD': 135,
        'SEA': 136,
        'SFG': 137,
        'STL': 138,
        'TB': 139,
        'TEX': 140,
        'TOR': 141,
        'WAS': 120,
        'NY Mets': 121,
        'NY Yankees': 147,
        'LA Angels': 108,
        'LA Dodgers': 119,
        'CHI White Sox': 145,
        'CHI Cubs': 112,
        'SF': 137,
    }

    for k, v in conversionDict.items():
        if k == teamName:
            return v
    else:
        print(f'Team id not found for {teamName}!')
        return 69


def convertDecimaltoAmericanOdds(someOdds):
    """
    Converts decimal odds to American odds.

    Parameters:
        someOdds (float): Decimal odds to be converted.

    Returns:
        int: The American odds equivalent to the input decimal odds.
    """
    if someOdds >= 2.00:
        return int((someOdds - 1) * 100)
    else:
        return int(-100 / (someOdds - 1))


#! NOT CURRENTLY USED
def returnListOfIDs(startDateString, endDateString=None):
    """
    Retrieves a list of game IDs from the MLB API based on specified start and end dates.

    Parameters:
        startDateString (str): The start date in the format 'YYYY-MM-DD'.
        endDateString (str, optional): The end date in the format 'YYYY-MM-DD'.

    Returns: a list of game IDs.
    """
    if endDateString is None:
        url = f'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={startDateString}&endDate={startDateString}'
    else:
        url = f'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={startDateString}&endDate={endDateString}'

    response = rq.request('GET', url).json()
    data = response.get('dates')

    gameIDList = []
    for thing in data:
        for i in thing.get('games'):
            # Finished games only (Final)
            if i.get('status').get('statusCode') == 'F':
                gameID = int(i.get('gamePk'))
                gameIDList.append(gameID)

    return gameIDList


def getGameRosterIDs(gameID):
    """
    Retrieves the roster IDs of pitchers and batters for a given game.

    Parameters: gameLink (str): The link to the MLB game.

    Returns: tuple: Containing two lists - one with pitcher IDs and one with batter IDs
    """
    gameURL = f'https://statsapi.mlb.com/api/v1.1/game/{gameID}/feed/live'

    r = rq.request('GET', gameURL).json()
    awayPitchers, homePitchers = (
        r.get('liveData').get('boxscore').get('teams').get('away').get('pitchers'),
        r.get('liveData').get('boxscore').get('teams').get('home').get('pitchers'),
    )
    pitchersList = awayPitchers + homePitchers

    awayBatters, homeBatters = (
        r.get('liveData').get('boxscore').get('teams').get('away').get('batters'),
        r.get('liveData').get('boxscore').get('teams').get('home').get('batters'),
    )
    battersList = awayBatters + homeBatters

    return pitchersList, battersList


def getGamePlayerStats(gameID):
    """
    Retrieves and inserts all players statistics from a single given game.

    Parameters: gameLink (str): The mlb game_id for a given game.

    Returns: 2 ints: number of pitchers and batters updated (respectively).
    """
    gameURL = f'https://statsapi.mlb.com/api/v1.1/game/{gameID}/feed/live'

    # helper function: gets a list of pitchers and batter IDs (respectively) who saw action in the game
    pitchersList, battersList = getGameRosterIDs(gameID)

    pitchersLength, battersLength = len(pitchersList), len(battersList)

    pitchersCount, battersCount = 0, 0
    allPitcherTuple, allBatterTuple = (), ()

    r = rq.request('GET', gameURL).json()

    gameID = int(r.get('gameData').get('game').get('pk'))

    # 52 total  (26 each)
    awayD, homeD = (
        r.get('liveData').get('boxscore').get('teams').get('away').get('players'),
        r.get('liveData').get('boxscore').get('teams').get('home').get('players'),
    )

    # => AWAY TEAM PLAYERS
    for awayID, awayVals in awayD.items():
        awayID = int(awayID.strip('ID'))
        # -> [AWAY] PITCHERS
        if awayID in pitchersList:
            awayPStats = awayVals.get('stats').get('pitching')
            primary_pos, secondary_pos, tertiary_pos = None, None, None
            awayPos = awayVals.get('allPositions')
            for i, pos in enumerate(awayPos):
                tempPos = pos.get('code')
                if i == 0:
                    primary_pos = tempPos
                elif i == 1:
                    secondary_pos = tempPos
                elif i == 2:
                    tertiary_pos = tempPos
                else:
                    print('I think {awayID} played too many positions in game: {gameID}')

            (
                innings_pitched,
                runs_allowed,
                earned_runs_allowed,
                pitch_count,
                strikes_thrown,
                balls_thrown,
                batters_faced,
                hits,
                doubles,
                triples,
                home_runs,
                walks,
                int_walks,
                hit_by_pitch,
                strikeouts,
                save_opportunities,
                saves,
                saves_blown,
                holds,
                earned_win,
                earned_loss,
                started_game,
                ended_game,
                complete_game,
            ) = 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, False, False, False, False, False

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

            awayPitcherTuple = (
                (
                    gameID,
                    awayID,
                    innings_pitched,
                    runs_allowed,
                    earned_runs_allowed,
                    pitch_count,
                    strikes_thrown,
                    balls_thrown,
                    batters_faced,
                    hits,
                    doubles,
                    triples,
                    home_runs,
                    walks,
                    int_walks,
                    hit_by_pitch,
                    strikeouts,
                    save_opportunities,
                    saves,
                    saves_blown,
                    holds,
                    earned_win,
                    earned_loss,
                    started_game,
                    ended_game,
                    complete_game,
                    primary_pos,
                    secondary_pos,
                    tertiary_pos,
                ),
            )
            allPitcherTuple += awayPitcherTuple
            pitchersCount += 1

        # -> [AWAY] BATTERS
        if awayID in battersList:
            awayBStats = awayVals.get('stats').get('batting')

            # Get all positions player played
            primary_pos, secondary_pos, tertiary_pos = None, None, None
            awayPos = awayVals.get('allPositions')
            for i, pos in enumerate(awayPos):
                tempPos = pos.get('code')
                if i == 0:
                    primary_pos = tempPos
                elif i == 1:
                    secondary_pos = tempPos
                elif i == 2:
                    tertiary_pos = tempPos
                else:
                    print('I think {awayID} played too many positions in game: {gameID}')

            (
                plate_appearances,
                at_bats,
                hits,
                doubles,
                triples,
                home_runs,
                runs,
                rbis,
                strikeouts,
                walks,
                int_walks,
                hit_by_pitch,
                stolen_bases,
                caught_stealing,
                sac_flies,
                sac_bunts,
                left_on_base,
                gidp,
            ) = 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0

            for k, v in awayBStats.items():
                if k == 'plateAppearances':
                    plate_appearances = int(v)
                elif k == 'atBats':
                    at_bats = int(v)
                elif k == 'hits':
                    hits = int(v)
                elif k == 'doubles':
                    doubles = int(v)
                elif k == 'triples':
                    triples = int(v)
                elif k == 'homeRuns':
                    home_runs = int(v)
                elif k == 'runs':
                    runs = int(v)
                elif k == 'rbi':
                    rbis = int(v)
                elif k == 'strikeOuts':
                    strikeouts = int(v)
                elif k == 'baseOnBalls':
                    walks = int(v)
                elif k == 'intentionalWalks':
                    int_walks = int(v)
                elif k == 'hitByPitch':
                    hit_by_pitch = int(v)
                elif k == 'stolenBases':
                    stolen_bases = int(v)
                elif k == 'caughtStealing':
                    caught_stealing = int(v)
                elif k == 'sacFlies':
                    sac_flies = int(v)
                elif k == 'sacBunts':
                    sac_bunts = int(v)
                elif k == 'leftOnBase':
                    left_on_base = int(v)
                elif k == 'groundIntoDoublePlay':
                    gidp = int(v)

            awayBatterTuple = (
                (
                    gameID,
                    awayID,
                    plate_appearances,
                    at_bats,
                    hits,
                    doubles,
                    triples,
                    home_runs,
                    runs,
                    rbis,
                    strikeouts,
                    walks,
                    int_walks,
                    hit_by_pitch,
                    stolen_bases,
                    caught_stealing,
                    sac_flies,
                    sac_bunts,
                    left_on_base,
                    gidp,
                    primary_pos,
                    secondary_pos,
                    tertiary_pos,
                ),
            )
            allBatterTuple += awayBatterTuple
            battersCount += 1

    # => HOME TEAM PLAYERS
    for homeID, homeVals in homeD.items():
        homeID = int(homeID.strip('ID'))
        # -> [HOME] PITCHERS
        if homeID in pitchersList:
            homePStats = homeVals.get('stats').get('pitching')
            primary_pos, secondary_pos, tertiary_pos = None, None, None
            homePos = homeVals.get('allPositions')
            for i, pos in enumerate(homePos):
                tempPos = pos.get('code')
                if i == 0:
                    primary_pos = tempPos
                elif i == 1:
                    secondary_pos = tempPos
                elif i == 2:
                    tertiary_pos = tempPos
                else:
                    print('I think {awayID} played too many positions in game: {gameID}')

            (
                innings_pitched,
                runs_allowed,
                earned_runs_allowed,
                pitch_count,
                strikes_thrown,
                balls_thrown,
                batters_faced,
                hits,
                doubles,
                triples,
                home_runs,
                walks,
                int_walks,
                hit_by_pitch,
                strikeouts,
                save_opportunities,
                saves,
                saves_blown,
                holds,
                earned_win,
                earned_loss,
                started_game,
                ended_game,
                complete_game,
            ) = 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, False, False, False, False, False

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

            homePitcherTuple = (
                (
                    gameID,
                    homeID,
                    innings_pitched,
                    runs_allowed,
                    earned_runs_allowed,
                    pitch_count,
                    strikes_thrown,
                    balls_thrown,
                    batters_faced,
                    hits,
                    doubles,
                    triples,
                    home_runs,
                    walks,
                    int_walks,
                    hit_by_pitch,
                    strikeouts,
                    save_opportunities,
                    saves,
                    saves_blown,
                    holds,
                    earned_win,
                    earned_loss,
                    started_game,
                    ended_game,
                    complete_game,
                    primary_pos,
                    secondary_pos,
                    tertiary_pos,
                ),
            )
            allPitcherTuple += homePitcherTuple
            pitchersCount += 1

        # -> [HOME] BATTERS
        if homeID in battersList:
            homeBStats = homeVals.get('stats').get('batting')
            primary_pos, secondary_pos, tertiary_pos = None, None, None
            # Get all positions player played
            homePos = homeVals.get('allPositions')
            for i, pos in enumerate(homePos):
                tempPos = pos.get('code')
                if i == 0:
                    primary_pos = tempPos
                elif i == 1:
                    secondary_pos = tempPos
                elif i == 2:
                    tertiary_pos = tempPos
                else:
                    print('I think {awayID} played too many positions in game: {gameID}')

            (
                plate_appearances,
                at_bats,
                hits,
                doubles,
                triples,
                home_runs,
                runs,
                rbis,
                strikeouts,
                walks,
                int_walks,
                hit_by_pitch,
                stolen_bases,
                caught_stealing,
                sac_flies,
                sac_bunts,
                left_on_base,
                gidp,
            ) = 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0

            for k, v in homeBStats.items():
                if k == 'plateAppearances':
                    plate_appearances = int(v)
                elif k == 'atBats':
                    at_bats = int(v)
                elif k == 'hits':
                    hits = int(v)
                elif k == 'doubles':
                    doubles = int(v)
                elif k == 'triples':
                    triples = int(v)
                elif k == 'homeRuns':
                    home_runs = int(v)
                elif k == 'runs':
                    runs = int(v)
                elif k == 'rbi':
                    rbis = int(v)
                elif k == 'strikeOuts':
                    strikeouts = int(v)
                elif k == 'baseOnBalls':
                    walks = int(v)
                elif k == 'intentionalWalks':
                    int_walks = int(v)
                elif k == 'hitByPitch':
                    hit_by_pitch = int(v)
                elif k == 'stolenBases':
                    stolen_bases = int(v)
                elif k == 'caughtStealing':
                    caught_stealing = int(v)
                elif k == 'sacFlies':
                    sac_flies = int(v)
                elif k == 'sacBunts':
                    sac_bunts = int(v)
                elif k == 'leftOnBase':
                    left_on_base = int(v)
                elif k == 'groundIntoDoublePlay':
                    gidp = int(v)

            homeBatterTuple = (
                (
                    gameID,
                    homeID,
                    plate_appearances,
                    at_bats,
                    hits,
                    doubles,
                    triples,
                    home_runs,
                    runs,
                    rbis,
                    strikeouts,
                    walks,
                    int_walks,
                    hit_by_pitch,
                    stolen_bases,
                    caught_stealing,
                    sac_flies,
                    sac_bunts,
                    left_on_base,
                    gidp,
                    primary_pos,
                    secondary_pos,
                    tertiary_pos,
                ),
            )
            allBatterTuple += homeBatterTuple
            battersCount += 1

    # Ensure that all players and their stats have been accounted for
    if battersLength == battersCount and pitchersLength == pitchersCount:
        # CONNECT TO THE POSTGRESQL SERVER
        conn = psycopg2.connect(**db_config)  # type: ignore
        # CREATE A CURSOR
        cur = conn.cursor()

        # 23 items
        insertBatterSQL = """
            INSERT INTO player_game_batting_statistics
                (game_id, player_id, plate_appearances, at_bats, hits, doubles, triples, home_runs, runs, rbis, strikeouts, walks, int_walks, hit_by_pitch, stolen_bases, caught_stealing, sac_flies, sac_bunts, left_on_base, gidp, primary_position, secondary_position, tertiary_position)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (game_id, player_id) DO UPDATE SET
                plate_appearances=EXCLUDED.plate_appearances,
                at_bats=EXCLUDED.at_bats,
                hits=EXCLUDED.hits,
                doubles=EXCLUDED.doubles,
                triples=EXCLUDED.triples,
                home_runs=EXCLUDED.home_runs,
                runs=EXCLUDED.runs,
                rbis=EXCLUDED.rbis,
                strikeouts=EXCLUDED.strikeouts,
                walks=EXCLUDED.walks,
                int_walks=EXCLUDED.int_walks,
                hit_by_pitch=EXCLUDED.hit_by_pitch,
                stolen_bases=EXCLUDED.stolen_bases,
                caught_stealing=EXCLUDED.caught_stealing,
                sac_flies=EXCLUDED.sac_flies,
                sac_bunts=EXCLUDED.sac_bunts,
                left_on_base=EXCLUDED.left_on_base,
                gidp=EXCLUDED.gidp,
                primary_position=EXCLUDED.primary_position,
                secondary_position=EXCLUDED.secondary_position,
                tertiary_position=EXCLUDED.tertiary_position;
            """

        insertPitcherSQL = """
            INSERT INTO player_game_pitching_statistics
                (game_id, player_id, innings_pitched, runs_allowed, earned_runs_allowed, pitch_count, strikes_thrown, balls_thrown, batters_faced, hits, doubles, triples, home_runs, walks, int_walks, hit_by_pitch, strikeouts, save_opportunities, saves, saves_blown, holds, earned_win, earned_loss, started_game, ended_game, complete_game, primary_position, secondary_position, tertiary_position)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (game_id, player_id) DO UPDATE SET
                innings_pitched=EXCLUDED.innings_pitched,
                runs_allowed=EXCLUDED.runs_allowed,
                earned_runs_allowed=EXCLUDED.earned_runs_allowed,
                pitch_count=EXCLUDED.pitch_count,
                strikes_thrown=EXCLUDED.strikes_thrown,
                balls_thrown=EXCLUDED.balls_thrown,
                batters_faced=EXCLUDED.batters_faced,
                hits=EXCLUDED.hits,
                doubles=EXCLUDED.doubles,
                triples=EXCLUDED.triples,
                home_runs=EXCLUDED.home_runs,
                walks=EXCLUDED.walks,
                int_walks=EXCLUDED.int_walks,
                hit_by_pitch=EXCLUDED.hit_by_pitch,
                strikeouts=EXCLUDED.strikeouts,
                save_opportunities=EXCLUDED.save_opportunities,
                saves=EXCLUDED.saves,
                saves_blown=EXCLUDED.saves_blown,
                holds=EXCLUDED.holds,
                earned_win=EXCLUDED.earned_win,
                earned_loss=EXCLUDED.earned_loss,
                started_game=EXCLUDED.started_game,
                ended_game=EXCLUDED.ended_game,
                complete_game=EXCLUDED.complete_game,
                primary_position=EXCLUDED.primary_position,
                secondary_position=EXCLUDED.secondary_position,
                tertiary_position=EXCLUDED.tertiary_position;
            """

        try:
            # Executing the SQL statement with the data
            cur.executemany(insertBatterSQL, allBatterTuple)
            cur.executemany(insertPitcherSQL, allPitcherTuple)
            conn.commit()

        except (Exception, psycopg2.DatabaseError) as error:
            print(f'ERROR IN GET getGamePlayerStats FUNCTION:\n{error}')
            conn.rollback()
        finally:
            if conn is not None:
                cur.close()
                conn.close()
                return (pitchersLength, battersLength)
                # print(f'[getGamePlayerStats]: Updated {battersLength} position players and {pitchersLength} pitchers for game: {gameID}')


def getTeams26ManRoster(gameID):
    """
    Retrieves both team's 26-man rosters for a given game and inserts into 'players' table.

    Parameters: gameID (int): MLB gameID for a given game.

    Returns: None
    """

    totalPlayerCount, numGames, allPlayerTuple = 0, 0, ()

    gameURL = f'https://statsapi.mlb.com/api/v1.1/game/{gameID}/feed/live'
    response = rq.request('GET', gameURL).json()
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
                playerDOB = dt.strptime(v, '%Y-%m-%d')
            elif k == 'throwHand' or k == 'pitchHand':
                playerThrowHand = v.get('code')
            elif k == 'batHand' or k == 'batSide':
                playerBatHand = v.get('code')

        tempTuple = ((playerID, playerFN, playerLN, playerBatHand, playerThrowHand, playerDOB),)
        playerTuple += tempTuple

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
        print(f'\nOops! Error adding in getTeams26ManRoster function:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            # print(f'[getTeams26ManRoster]: Updated {totalPlayerCount} in the player table')


def getGameInfo(gameURLAPI):
    """
    A function that retrieves game information from a given API URL.

    Parameters: gameURLAPI (str): The URL of the game API.

    Returns: tuple: A tuple containing attendance (int), is_doubleheader (bool), weatherConditions (str), and weatherTemperature (int)
    """

    useThisURL = f'https://statsapi.mlb.com{gameURLAPI}'

    response = rq.request('GET', useThisURL).json()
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
    response = rq.request('GET', useThisURL).json()
    tempGameID = response.get('gameData').get('game').get('pk')
    gameID = int(tempGameID)
    boxScores = response.get('liveData').get('linescore').get('innings')
    bsTuple = ()
    for thing in boxScores:
        inningNumber, awayScore, awayHits, awayErrors, awayLOB, homeScore, homeHits, homeErrors, homeLOB = 0, 0, 0, 0, 0, 0, 0, 0, 0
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
                inningNumber = v

        tempTuple = ((gameID, inningNumber, awayScore, awayHits, awayErrors, awayLOB, homeScore, homeHits, homeErrors, homeLOB),)
        bsTuple += tempTuple

    conn = psycopg2.connect(**db_config)  # type: ignore
    # CREATE A CURSOR
    cur = conn.cursor()
    updateManySQL = """
        INSERT INTO box_scores 
        (game_id, inning_number, away_team_runs, away_team_hits, away_team_errors, away_left_on_base, home_team_runs, home_team_hits, home_team_errors, home_left_on_base)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT(game_id, inning_number) 
        DO UPDATE SET
        game_id = EXCLUDED.game_id, inning_number = EXCLUDED.inning_number, away_team_runs = EXCLUDED.away_team_runs, away_team_hits = EXCLUDED.away_team_hits, away_team_errors = EXCLUDED.away_team_errors, away_left_on_base = EXCLUDED.away_left_on_base, home_team_runs = EXCLUDED.home_team_runs, home_team_hits = EXCLUDED.home_team_hits, home_team_errors = EXCLUDED.home_team_errors, home_left_on_base = EXCLUDED.home_left_on_base;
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


def getFullGameOdds(gameDict):
    """
    A function that retrieves game odds from a specified URL and processes the data to extract moneyline, run line, and total odds for each game. The function connects to a PostgreSQL server to update the odds table with the extracted data.

    Parameters: gameDict (dict): A dictionary containing the game IDs and their corresponding URLs.

    Returns: None
    """

    url = 'https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/84240?format=json'

    try:
        with httpx.Client(http2=False) as client:
            response = client.get(url, headers=headers).json()
            eventGroupings = response.get('eventGroup').get('offerCategories')
    except AttributeError:
        print('There are no full game lines available right now!')
        return

    oddsTuple, numGames, liveGames, nonStd = (), 0, 0, 0

    # GETS GAME IDS THAT ARE NOT LIVE
    nonLiveGames = list(gameDict.keys())

    #! GETS FULL GAME MONEYLINE, RUN LINE AND TOTAL ODDS
    for event in eventGroupings:
        group = str(event.get('name'))
        if group == 'Game Lines':
            subGroup = event.get('offerSubcategoryDescriptors')
            for subEvent in subGroup:
                games = str(subEvent.get('name'))
                if games == 'Game':
                    # GET ARRAY CONTAINING 3 DICTIONARIES (RUN LINE, TOTAL, MONEYLINE) AND LOOP THROUGH EACH ONE
                    subGames = subEvent.get('offerSubcategory').get('offers')
                    for lines in subGames:
                        # CREATE ALL NECESSARY VARIABLES FOR PROPER DATABASE INSERTION
                        awayName, homeName, awayML, homeML, awayRL, homeRL, awayRLodds, homeRLodds, totalNum, overOdds, underOdds = (
                            '',
                            '',
                            '',
                            '',
                            '',
                            '',
                            '',
                            '',
                            '',
                            '',
                            '',
                        )

                        dkID = int(lines[0].get('eventId'))

                        # -- IF CURRENT GAME HAS NOT YET STARTED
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
                                if awayRL == '' or homeRL == '':
                                    awayRL, awayRLodds, homeRL, homeRLodds = None, None, None, None
                                if (totalNum == '' and overOdds == '') or (totalNum == '' and underOdds == ''):
                                    totalNum, overOdds, underOdds = None, None, None
                                if awayML == '' or homeML == '':
                                    awayML, homeML = None, None

                                # print(f'DK GAME ID: {dkID} - {awayName} vs {homeName}\n{awayName}: {awayRL} @ {awayRLodds} || o{totalNum} @ {overOdds} || ML @ {awayML}\n{homeName}: {homeRL} @ {homeRLodds} || u{totalNum} @ {underOdds} || ML @ {homeML}\n')
                                numGames += 1
                                tempTuple = ((dkID, homeML, awayML, homeRL, homeRLodds, awayRL, awayRLodds, totalNum, overOdds, underOdds),)
                                oddsTuple += tempTuple

                        # ! IF CURRENT GAME IS LIVE (used for testing)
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

    updateFullGameSQL = """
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
        execute_batch(cur, updateFullGameSQL, update_tuples)
        conn.commit()

    except (Exception, psycopg2.Error) as error:
        print(f'\nOops! Error adding in getGameOdds function:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'[getGameOdds]: Updated {numGames} full game odds in the odds table')


def getFirstFiveOdds(gameDict):
    """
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
    except AttributeError:
        print('There are no F5 lines available right now!')
        return

    # FUNCTION: GETS GAME IDS THAT ARE NOT LIVE
    nonLiveGames = list(gameDict.keys())

    # print(f'There are {len(nonLiveGames)} upcoming games (NOT LIVE) on DK website')

    # LOOP FOR F5 RUN LINES, TOTALS AND MONEYLINES
    for offerCategory in f5OfferCategories:
        if str(offerCategory.get('name')) == '1st X Innings':
            subcategoryDescriptor = offerCategory.get('offerSubcategoryDescriptors')
            for subCategory in subcategoryDescriptor:
                if str(subCategory.get('name')) == '1st 5 Innings':
                    offerSubCategory = subCategory.get('offerSubcategory')
                    if (str(offerSubCategory.get('name'))) == '1st 5 Innings':
                        offers = offerSubCategory.get('offers')
                        for game in offers:
                            gameID = int(game[0].get('eventId'))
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

                                tempF5Tuple = ((gameID, awayF5MLodds, homeF5MLodds, awayF5RN, awayF5RNodds, homeF5RN, homeF5RNodds, f5TotalNum, f5OverOdds, f5UnderOdds),)
                                oddsF5Tuple += tempF5Tuple
                                numGames += 1

                            else:
                                print(f'{gameID} is currently live and can not be added to the database.\n')
                                liveGames += 1

    # pp.pprint(oddsF5Tuple)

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
            print(f'[getF5Odds]: Updated {numGames} F5 game odds in the odds table.')


def getTeamTotalOdds(gameDict):
    """
    A function that retrieves team total odds from a specified URL and processes the data to extract away and home team total odds for each game.
    The function connects to a PostgreSQL server to update the odds table with the extracted data.

    Parameters: gameDict (dict): A dictionary containing the game IDs and their corresponding team information.

    Returns: None
    """

    url = 'https://sportsbook-nash.draftkings.com/api/sportscontent/dkusco/v1/leagues/84240/categories/724/subcategories/6821?format=json'

    # Failsafe incase no team total lines are available
    try:
        with httpx.Client(http2=False) as client:
            ttResponse = client.get(url, headers=headers).json()
    except AttributeError:
        print('There are no team total lines available right now!')
        return

    ttGameMarkets = ttResponse.get('markets')
    ttGameSelections = ttResponse.get('selections')
    teamTotalTuple, gameCounter = (), 0

    # ~ Iterate through all games in Dict that should be searched for
    for gameID, gameInfo in gameDict.items():
        awayList, homeList = [], []
        awayMarketList, homeMarketList = None, None
        # ~ Find corresponding 'markets' in json data to find ID
        for market in ttGameMarkets:
            # If that market item is a standard team total line
            if market.get('marketType').get('betOfferTypeId') == 6:
                tempTeamAbbr = str(market.get('name').split(':')[0])

                # Format Team ID (if necessary)
                if tempTeamAbbr.split(' ')[0] in ['NY', 'LA', 'CHI']:
                    tempTeamID = convertNameToID(tempTeamAbbr)
                else:
                    tempTeamID = convertNameToID(tempTeamAbbr.split(' ')[0])

                # ~ Check to see if the team found matches the away / home teams
                if tempTeamID == gameInfo['A']:
                    awayList.append(market.get('id'))
                    awayMarketList = market.get('id')

                elif tempTeamID == gameInfo['H']:
                    homeList.append(market.get('id'))
                    homeMarketList = market.get('id')

                else:
                    continue

        # ~ If multiple games (with same teams) found, take the first one that's found
        if len(awayList) > 1 and len(homeList) > 1:
            awayMarketList = awayList[0]
            homeMarketList = homeList[0]

        awayLine, homeLine, awayOverOdds, awayUnderOdds, homeOverOdds, homeUnderOdds = 0, 0, 0, 0, 0, 0

        # ~ Ensure that away and home market lists are not empty
        if awayMarketList is not None or homeMarketList is not None:
            gameCounter += 1
            # Find matching marketId and figure out what line is found
            for gameMarket in ttGameSelections:
                # If it matches the away market
                if gameMarket.get('marketId') == awayMarketList:
                    awayLine = Decimal(gameMarket.get('points'))
                    if gameMarket.get('label') == 'Over':
                        tempDecimalOdds = Decimal(gameMarket.get('displayOdds').get('decimal'))
                        awayOverOdds = convertDecimaltoAmericanOdds(tempDecimalOdds)
                    elif gameMarket.get('label') == 'Under':
                        tempDecimalOdds = Decimal(gameMarket.get('displayOdds').get('decimal'))
                        awayUnderOdds = convertDecimaltoAmericanOdds(tempDecimalOdds)
                    else:
                        print('Neither Over or Under found for:', gameID)
                # If it matches the home market
                elif gameMarket.get('marketId') == homeMarketList:
                    homeLine = Decimal(gameMarket.get('points'))
                    if gameMarket.get('label') == 'Over':
                        tempDecimalOdds = Decimal(gameMarket.get('displayOdds').get('decimal'))
                        homeOverOdds = convertDecimaltoAmericanOdds(tempDecimalOdds)
                    elif gameMarket.get('label') == 'Under':
                        tempDecimalOdds = Decimal(gameMarket.get('displayOdds').get('decimal'))
                        homeUnderOdds = convertDecimaltoAmericanOdds(tempDecimalOdds)
                    else:
                        print('Neither Over or Under found for:', gameID)

            tempTTTuple = ((gameID, awayLine, awayOverOdds, awayUnderOdds, homeLine, homeOverOdds, homeUnderOdds),)
            teamTotalTuple += tempTTTuple

    # CONNECT TO THE POSTGRESQL SERVER
    conn = psycopg2.connect(**db_config)  # type: ignore
    # CREATE A CURSOR
    cur = conn.cursor()

    updateTeamTotalSQL = """
        UPDATE odds
        SET
            tt_away_line = %s,
            tt_away_over_odds = %s,
            tt_away_under_odds = %s,
            tt_home_line = %s,
            tt_home_over_odds = %s,
            tt_home_under_odds = %s
        WHERE odds_id = %s;
    """

    try:
        update_tuples = [
            (
                item[1],  # tt_away_line
                item[2],  # tt_away_over_odds
                item[3],  # tt_away_under_odds
                item[4],  # tt_home_line
                item[5],  # tt_home_over_odds
                item[6],  # tt_home_under_odds
                item[0],  # odds_id
            )
            for item in teamTotalTuple
        ]

        # Executing the SQL statement with the data
        execute_batch(cur, updateTeamTotalSQL, update_tuples)
        conn.commit()

    except (Exception, psycopg2.Error) as error:
        print(f'ERROR IN getTeamTotalOdds() FUNCTION:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'[getTeamTotalOdds]: Updated {gameCounter} games with team total odds in odds table.')


def getFirstFiveTeamTotalOdds(gameDict):
    """
    A function that retrieves F5 team total odds from a specified URL and processes the data to extract away and home f5 team total odds for each game.
    The function connects to a PostgreSQL server to update the odds table with the extracted data.

    Parameters: gameDict (dict): A dictionary containing the game IDs and their corresponding team information.

    Returns: None
    """

    url = 'https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/84240/categories/1626/subcategories/15628?format=json'

    # Failsafe incase no f5 team total lines are available
    try:
        with httpx.Client(http2=False) as client:
            response = client.get(url, headers=headers).json()
    except AttributeError:
        print('There are no team total lines available right now!')
        return

    f5TeamTotalTuple = ()
    idsList, idsListLen = list(gameDict.keys()), len(gameDict)

    offerCategories = response.get('eventGroup').get('offerCategories')
    for offerCategory in offerCategories:
        if offerCategory.get('name') == '1st X Innings':
            offerSubcategoryDescriptors = offerCategory.get('offerSubcategoryDescriptors')
            for subCategory in offerSubcategoryDescriptors:
                if '5' in subCategory.get('name'):
                    if subCategory.get('offerSubcategory').get('name') == '1st 5 Innings':
                        # ~ offerSubcategory is a list for each game found on through API
                        offerSubcategory = subCategory.get('offerSubcategory').get('offers')
                        for game in offerSubcategory:
                            jsonGameID = int(game[0].get('eventId'))
                            for dictID, vals in gameDict.items():
                                if dictID == jsonGameID:
                                    # pp.pprint(game)
                                    gameID, awayID, homeID = dictID, vals['A'], vals['H']
                                    awayF5TeamTotalLine, awayF5TeamTotalOver, awayF5TeamTotalUnder, homeF5TeamTotalLine, homeF5TeamTotalOver, homeF5TeamTotalUnder = 0, 0, 0, 0, 0, 0
                                    for gameOffer in game:
                                        # ~ Select only Team Total Offers
                                        #! Sketchy!! Could be updated at any given moment and break this function
                                        if ':' in gameOffer.get('label') and int(gameOffer.get('eventId')) in idsList:
                                            tempTeamID, underTest, overTest, lineTest = '', 0, 0, 0
                                            overUnderMarkets = gameOffer.get('outcomes')

                                            # Get Team ID and format (if necessary)
                                            tempTeamAbbr = gameOffer.get('label').split(':')[0]
                                            if tempTeamAbbr.split(' ')[0] in ['NY', 'LA', 'CHI']:
                                                tempTeamID = convertNameToID(tempTeamAbbr)
                                            else:
                                                tempTeamID = convertNameToID(tempTeamAbbr.split(' ')[0])

                                            # Search between over and under data for each given game
                                            for side in overUnderMarkets:
                                                tempDecimalOdds = Decimal(side.get('oddsDecimal'))
                                                testOdds = convertDecimaltoAmericanOdds(tempDecimalOdds)
                                                lineTest = side.get('line')
                                                if side.get('label') == 'Over':
                                                    overTest = testOdds
                                                else:
                                                    underTest = testOdds

                                            # Determine if away or home team in given game
                                            if tempTeamID == awayID:
                                                awayF5TeamTotalLine, awayF5TeamTotalOver, awayF5TeamTotalUnder = lineTest, overTest, underTest
                                            elif tempTeamID == homeID:
                                                homeF5TeamTotalLine, homeF5TeamTotalOver, homeF5TeamTotalUnder = lineTest, overTest, underTest
                                            else:
                                                print('oooh something went wrong getting F5 team totals..')
                                    tempTuple = ((gameID, awayF5TeamTotalLine, awayF5TeamTotalOver, awayF5TeamTotalUnder, homeF5TeamTotalLine, homeF5TeamTotalOver, homeF5TeamTotalUnder),)
                                    f5TeamTotalTuple += tempTuple

    updateLen = len(f5TeamTotalTuple)
    # if len(gameDict) != updateLen:
    #     print(f'Hmmm something is amiss!    Dict Length {idsListLen} != Tuple Length {updateLen}')

    # CONNECT TO THE POSTGRESQL SERVER
    conn = psycopg2.connect(**db_config)  # type: ignore
    # CREATE A CURSOR
    cur = conn.cursor()

    updateF5TeamTotalSQL = """
        UPDATE odds
        SET
            f5_tt_away_line = %s,
            f5_tt_away_over_odds = %s,
            f5_tt_away_under_odds = %s,
            f5_tt_home_line = %s,
            f5_tt_home_over_odds = %s,
            f5_tt_home_under_odds = %s
        WHERE odds_id = %s;
    """

    try:
        update_tuples = [
            (
                item[1],  # f5_tt_away_line
                item[2],  # f5_tt_away_over_odds
                item[3],  # f5_tt_away_under_odds
                item[4],  # f5_tt_home_line
                item[5],  # f5_tt_home_over_odds
                item[6],  # f5_tt_home_under_odds
                item[0],  # odds_id
            )
            for item in f5TeamTotalTuple
        ]

        # Executing the SQL statement with the data
        execute_batch(cur, updateF5TeamTotalSQL, update_tuples)
        conn.commit()

    except (Exception, psycopg2.Error) as error:
        print(f'ERROR IN getFirstFiveTeamTotalOdds() FUNCTION:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'[getFirstFiveTeamTotalOdds]: Updated {updateLen} games with F5 team total odds in odds table.')


def searchPastGames(searchFromDate=None, searchToDate=None, runPlayers=True):
    """
    A function that searches for past games based on the provided date range or defaults to yesterday's games.

    Parameters:
        searchFromDate (str): The starting date of the search range in the format 'YYYY-MM-DD'. Default is None.
        searchToDate (str): The ending date of the search range in the format 'YYYY-MM-DD'. Default is None.
        runPlayers (bool): Determines if the function will retrieve players data. Default is True (Yes).

    Returns: None
    """
    yesterdayDate = dt.today() - timedelta(days=1)
    yesterdayDate = yesterdayDate.strftime('%Y-%m-%d')

    # If no parameters given, search yesterday's games
    if searchFromDate is None and searchToDate is None:
        url = f'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={yesterdayDate}&endDate={yesterdayDate}'

    # If 1 parameter given, search that date
    elif searchFromDate is not None and searchToDate is None:
        if searchFromDate == 't' or searchFromDate == 'today':
            url = 'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1'
        else:
            searchDate = dt.strptime(searchFromDate, '%Y-%m-%d').strftime('%Y-%m-%d')
            url = f'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={searchDate}&endDate={searchDate}'

    # If 2 parameters given, search between those dates (inclusive)
    else:
        searchFrom = dt.strptime(searchFromDate, '%Y-%m-%d').strftime('%Y-%m-%d')  # type: ignore
        searchTo = dt.strptime(searchToDate, '%Y-%m-%d').strftime('%Y-%m-%d')  # type: ignore
        url = f'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={searchFrom}&endDate={searchTo}'

    response = rq.request('GET', url).json()
    gamesData = response.get('dates')
    gameCounter, gamesTuple, gameIDs = 0, (), []
    tempBlen, tempPlen = 0, 0
    gameStatus = ''

    for days in gamesData:
        daGames = days.get('games')
        for i in daGames:
            # If a given game is over (F/Final or O/Over)
            if i.get('status').get('statusCode') == 'F' or i.get('status').get('statusCode') == 'O':
                """
                R: Regular Season Game Type
                F: Wildcard Game
                D: Divisional (ALDS/NLDS)
                L: Championship Series (ALCS/NLCS)
                W: World Series
                A: All Star Game
                """
                # Regular season game
                if i.get('gameType') == 'R':
                    isPost = False
                # Postseason game
                elif i.get('gameType') == 'F' or i.get('gameType') == 'D' or i.get('gameType') == 'L' or i.get('gameType') == 'W':
                    isPost = True
                # All Star Game
                elif i.get('gameType') == 'A':
                    print('All Star Game Detected: Skipping...')
                    break

                gameCounter += 1
                gameID = int(i.get('gamePk'))
                venueID = int(i.get('venue').get('id'))
                seasonID = int(i.get('season'))
                gameLink = i.get('link')
                awayID = int(i.get('teams').get('away').get('team').get('id'))
                homeID = int(i.get('teams').get('home').get('team').get('id'))
                awayRuns = int(i.get('teams').get('away').get('score'))
                homeRuns = int(i.get('teams').get('home').get('score'))

                is_doubleheader = False
                if i.get('doubleHeader') == 'Y':
                    is_doubleheader = True

                gameStatus = 'F'

                gameIDs.append(gameLink)

                # function: Call helper function to get
                game_attendance, gameWeather, gameTemperature = getGameInfo(gameLink)

                # helper function: retrieves a given game's box score and inserts into 'box_scores' table
                getGameBoxScore(gameLink)

                # Run the default unless specified
                if runPlayers is True:
                    # helper function: retrieves and inserts all players (active) for a given game into 'players'
                    getTeams26ManRoster(gameID)

                    # helper function: retrieves all players (w/stats) in a given game and inserts into 'player_game_batting_statistics' or 'player_game_pitching_statistics'
                    pitchLength, batLength = getGamePlayerStats(gameID)
                    tempPlen += pitchLength
                    tempBlen += batLength

                # ! DESPERATELY NEED TO FIGURE OUT NEW WAY TO DETERMINE DATETIME FOR RESCHEDULED GAMES
                #! NEED TO FIGURE OUT BETTER WAY TO DO THIS.. DOESN'T TAKE INTO ACCOUNT GAMES THAT ARE POSTPONED MULTIPLE TIMES

                # ! NEED TO WAIT UNITL THERES A POSTPONED GAME TO FULLY FIX

                # If given game is rescheduled for some reason
                if isinstance(i.get('rescheduledFrom'), str) is True:
                    # FORMAT GAMETIME TIMESTAMP FOR DATABASE (UTC)
                    actualDate = str(i.get('gameDate'))
                    actualDate = dt.strptime(actualDate, '%Y-%m-%dT%H:%M:%SZ')

                    # FORMAT RESCHEDULE TIMESTAMP FOR DATABASE (UTC)
                    scheduleDate = str(i.get('rescheduledFrom'))
                    scheduleDate = dt.strptime(scheduleDate, '%Y-%m-%dT%H:%M:%SZ')

                # If given game is not rescheduled, scheduled and actual date are the same
                elif isinstance(i.get('rescheduledFrom'), str) is False:
                    # FORMAT GAMETIME TIMESTAMP FOR DATABASE (UTC)
                    actualDate = str(i.get('gameDate'))
                    actualDate = dt.strptime(actualDate, '%Y-%m-%dT%H:%M:%SZ')
                    scheduleDate = actualDate

                # 16 items
                tempTuple = (
                    (gameID, seasonID, homeID, awayID, scheduleDate, actualDate, is_doubleheader, venueID, game_attendance, gameWeather, gameTemperature, awayRuns, homeRuns, gameStatus, isPost, None),
                )
                gamesTuple += tempTuple

            # If a given game is live -- 'In Progress'
            elif i.get('status').get('statusCode') == 'I':
                gameID = int(i.get('gamePk'))
                gameStatus = 'L'

            # If a given game has not started -- 'Pre-Game / Preview' or Scheduled
            elif i.get('status').get('statusCode') == 'P' or i.get('status').get('statusCode') == 'S' or i.get('status').get('statusCode') == 'PW':
                gameID = int(i.get('gamePk'))
                gameStatus = 'S'

            # If a given game is delayed
            elif i.get('status').get('statusCode') == 'DR':
                gameID = int(i.get('gamePk'))
                delayReason = i.get('status').get('reason')
                updateGameStatus(gameID)
                print(f'{gameID} delayed due to {delayReason}')

            else:
                gameID = int(i.get('gamePk'))
                statusCode = i.get('status').get('statusCode')
                print(f'{gameID} has unknown status code: {statusCode}')

    if runPlayers is True:
        print(f'[getGamePlayerStats]: Updated stats of {tempPlen} pitchers and {tempBlen} batters over {gameCounter} games')

    # CONNECT TO THE POSTGRESQL SERVER
    conn = psycopg2.connect(**db_config)  # type: ignore
    # CREATE A CURSOR
    cur = conn.cursor()

    insertManySQL = """
        INSERT INTO games
            (game_id, season_id, home_team_id, away_team_id, scheduled_date, actual_date, is_doubleheader, venue_id, attendance, weather, temperature_f, away_runs_scored, home_runs_scored, game_status, is_postseason, reschedule_date)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (game_id) DO UPDATE SET
            game_id = EXCLUDED.game_id, season_id = EXCLUDED.season_id, home_team_id = EXCLUDED.home_team_id, away_team_id = EXCLUDED.away_team_id, scheduled_date = EXCLUDED.scheduled_date, actual_date = EXCLUDED.actual_date, is_doubleheader = EXCLUDED.is_doubleheader, venue_id = EXCLUDED.venue_id, attendance = EXCLUDED.attendance, weather = EXCLUDED.weather, temperature_f = EXCLUDED.temperature_f, away_runs_scored = EXCLUDED.away_runs_scored, home_runs_scored = EXCLUDED.home_runs_scored, game_status = EXCLUDED.game_status, is_postseason = EXCLUDED.is_postseason, reschedule_date = EXCLUDED.reschedule_date;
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
            print(f'[searchPastGames]: Updated {gameCounter} games in games table.')


def updateGameStatus(gameID, gameStatus='P'):
    # CONNECT TO THE POSTGRESQL SERVER
    conn = psycopg2.connect(**db_config)  # type: ignore
    # CREATE A CURSOR
    cur = conn.cursor()

    gameStatusUpdate = """
        UPDATE games
        SET game_status = %s
        WHERE game_id = %s;
    """

    try:
        # Executing the SQL statement with the data
        cur.execute(gameStatusUpdate, (gameStatus, gameID))
        conn.commit()

    except (Exception, psycopg2.DatabaseError) as error:
        print(f'ERROR IN GET updateGameStatus FUNCTION:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()


def prepareFutureOdds():
    """
    Retrieves upcoming games from MLB api, matches each game with corresponding DraftKings ID and inserts into 'odds' table

    Updates games table with correct venue_id

    Returns: None
    """
    today, tomorrow = dt.today(), dt.today() + timedelta(days=1)
    today, tomorrow = today.strftime('%Y-%m-%d'), tomorrow.strftime('%Y-%m-%d')
    url = f'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={today}&endDate={tomorrow}'
    dupeGames, numGames, matchingNumGames, bookmakerID, gameOddsTuple, gameVenueStatusTuple = 0, 0, 0, 'draftkings', (), ()
    gamesLive = False

    # helper function: retrieves all upcoming DK game IDs (games not yet started)
    dkGameDict = getDKGameIDS()

    response = rq.request('GET', url).json()
    gameDates = response.get('dates')
    for date in gameDates:
        allGames = date.get('games')
        # ITERATE THROUGH ALL GAMES (FROM MLB)
        for game in allGames:
            # Ensure that the game (on mlb) contains data
            if game.get('gamePk') is not None and game.get('link') is not None:
                # -> If game status is 'Scheduled'
                if game.get('status').get('statusCode') == 'S':
                    numGames += 1
                    # GET DATA FROM THE MLB TO BE INSERTED INTO THE 'odds' DATABASE
                    mlbGameID = int(game.get('gamePk'))
                    awayTeamID = int(game.get('teams').get('away').get('team').get('id'))
                    homeTeamID = int(game.get('teams').get('home').get('team').get('id'))
                    venueID = int(game.get('venue').get('id'))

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
                            # print(DK_ID_dict[0], DK_ID_dict[1])

                            # ENSURE THAT THE SCHEDULED DATE MATCHES
                            if scheduledGameTimeUTC.date() == DK_ID_dict[2].date():
                                # print(scheduledGameTimeUTC.date(), DK_ID_dict[2].date(), '\n\n')
                                matchingNumGames += 1
                                tempTuple = ((dkGameID, mlbGameID, bookmakerID),)
                                tempTuple2 = ((mlbGameID, venueID, 'S'),)

                                gameOddsTuple += tempTuple
                                gameVenueStatusTuple += tempTuple2

                                # print(f'{DK_ID_dict[0]} vs {DK_ID_dict[1]}\n{scheduledGameTimeUTC.date()} vs {DK_ID_dict[2].date()}\nDK ID: {dkGameID}\nMLB ID: {mlbGameID}\n')

                # -> If game status is finished (F/Final | O/Over)
                elif game.get('status').get('statusCode') == 'F' or game.get('status').get('statusCode') == 'O':
                    mlbGameID = int(game.get('gamePk'))
                    # print(f'STATUS [F] -- GAME IS OVER {mlbGameID}')

                # -> If game status is live (I/In Progress | P/Preview)
                elif game.get('status').get('statusCode') == 'I' or game.get('status').get('statusCode') == 'P' or game.get('status').get('statusCode') == 'PW':
                    mlbGameID = int(game.get('gamePk'))
                    gamesLive = True
                    # print(f'STATUS [I] -- GAME IS IN PROGRESS / LIVE {mlbGameID}')

                # -> If game status is delayed
                elif game.get('status').get('statusCode') == 'DR' or game.get('status').get('statusCode') == 'P':
                    gameID = int(game.get('gamePk'))
                    venueID = int(game.get('venue').get('id'))
                    delayReason = game.get('status').get('reason')
                    print(f'{gameID} delayed due to {delayReason}')

                    tempTuple = ((gameID, venueID, 'P'),)
                # -> If game status is unknown
                else:
                    futureStatus = game.get('status').get('statusCode')
                    print(f'Game status in getFutureGames function is non-standard: {futureStatus}')

    # CONNECT TO THE POSTGRESQL SERVER
    conn = psycopg2.connect(**db_config)  # type: ignore
    # CREATE A CURSOR
    cur = conn.cursor()

    insertQueryOdds = """
        INSERT INTO odds (odds_id, game_id, bookmaker_name) 
        VALUES (%s,%s,%s)
        ON CONFLICT DO NOTHING;
    """

    # QUERY FOR INSERTING
    insertGameInfo = """
    INSERT INTO games
        (game_id, venue_id, game_status)
    VALUES 
        (%s,%s,%s)
    ON CONFLICT (game_id) DO UPDATE SET
        venue_id = EXCLUDED.venue_id,
        game_status = EXCLUDED.game_status;
    """
    try:
        cur.executemany(insertQueryOdds, gameOddsTuple)
        cur.executemany(insertGameInfo, gameVenueStatusTuple)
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
            if gamesLive is True:
                updateLiveGameScores()
            # print(f'[searchFutureGame()]: Matched {matchingNumGames} IDs together. {dupeGames} dupe games.')


def updateLiveGameScores():
    """
    Fetches live game scores from the MLB API and updates the 'games' with corresponding data.

    Parameters: None

    Returns: None
    """
    url = 'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1'

    response = rq.request('GET', url).json()
    gamesData = response.get('dates')
    liveGamesCounter, liveGameList = 0, []
    if len(gamesData) == 0:
        print('There are no live games right now!')
        return
    for thing in gamesData:
        gameID, awayRuns, homeRuns = 0, 0, 0
        daGames = thing.get('games')
        for i in daGames:
            # ~ If game status is Live || I - In Progress
            if i.get('status').get('statusCode') == 'I':
                liveGamesCounter += 1
                awayRuns = int(i.get('teams').get('away').get('score'))
                homeRuns = int(i.get('teams').get('home').get('score'))
                gameStatus = 'L'
                gameID = int(i.get('gamePk'))
                liveGameList.append((awayRuns, homeRuns, gameStatus, gameID))

    # Connect to PostgreSQL database
    conn = psycopg2.connect(**db_config)  # type: ignore
    # CREATE A CURSOR
    cur = conn.cursor()

    liveScoreUpdate = """
        UPDATE games
        SET away_runs_scored = %s,
            home_runs_scored = %s,
            game_status = %s
        WHERE game_id = %s;
    """

    try:
        # Executing the SQL statement with the data
        cur.executemany(liveScoreUpdate, liveGameList)
        conn.commit()

    except (Exception, psycopg2.DatabaseError) as error:
        print(f'ERROR IN GET getLiveGameScores FUNCTION:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'[updateLiveGameScores] Updated {liveGamesCounter} game live scores.')


def getDKGameIDS():
    """
    Retrieves DK IDs currently listed on website and inserts into Dict

    Parameters: None

    Returns: Dict of upcoming games with keys: away_id, home_id, game_date
    """

    url = 'https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/84240?format=json'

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

    return slateDict


def main():
    rightNow = dt.today()
    rightNow = dt.now()
    yesterdayDate = rightNow - timedelta(days=1)

    rnYR, rnM, rnD = str(rightNow.year), str(rightNow.month).zfill(2), str(rightNow.day).zfill(2)
    yestYR, yestM, yestD = str(yesterdayDate.year), str(yesterdayDate.month).zfill(2), str(yesterdayDate.day).zfill(2)
    rnDateString = f'{rnYR}-{rnM}-{rnD}'
    yestDateString = f'{yestYR}-{yestM}-{yestD}'
    openingDay = '2024-03-28'

    def userFunctionMenu():
        # Function menu options
        submenu2_options = ['searchFutureGames()', 'searchPastGames()', 'getGameOdds()', 'getF5Odds()', 'getTeamTotalOdds()', 'getTeams26ManRoster()', 'getTeamPlayerStats()', 'Back']
        submenu2_terminal_menu = TerminalMenu(submenu2_options, title='Run Single Functions Menu')
        while True:
            submenu2_choice = submenu2_terminal_menu.show()
            # * searchFutureGames()
            if submenu2_choice == 0:
                prepareFutureOdds()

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
                getFullGameOdds(tempDict)

            # * getF5Odds()
            elif submenu2_choice == 3:
                tempDict = getDKGameIDS()
                getFirstFiveOdds(tempDict)

            # * getTeamTotalOdds()
            elif submenu2_choice == 4:
                tempDict = getDKGameIDS()
                getTeamTotalOdds(tempDict)

            # * getTeams26ManRoster()
            elif submenu2_choice == 5:
                userInput = input('Enter a date to search for [YYYY-MM-DD]: ')
                if userInput == '':
                    getTeams26ManRoster(rnDateString)
                else:
                    getTeams26ManRoster(userInput)

            # * getGamePlayerStats()
            elif submenu2_choice == 6:
                getGamePlayerStats('745881')

            # * Back
            elif submenu2_choice == len(submenu2_options) - 1:
                break

    def PreviousGameSearchMenu():
        # Previous Day Advanced Search
        submenu1_options = ["Search today's games", "Search yesterday's games", "Search a specific day's games", 'Search a date range', 'Back']
        submenu1_terminal_menu = TerminalMenu(submenu1_options, title='Check past games Menu')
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
                if search_date1 == 'all':
                    searchPastGames(openingDay, rnDateString)
                    break
                else:
                    search_date2 = input('Enter an ending date for your search [YYYY-MM-DD]: ')
                    searchPastGames(search_date1, search_date2)
            # * Back
            elif submenu1_choice == len(submenu1_options) - 1:
                break

    main_menu_title = '  MLB Main Menu.\n  Press Q or Esc to quit. \n'
    main_menu_items = [
        'Run everything!',
        'Run everything! (No Players)',
        'Update Live Game Scores',
        'Get Upcoming Game Odds',
        'Advanced Previous Game Search',
        'Show Functions Menu',
        'Test getPlayerStats Function!',
        'Quit',
    ]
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
            prepareFutureOdds()
            tempDict = getDKGameIDS()
            getFullGameOdds(tempDict)
            getFirstFiveOdds(tempDict)
            getTeamTotalOdds(tempDict)
            getFirstFiveTeamTotalOdds(tempDict)
            main_menu_exit = True

        elif main_sel == 1:
            searchPastGames('t', None, False)
            prepareFutureOdds()
            tempDict = getDKGameIDS()
            getFullGameOdds(tempDict)
            getFirstFiveOdds(tempDict)
            getTeamTotalOdds(tempDict)
            getFirstFiveTeamTotalOdds(tempDict)
            main_menu_exit = True

        # * Update Live Game Scores
        elif main_sel == 2:
            updateLiveGameScores()
            main_menu_exit = True

        # * Get Future Game Odds
        elif main_sel == 3:
            prepareFutureOdds()
            tempDict = getDKGameIDS()
            getFullGameOdds(tempDict)
            getFirstFiveOdds(tempDict)
            getTeamTotalOdds(tempDict)
            getFirstFiveTeamTotalOdds(tempDict)

        # * Advanced Previous Game Search
        elif main_sel == 4:
            PreviousGameSearchMenu()

        # * Single Functions Menu
        elif main_sel == 5:
            userFunctionMenu()
            main_menu_exit = True

        elif main_sel == 6:
            getGamePlayerStats('745881')

        # * Quit
        elif main_sel == 7 or main_sel is None:
            main_menu_exit = True
            print('Goodbye!')


if __name__ == '__main__':
    main()
else:
    print('OOPSIE SOMETHING BAD HAPPENED!')
