# manual_mlbMain.py

from datetime import datetime as dt, tzinfo
from datetime import timedelta
from decimal import Decimal
from math import inf
import sched
import pytz

import httpx
import pprint as pp


# USED FOR INSERTING INTO POSTGRES DATABASE
import psycopg2
import requests as rq

# USED FOR CONVERTING TIME FROM UTC -> LOCAL
from dateutil import tz
from psycopg2.extras import execute_batch

from db_config import db_config

headers = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4.1 Safari/605.1.15'}

""" API ENDPOINTS
=> Base MLB API: https://statsapi.mlb.com/api/v1/
    -> Today Schedule: https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1
    -> Date Range Schedule: https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={YYYY-MM-DD}&endDate={YYYY-MM-DD}
    -> Game: https://statsapi.mlb.com/api/v1.1/game/{gameID}/feed/live
    -> Venues: https://statsapi.mlb.com/api/v1/venues
    -> Roster: https://statsapi.mlb.com/api/v1/teams/{teamId}/roster
~ Useful Resource for MLB API Endpoints: https://github.com/toddrob99/MLB-StatsAPI/wiki/Endpoints
~ VERY USEFUL RESOURCE: https://www.reddit.com/r/Sabermetrics/comments/99yvdc/statsapi_working_documentation/

~> https://statsapi.mlb.com/api/v1/people/630105/stats?stats=gameLog,statSplits,statsSingleSeason&group=hitting&gameType=R&sitCodes=1,2,3,4,5,6,7,8,9,10,11,12&season=2024&language=en?format=json
~> https://statsapi.mlb.com/api/v1/people?personIds=434378,519203&hydrate=stats(group=[hitting,pitching],type=[statSplits],sitCodes=[vr,vl])&season=2024&language=en?format=json
~> https://statsapi.mlb.com/api/v1/people?personIds=630144,630105&hydrate=stats(group=[hitting,pitching],type=[statSplits],sitCodes=[vr,vl])&season=2024&language=en?format=json

=> Template DraftKings API Endpoint Links
    -> Full Game Lines (Moneyline, Run Line): https://sportsbook-nash.draftkings.com/api/sportscontent/dkusco/v1/leagues/84240?format=json
    -> Full Game Team Totals - https://sportsbook-nash.draftkings.com/api/sportscontent/dkusco/v1/leagues/84240/categories/1674/subcategories/16209?format=json
    -> First 5 Innings (729) - Moneyline, Run Line, Total, Team Totals: https://sportsbook-nash.draftkings.com/api/sportscontent/dkusco/v1/leagues/84240/categories/1626/subcategories/15628?format=json
"""

# ~~ START OF HELPER FUNCTIONS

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
    Returns the line (key) with the closest F5 total runs, the corresponding over odds, and the under odds.
    """

    def abs_diff(odds):
        return abs(odds + 110)

    closestLines = []
    minDiffSum = inf

    for closestLine in set(over.keys()) & set(under.keys()):
        overDiff = abs_diff(over[closestLine])
        underDiff = abs_diff(under[closestLine])
        diffSum = overDiff + underDiff

        if diffSum < minDiffSum:
            minDiffSum = diffSum
            closestLines = [(closestLine, over[closestLine], under[closestLine])]
        elif diffSum == minDiffSum:
            closestLines.append((closestLine, over[closestLine], under[closestLine]))

    if closestLines:
        closestLine, closestOverOdds, closestUnderOdds = closestLines[0]
        return round(float(closestLine),1), int(closestOverOdds), int(closestUnderOdds)
    else:
        print('Error trying to find closest F5 O/U line')
        return None, None, None


def getClosestF5RunlineLine(awayDict, homeDict):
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

    awayLines, awayOdds = list(awayDict.keys()), list(awayDict.values())
    homeLines, homeOdds = list(homeDict.keys()), list(homeDict.values())

    # Find the index of the value closest to -110 in each dictionary
    awayDiff = [abs(value + 110) for value in awayOdds]
    awayIndex = awayDiff.index(min(awayDiff))
    homeDiff = [abs(value + 110) for value in homeOdds]
    homeIndex = homeDiff.index(min(homeDiff))

    # Ensure the chosen keys are different
    if awayLines[awayIndex] == homeLines[homeIndex]:
        awayIndex = 1 - awayIndex

    awayLine, awayOdd = round(awayLines[awayIndex],1), int(awayOdds[awayIndex])
    homeLine, homeOdd = round(homeLines[homeIndex],1), int(homeOdds[homeIndex])

    if abs(awayLine) == abs(homeLine):
        return (awayLine, awayOdd), (homeLine, homeOdd)
    else:
        print(f'Error calculating F5 run line. Lines do not match: {awayLine} - {homeLine}')
        return None, None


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
        # 'OAK': 133,
        "A's": 133,
        'Athletics': 133,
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

    if float(someOdds) >= 2.00:
        return int(round((someOdds - 1) * 100))
    else:
        return int(round(-100 / (someOdds - 1)))


def updateRosterHelper(playerIDsString):
    playersURL = f'https://statsapi.mlb.com/api/v1/people?personIds={playerIDsString}&season=2024&hydrate=currentTeam,transactions'
    r = rq.request('GET', playersURL).json()
    playersList = r.get('people')
    numPlayers, playerRosterTuple = 0, ()
    for player in playersList:
        numPlayers += 1
        pID = int(player.get('id'))
        startDate = None
        pTeamID = int(player.get('currentTeam').get('id'))
        print(player.get('nameFirstLast'))
        for thing in player.get('transactions'):
            # -> If transaction code is either TR: trade, CLW: claimed off waivers
            if thing.get('typeCode') == 'TR' or thing.get('typeCode') == 'CLW' or thing.get('typeCode') == 'SGN':
                if int(thing.get('toTeam').get('id')) == pTeamID:
                    startDate = str(thing.get('date'))
                    startDate = dt.strptime(startDate, '%Y-%m-%d')
                    playerRosterTuple += ((pID, pTeamID, startDate),)
            else:
                print(thing.get('typeCode'))

    pp.pprint(playerRosterTuple)
    print('Tuple Length:', len(playerRosterTuple))
    return

    # Connect to PostgreSQL database
    conn = psycopg2.connect(**db_config)  # type: ignore
    # CREATE A CURSOR
    cur = conn.cursor()

    updatePlayerRosters = """
        INSERT INTO players_teams ()
        VALUES ()
        ON CONFLICT ---
    """

    try:
        # Executing the SQL statement with the data
        cur.executemany(updatePlayerRosters, playerRosterTuple)
        conn.commit()

    except (Exception, psycopg2.DatabaseError) as error:
        print(f'ERROR IN GET getLiveGameScores FUNCTION:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'[updateRosterHelper] Updated {numPlayers} game live scores.')
            return numPlayers


# ~~END OF HELPER FUNCTIONS


def updateTeamRosters():
    """
    Updates team rosters by iterating over a list of team IDs, retrieves corresponding roster for each team,
    concatenates player IDs into str and passes to updateRosterHelper function
    and then updates the player data by calling the updateRosterHelper function.

    Parameters: None

    Returns: None
    """
    # List of all 30 MLB teams in alphabetical order
    teamIDList = [133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 158, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121]

    # Break up team ids into chunks of 5 (maybe re-arrange per division later)
    chunkIDList = [teamIDList[x : x + 5] for x in range(0, len(teamIDList), 5)]
    for teamChunk in chunkIDList:
        for team in teamChunk:
            rosterURL = f'https://statsapi.mlb.com/api/v1/teams/{team}/roster'
            r = rq.request('GET', rosterURL).json()
            rosterList = r.get('roster')
            teamIDList = [rosterList[x]['person']['id'] for x in range(len(rosterList))]
            teamPlayersURL = ','.join(map(str, teamIDList))
            pp.pprint(teamPlayersURL)
            updateRosterHelper(teamPlayersURL)
            return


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


# => HELPER FUNCTION ETRIEVES COMPLETED GAME'S INNING BOX SCORE AND UPDATES DATABASE
def getGameBoxScore(gameList):
    """
    Retrieves and inserts box score information for multiple games.

    Parameters:
    gameList (list of str): A list of API endpoint URLs for each game.

    The function retrieves the box score data for each game URL provided in the gameList.
    It extracts inning-wise statistics including runs, hits, errors, and left on base
    for both away and home teams. The extracted data is then inserted into the 'box_scores'
    table in the database. If there is a conflict (same game ID and inning number),
    the existing record is updated with the new data.
    """

    conn = psycopg2.connect(**db_config)  # type: ignore
    cur = conn.cursor()
    updateManySQL = """
        INSERT INTO box_scores
        (game_id, inning_number, away_team_runs, away_team_hits, away_team_errors, away_left_on_base, home_team_runs, home_team_hits, home_team_errors, home_left_on_base)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT(game_id, inning_number)
        DO UPDATE SET
        game_id = EXCLUDED.game_id, inning_number = EXCLUDED.inning_number, away_team_runs = EXCLUDED.away_team_runs, away_team_hits = EXCLUDED.away_team_hits, away_team_errors = EXCLUDED.away_team_errors, away_left_on_base = EXCLUDED.away_left_on_base, home_team_runs = EXCLUDED.home_team_runs, home_team_hits = EXCLUDED.home_team_hits, home_team_errors = EXCLUDED.home_team_errors, home_left_on_base = EXCLUDED.home_left_on_base;
        """
    numGames = len(gameList)
    allBSTuple = ()
    for gameURL in gameList:
        useThisURL = f'https://statsapi.mlb.com{gameURL}'
        response = rq.request('GET', useThisURL).json()
        tempGameID = response.get('gameData').get('game').get('pk')
        gameID = int(tempGameID)
        boxScores = response.get('liveData').get('linescore').get('innings')
        bsTuple = ()
        for inning in boxScores:
            inningNumber = inning.get('num')
            awayScore, awayHits, awayErrors, awayLOB = inning.get('away').get('runs'), inning.get('away').get('hits'), inning.get('away').get('errors'), inning.get('away').get('leftOnBase')
            homeScore, homeHits, homeErrors, homeLOB = inning.get('home').get('runs'), inning.get('home').get('hits'), inning.get('home').get('errors'), inning.get('home').get('leftOnBase')
            tempTuple = ((gameID, inningNumber, awayScore, awayHits, awayErrors, awayLOB, homeScore, homeHits, homeErrors, homeLOB),)
            bsTuple += tempTuple
        allBSTuple += bsTuple

    try:
        cur.executemany(updateManySQL, allBSTuple)
        conn.commit()

    except (Exception, psycopg2.DatabaseError) as error:
        print(f'Oops! Error updating box scores:--> \n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'[getGameBoxScore]: Updated box scores for {numGames} games.')

# => Main function to update past games data
def getPastGamesData(searchFromDate, searchToDate):
    url = f'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={searchFromDate}&endDate={searchToDate}'

    response = rq.request('GET', url).json()
    gamesData = response.get('dates')
    gameLinks = []

    # Connect to PSQL database server and initialize cursor 
    conn = psycopg2.connect(**db_config)  # type: ignore
    cur = conn.cursor()
    insertManySQL = """
        INSERT INTO games
            (game_id, season_id, home_team_id, away_team_id, original_scheduled_date, actual_date, is_doubleheader, venue_id, game_attendance, game_weather, temperature_f, away_runs_scored, home_runs_scored, game_status, is_postseason, is_springtraining, rescheduled_date, game_desc)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (game_id) DO UPDATE SET
            game_id = EXCLUDED.game_id, season_id = EXCLUDED.season_id, home_team_id = EXCLUDED.home_team_id, away_team_id = EXCLUDED.away_team_id, original_scheduled_date = EXCLUDED.original_scheduled_date, actual_date = EXCLUDED.actual_date, is_doubleheader = EXCLUDED.is_doubleheader, venue_id = EXCLUDED.venue_id, game_attendance = EXCLUDED.game_attendance, game_weather = EXCLUDED.game_weather, temperature_f = EXCLUDED.temperature_f, away_runs_scored = EXCLUDED.away_runs_scored, home_runs_scored = EXCLUDED.home_runs_scored, game_status = EXCLUDED.game_status, is_postseason = EXCLUDED.is_postseason, is_springtraining = EXCLUDED.is_springtraining, rescheduled_date = EXCLUDED.rescheduled_date, game_desc = EXCLUDED.game_desc;
    """

    try:
        for day in gamesData:
            day_date = dt.strptime(day.get('date'), '%Y-%m-%d').strftime('%A %B %d, %Y')
            allGamesTuple = ()
            ppdGameCounter, finalGameCounter, liveGameCounter, scheduledGameCounter = 0, 0, 0, 0
            for game in day.get('games'):
                # ! Ensure it is not an exhibition game
                if game.get('gameType') != 'E':
                    # ~ Regular Season game
                    if game.get('gameType') == 'R':
                        isPost, isPre = False, False
                    # ~ Spring Training game
                    elif game.get('gameType') == 'S':
                        isPost, isPre = False, True
                    # ~ Postseason game
                    elif game.get('gameType') == 'F' or game.get('gameType') == 'D' or game.get('gameType') == 'L' or game.get('gameType') == 'W':
                        isPost, isPre = True, False
                        gameDesc = game.get('description')

                    gameID = int(game.get('gamePk'))
                    venueID = int(game.get('venue').get('id'))
                    seasonID = int(game.get('season'))
                    gameLink = game.get('link')
                    awayID, homeID = int(game.get('teams').get('away').get('team').get('id')), int(game.get('teams').get('home').get('team').get('id')) 
                    is_doubleheader = game.get('doubleHeader') == 'Y'
                    scheduledDate, actualDate, rescheduledDate, gameDesc = None, None, None, None

                    gameStatus = game.get('status').get('statusCode')[0]
                    # ~~ Final/Completed games
                    if gameStatus == 'F':
                        finalGameCounter+=1
                        # ~ Rescheduled games
                        if game.get('rescheduledFrom') != None:  # noqa: E711
                            gameDesc = str(game.get('description'))
                            rescheduledDate = str(game.get('rescheduledFrom'))
                            rescheduledDate = dt.strptime(rescheduledDate, '%Y-%m-%dT%H:%M:%SZ').strftime('%m-%d-%Y %H:%M')
                        else:
                            actualDate = str(game.get('gameDate'))
                            actualDate = dt.strptime(actualDate, '%Y-%m-%dT%H:%M:%SZ')

                            scheduledDate = actualDate
                            rescheduledDate = None

                        awayRuns = int(game.get('teams').get('away').get('score'))
                        homeRuns = int(game.get('teams').get('home').get('score'))
                        game_attendance, gameWeather, gameTemperature = getGameInfo(gameLink)

                        #! Ensure the completed game link is added to list (in order to get box scores)
                        gameLinks.append(gameLink)

                    # ~ Pre-Game/Warmup games
                    elif gameStatus == 'P':
                        scheduledGameCounter+=1
                        # ~ Rescheduled games
                        if game.get('rescheduledFrom') != None:  # noqa: E711
                            gameDesc = str(game.get('description'))
                            rescheduledDate = str(game.get('rescheduledFrom'))
                            rescheduledDate = dt.strptime(rescheduledDate, '%Y-%m-%dT%H:%M:%SZ').strftime('%m-%d-%Y %H:%M')
                        else:
                            rescheduledDate = None

                        
                    # ~ Scheduled games
                    elif gameStatus == 'S':
                        scheduledGameCounter += 1
                        if game.get('rescheduledFrom') != None:  # noqa: E711
                            gameDesc = str(game.get('description'))
                            rescheduledDate = str(game.get('rescheduledFrom'))
                            rescheduledDate = dt.strptime(rescheduledDate, '%Y-%m-%dT%H:%M:%SZ').strftime('%m-%d-%Y %H:%M')
                        else:
                            scheduledDate = str(game.get('gameDate'))
                            scheduledDate = dt.strptime(scheduledDate, '%Y-%m-%dT%H:%M:%SZ')

                        actualDate, awayRuns, homeRuns, game_attendance, gameWeather, gameTemperature = None, None, None, None, None, None
                        scheduledGameCounter += 1

                    # ~ Postponed Games
                    elif gameStatus == 'D':
                        ppdGameCounter += 1

                        rescheduledDate = str(game.get('rescheduleDate'))
                        rescheduledDate = dt.strptime(rescheduledDate, '%Y-%m-%dT%H:%M:%SZ').strftime('%m-%d-%Y %H:%M')
                        
                        awayRuns, homeRuns, game_attendance, gameWeather, gameTemperature, actualDate = None, None, None, None, None, None

                    # ~ Cancelled games (Spring Training Games / COVID year)
                    elif gameStatus == 'C':
                        scheduledDate = str(game.get('gameDate'))
                        scheduledDate = dt.strptime(scheduledDate, '%Y-%m-%dT%H:%M:%SZ')
                        actualDate, awayRuns, homeRuns, game_attendance, gameWeather, gameTemperature = None, None, None, None, None, None

                    # ~ In Progress games
                    elif gameStatus == 'I':
                        liveGameCounter += 1
                        actualDate = str(game.get('gameDate'))
                        actualDate = dt.strptime(actualDate, '%Y-%m-%dT%H:%M:%SZ')
                        scheduledDate = actualDate
                        awayRuns = int(game.get('teams').get('away').get('score'))
                        homeRuns = int(game.get('teams').get('home').get('score'))
                        game_attendance, gameWeather, gameTemperature = None, None, None

                    # ~ Game Over status (just finished/finalizing stats)
                    elif gameStatus == 'O':
                        finalGameCounter+=1
                        print(f'Game: {gameID} recently ended, please re-run in a few minutes to get the "'"Final"'" game stats')
                        
                    # ~~ Unknown status game
                    else:
                        unknownGameStatus = gameStatus
                        print(f'\n\t!! WARNING !!\n[getPastGamesData] Unknown game status: {unknownGameStatus}\n[gameID] {awayID} vs {homeID} at {scheduledDate}')

                    # 18 items
                    singleGameTuple = (
                        (
                            gameID,
                            seasonID,
                            homeID,
                            awayID,
                            scheduledDate,
                            actualDate,
                            is_doubleheader,
                            venueID,
                            game_attendance,
                            gameWeather,
                            gameTemperature,
                            awayRuns,
                            homeRuns,
                            gameStatus,
                            isPost,
                            isPre,
                            rescheduledDate,
                            gameDesc,
                        ),
                    )
                    allGamesTuple += singleGameTuple

            # Insert after processing all games for a given day
            if allGamesTuple:
                try:
                    print(f'{day_date}\n{finalGameCounter} completed games.\n{ppdGameCounter} postponed games.\n{liveGameCounter} live games.\n{scheduledGameCounter} upcoming games.\n')
                    cur.executemany(insertManySQL, allGamesTuple)
                    conn.commit()
                except (Exception, psycopg2.DatabaseError) as error:
                    print(f'[getPastGamesData] Error inserting games for {day.get("date")}:\n{error}')
                    conn.rollback()

    except (Exception, psycopg2.DatabaseError) as error:
        print(f'ERROR IN getPastGamesData FUNCTION:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            return gameLinks



# ! The following functions are for getting game odds from DK
# STEP 1 FOR GETTING UPCOMING GAME ODDS
def prepareFutureOdds():
    today, tomorrow = dt.today().strftime('%Y-%m-%d'), (dt.today() + timedelta(days=1)).strftime('%Y-%m-%d')
    url = f'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate={today}&endDate={tomorrow}'
    response = rq.request('GET', url).json()
    dkGameDict = getDKGameIDS()

    bookmakerID, allOddsMatchTuple = 'draftkings', ()
    
    result = [(int(key), int(value['A']), int(value['H']), value['D']) for key, value in dkGameDict.items()]

    # Connect to db and create cursor
    conn = psycopg2.connect(**db_config)  # type: ignore
    cur = conn.cursor()

    # ~ Query that sets up the odds table correctly with unique (PK, FK) constraint
    insertQueryOdds = """
    INSERT INTO odds (odds_id, game_id, bookmaker_name)
    VALUES (%s,%s,%s) ON CONFLICT DO NOTHING;
    """
    try:
        gameDates = response.get('dates')
        for date in gameDates:
            # ITERATE THROUGH ALL GAMES (FROM MLB)
            allGames = date.get('games')
            for game in allGames:
                gameStatus = game.get('status').get('statusCode')[0]
                # ~~
                if gameStatus == 'S' or gameStatus == 'P':
                    mlbGameID = int(game.get('gamePk'))
                    awayTeamID, homeTeamID = int(game.get('teams').get('away').get('team').get('id')), int(game.get('teams').get('home').get('team').get('id'))
                    scheduledGameTimeUTC = str(game.get('gameDate').replace(':00Z',''))
                    scheduledGameTimeUTC = dt.strptime(scheduledGameTimeUTC, '%Y-%m-%dT%H:%M').replace(tzinfo=tz.tzutc())
                    for res in result:
                        if res[1] == awayTeamID and res[2] == homeTeamID and res[3] == scheduledGameTimeUTC:
                            singleOddsMatchTuple = ((res[0], mlbGameID, bookmakerID),)
                            allOddsMatchTuple += singleOddsMatchTuple
                # ~~
                elif gameStatus not in ['F', 'I', 'O', 'D']:
                    print(f'[prepareFutureOdds] Game status in function is unknown:\n{gameStatus}')
                    continue
                
        if allOddsMatchTuple:
            try:
                # cur.executemany(insertQueryOdds, allOddsMatchTuple)
                conn.commit()
                print(f'Initialized {len(allOddsMatchTuple)} games in odds table.')
            except (Exception, psycopg2.DatabaseError) as error:
                print(f'[prepareFutureOdds] Error initializing MLB/DK game ids into odds table:\n{error}')
                conn.rollback()
                
    except (Exception, psycopg2.DatabaseError) as error:
        if error.pgcode == '23505':  # type: ignore
            conn.rollback()
        else:
            print(f'ERROR in prepareFutureGame function:\n{error}')
            conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            return 
                
            
                
    """
                # Ensure that the game (on mlb) contains data
                if game.get('gamePk') is not None and game.get('link') is not None:
                    gameStatusCode = str(game.get('status').get('statusCode')[0])
                    # -> If game status code is 'Scheduled'
                    if gameStatusCode == 'S' or gameStatusCode == 'P':
                        mlbGameID = int(game.get('gamePk'))
                        awayTeamID, homeTeamID = int(game.get('teams').get('away').get('team').get('id')), int(game.get('teams').get('home').get('team').get('id'))

                        # Formats DK timestamp in UTC
                        scheduledGameTimeUTC = str(game.get('gameDate'))
                        scheduledGameTimeUTC = dt.strptime(scheduledGameTimeUTC, '%Y-%m-%dT%H:%M:%SZ')
                        
                        # Iterate through DK dict containing teams and date for a given game
                        for dkGameID, dkGameVals in dkGameDict.items():
                            DK_ID_dict = []
                            for v in dkGameDict[dkGameID].values():
                                # APPEND DICT VALUES INTO SEPARATE LIST
                                DK_ID_dict.append(int(v))
                            
                            # Ensure the away & home teams match
                            if DK_ID_dict[0] is awayTeamID and DK_ID_dict[1] is homeTeamID:                                
                                # Ensure the scheduled datetime matches
                                if scheduledGameTimeUTC.date() == DK_ID_dict[2].date():
                                    matchingNumGames += 1
                                    singleOddsMatchTuple = ((dkGameID, mlbGameID, bookmakerID),)
                                    allOddsMatchTuple += singleOddsMatchTuple
                    
                    # ~~ If game status not Final / In Progress / Over / Postponed
                    elif gameStatusCode not in ['F', 'I', 'O', 'D']:
                        print('[getFutureGames] Game status in function is unknown:')
                        
       if allOddsMatchTuple:
            try:
                # cur.executemany(insertQueryOdds, allOddsMatchTuple)
                conn.commit()
                print(f'Initialized {len(allOddsMatchTuple)} matches in odds table.')
            except (Exception, psycopg2.DatabaseError) as error:
                print(f'ERROR initializing matches in odds table:\n{error}')
                conn.rollback()

    except (Exception, psycopg2.DatabaseError) as error:
        if error.pgcode == '23505':  # type: ignore
            dupeGames += 1
            conn.rollback()
        else:
            print(f'ERROR in prepareFutureGame function:\n{error}')
            conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'[prepareFutureGame()]: Matched {matchingNumGames} IDs together. {dupeGames} dupe games found.')
            return"""

def getDKGameIDS():
    url = 'https://sportsbook-nash.draftkings.com/api/sportscontent/dkusco/v1/leagues/84240?format=json'
    slateDict, fromZone = {}, tz.gettz('UTC')
    with httpx.Client(http2=False) as client:
        response = client.get(url, headers=headers).json()

    gameGroups = response.get('events')
    # FOR EACH GAME (DK DATA)
    for game in gameGroups:
        gameDict, gameDate, awayTeamID, homeTeamID = {}, '', 0, 0
        if game.get('status') == 'NOT_STARTED':
            # GET INFO FROM DK ABOUT GAMES
            oddsID_DK, gameDate = int(game.get('id')), str(game.get('startEventDate'))
            gameDate = str(gameDate).replace('.0000000Z', '').replace('T', ' ')
            gameDate = dt.strptime(gameDate, '%Y-%m-%d %H:%M:%S')
            gameDate = gameDate.replace(tzinfo=fromZone)
    
            # GET NAME OF TEAM AND CALL FUNCTION TO GET MATCHING MLB TEAM ID
            gameParticipants = game.get('participants')
            for participant in gameParticipants:
                if participant.get('venueRole') == 'Away':
                    awayTeamID = convertNameToID(participant.get('metadata').get('shortName'))
                elif participant.get('venueRole') == 'Home':
                    homeTeamID = convertNameToID(participant.get('metadata').get('shortName'))
                    
            gameDict['A'], gameDict['H'], gameDict['D'] = awayTeamID, homeTeamID, gameDate
            slateDict[oddsID_DK] = gameDict 
        
    return slateDict

# -> Newly updated to work with DK API
def getFullGameOdds():
    fullGameLinesURL = 'https://sportsbook-nash.draftkings.com/api/sportscontent/dkusco/v1/leagues/84240?format=json'

    # Connect to server and create cursor
    conn = psycopg2.connect(**db_config)  # type: ignore
    cur = conn.cursor()
    
    oddsTuple, numGames = (), 0
    todayDate = dt.today().strftime('%Y-%m-%d')
    updateFullGameSQL = """
        UPDATE odds
        SET
            moneyline_away = %s,
            moneyline_home = %s,
            spread_away = %s,
            spread_away_odds = %s,
            spread_home = %s,
            spread_home_odds = %s,
            over_under = %s,
            over_odds = %s,
            under_odds = %s
        WHERE odds_id = %s;
    """

    try:
        with httpx.Client(http2=False) as client:
            response = client.get(fullGameLinesURL, headers=headers).json()
            gameEvents = response.get('events')
            gameMarkets = response.get('markets')
            gameSelections = response.get('selections')

    except AttributeError:
        print(f'No game lines available right now for {todayDate}')
        return

    # Iterate through all DK events that have not started
    listOfGameIDs = []
    for dkMarket in gameEvents:
        if dkMarket.get('status') == 'NOT_STARTED':
            listOfGameIDs.append(int(dkMarket.get('id')))

    # Iterate through markets for each odd_id found
    for odds_id in listOfGameIDs:
        awayML, homeML = None, None
        awayRL, homeRL, awayRLodds, homeRLodds = None, None, None, None
        totalNum, overOdds, underOdds = None, None, None

        gameSelectionIDs = []

        for dkMarket in gameMarkets:
            if odds_id == int(dkMarket.get('eventId')):
                gameSelectionIDs.append(dkMarket.get('id'))

        # ==> The following is for ML, Run Line, Totals
        for dkGameSelection in gameSelections:
            if dkGameSelection.get('marketId') in gameSelectionIDs:
                # ~~ Moneyline
                if dkGameSelection.get('marketId').split('_')[0] == '1':
                    if dkGameSelection.get('participants')[0].get('venueRole') == 'Away':
                        awayML = convertDecimaltoAmericanOdds(dkGameSelection.get('trueOdds'))
                    elif dkGameSelection.get('participants')[0].get('venueRole') == 'Home':
                        homeML = convertDecimaltoAmericanOdds(dkGameSelection.get('trueOdds'))
                    else:
                        print('Oh shit. Something went wrong for MONEYLINE!')

                # ~~ Run Line
                elif dkGameSelection.get('marketId').split('_')[0] == '2':
                    if dkGameSelection.get('participants')[0].get('venueRole') == 'Away':
                        awayRL = float(dkGameSelection.get('points'))
                        awayRLodds = convertDecimaltoAmericanOdds(dkGameSelection.get('trueOdds'))
                    elif dkGameSelection.get('participants')[0].get('venueRole') == 'Home':
                        homeRL = float(dkGameSelection.get('points'))
                        homeRLodds = convertDecimaltoAmericanOdds(dkGameSelection.get('trueOdds'))
                    else:
                        print('Oh shit. Something went wrong for RUN LINE!')

                # ~~ O/U (Totals)
                elif dkGameSelection.get('marketId').split('_')[0] == '3':
                    if dkGameSelection.get('outcomeType') == 'Over':
                        totalNum = float(dkGameSelection.get('points'))
                        overOdds = convertDecimaltoAmericanOdds(dkGameSelection.get('trueOdds'))
                    elif dkGameSelection.get('outcomeType') == 'Under':
                        totalNum = float(dkGameSelection.get('points'))
                        underOdds = convertDecimaltoAmericanOdds(dkGameSelection.get('trueOdds'))
                    else:
                        print('Oh shit. Something went wrong for TOTAL!')

        gameTuple = ((odds_id, awayML, homeML, awayRL, awayRLodds, homeRL, homeRLodds, totalNum, overOdds, underOdds),)
        oddsTuple += gameTuple
        numGames += 1

    try:
        update_tuples = [
            (
                item[1],     # moneyline_away
                item[2],     # moneyline_home
                item[3],     # spread_away
                item[4],     # spread_away_odds
                item[5],     # spread_home
                item[6],     # spread_home_odds
                item[7],     # over_under
                item[8],     # over_odds
                item[9],     # under_odds
                item[0],     # odds_id
            )
            for item in oddsTuple
        ]

        # Executing the SQL statement with the data
        execute_batch(cur, updateFullGameSQL, update_tuples)
        conn.commit()

    except (Exception, psycopg2.Error) as error:
        print(f'\nOops! Error adding in getGameOdds function:\n{error}')
        conn.rollback()
        
        # Fall back to row-by-row insert to identify the bad row
        for game in update_tuples:
            try:
                cur.execute(updateFullGameSQL, game)
            except psycopg2.Error as row_error:
                print("Error with row:", game)
                print("Exception:", row_error)
                conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'[getGameOdds]: Updated {numGames} full game odds in the odds table')

# -> Newly updated to work with DK API
def getF5GameOdds():
    url = 'https://sportsbook-nash.draftkings.com/api/sportscontent/dkusco/v1/leagues/84240/categories/1626/subcategories/15628?format=json'

    # Connect to server and create cursor
    conn = psycopg2.connect(**db_config)  # type: ignore
    cur = conn.cursor()
    f5OddsTuple, numF5Games = (), 0
    todayDate = dt.today().strftime('%Y-%m-%d')
    updateF5GameSQL = """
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
            f5_under_odds = %s,
            f5_tt_away_line = %s,
            f5_tt_away_over_odds = %s,
            f5_tt_away_under_odds = %s,
            f5_tt_home_line = %s,
            f5_tt_home_over_odds = %s,
            f5_tt_home_under_odds = %s
        WHERE odds_id = %s;
    """

    try:
        with httpx.Client(http2=False) as client:
            response = client.get(url, headers=headers).json()
            gameEvents = response.get('events')
            gameMarkets = response.get('markets')
            gameSelections = response.get('selections')

    except AttributeError:
        print(f'No game lines available right now for {todayDate}')
        return
    
    listOfGameIDs = []
    for game in gameEvents:
        if game.get('status') == 'NOT_STARTED':
            listOfGameIDs.append(int(game.get('id')))

    for odds_id in listOfGameIDs:
        awayF5ML, homeF5ML = None, None
        awayF5RL, awayF5RLodds, homeF5RL, homeF5RLodds = None, None, None, None
        totalF5Num, overF5odds, underF5odds = None, None, None
        awayF5ttLine, awayF5ttOver, awayF5ttUnder = None, None, None
        homeF5ttLine, homeF5ttOver, homeF5ttUnder = None, None, None

        for dkMarket in gameMarkets:
            # If odds_id matches eventId (from market)
            if odds_id == int(dkMarket.get('eventId')):
                dkSelectionID = dkMarket.get('id')
                # -> F5 Moneyline
                if dkMarket.get('marketType').get('id') == '1885':
                    for marketSelection in gameSelections:
                        if marketSelection.get('marketId') == dkSelectionID:
                            if marketSelection.get('outcomeType') == 'Away':
                                awayF5ML = convertDecimaltoAmericanOdds(marketSelection.get('trueOdds'))
                            elif marketSelection.get('outcomeType') == 'Home':
                                homeF5ML = convertDecimaltoAmericanOdds(marketSelection.get('trueOdds'))
                            else:
                                print('Oh shit. Something went wrong scraping F5 Moneylines!')

                # -> F5 Run Lines
                elif dkMarket.get('marketType').get('id') == '2_1790':
                    tempAwayDict, tempHomeDict = {}, {}
                    for marketSelection in gameSelections:
                        if marketSelection.get('marketId') == dkSelectionID:
                            if marketSelection.get('outcomeType') == 'Away':
                                if float(marketSelection.get('points')) not in [-1.5, 1.5]:
                                    tempAwayLine = round(float(marketSelection.get('points')), 1)
                                    tempAwayOdds = convertDecimaltoAmericanOdds(marketSelection.get('trueOdds'))
                                    tempAwayDict[tempAwayLine] = tempAwayOdds
                            elif marketSelection.get('outcomeType') == 'Home':
                                if float(marketSelection.get('points')) not in [-1.5, 1.5]:
                                    tempHomeLine = round(float(marketSelection.get('points')),1)
                                    tempHomeOdds = convertDecimaltoAmericanOdds(marketSelection.get('trueOdds'))
                                    tempHomeDict[tempHomeLine] = tempHomeOdds
                            else:
                                print('Oh shit. Something went wrong scraping F5 Run Lines!')

                    # Ensure that dict lengths are either equal or not zero
                    if (len(tempAwayDict) != len(tempHomeDict)) or (len(tempAwayDict) == 0 or len(tempHomeDict) == 0):
                        print(f'F5 Run Line (away / home) dict lengths do not match/are empty: {len(tempAwayDict)} {len(tempHomeDict)}')

                    (awayF5RL, awayF5RLodds), (homeF5RL, homeF5RLodds)= getClosestF5RunlineLine(tempAwayDict, tempHomeDict)

                # -> F5 Totals
                elif dkMarket.get('marketType').get('id') == '3_379':
                    tempOverDict, tempUnderDict = {}, {}
                    for marketSelection in gameSelections:
                        if marketSelection.get('marketId') == dkSelectionID:
                            if marketSelection.get('outcomeType') == 'Over':
                                tempOverLine = round(float(marketSelection.get('points')),1)
                                overF5odds = convertDecimaltoAmericanOdds(marketSelection.get('trueOdds'))
                                tempOverDict[tempOverLine] = overF5odds
                            elif marketSelection.get('outcomeType') == 'Under':
                                tempUnderLine = round(float(marketSelection.get('points')),1)
                                underF5odds = convertDecimaltoAmericanOdds(marketSelection.get('trueOdds'))
                                tempUnderDict[tempUnderLine] = underF5odds
                            else:
                                print('Oh shit. Something went wrong scraping F5 O/U!')

                    # Checks error edge cases
                    if (len(tempOverDict) != len(tempUnderDict)) or (len(tempOverDict) == 0 or len(tempUnderDict) == 0):
                        print(f'F5 Totals (O/U) dict lengths do not match/are empty: {len(tempAwayDict)} {len(tempHomeDict)}')

                    totalF5Num, overF5odds, underF5odds = getClosestF5TotalRunsLine(tempOverDict, tempUnderDict)

                # -> F5 Team Totals
                elif dkMarket.get('marketType').get('id') == '3_1906':
                    tempAwayDict, tempHomeDict = {}, {}
                    for marketSelection in gameSelections:
                        if marketSelection.get('marketId') == dkSelectionID:
                            if marketSelection.get('participants')[0].get('venueRole') == 'Away':
                                # awayF5ttLine, awayF5ttOver, awayF5ttUnder
                                if marketSelection.get('outcomeType') == 'Over':
                                    awayF5ttLine = round(float(marketSelection.get('points')),1)
                                    awayF5ttOver = convertDecimaltoAmericanOdds(marketSelection.get('trueOdds'))

                                elif marketSelection.get('outcomeType') == 'Under':
                                    awayF5ttUnder = convertDecimaltoAmericanOdds(marketSelection.get('trueOdds'))

                            elif marketSelection.get('participants')[0].get('venueRole') == 'Home':
                                if marketSelection.get('outcomeType') == 'Over':
                                    homeF5ttLine = round(float(marketSelection.get('points')),1)
                                    homeF5ttOver = convertDecimaltoAmericanOdds(marketSelection.get('trueOdds'))
                                elif marketSelection.get('outcomeType') == 'Under':
                                    homeF5ttUnder = convertDecimaltoAmericanOdds(marketSelection.get('trueOdds'))
                            else:
                                print('Oh shit. Something went wrong scraping F5 Team Totals!')


        f5GameTuple = ((odds_id, awayF5ML, homeF5ML, awayF5RL, awayF5RLodds, homeF5RL, homeF5RLodds, totalF5Num, overF5odds, underF5odds, awayF5ttLine, awayF5ttOver, awayF5ttUnder, homeF5ttLine, homeF5ttOver, homeF5ttUnder),)

        f5OddsTuple += f5GameTuple
        numF5Games += 1

    try:
        updateF5_tuple = [
            (
                item[1],    # f5_moneyline_away
                item[2],    # f5_moneyline_home
                item[3],    # f5_spread_away
                item[4],    # f5_spread_away_odds
                item[5],    # f5_spread_home
                item[6],    # f5_spread_home_odds
                item[7],    # f5_over_under
                item[8],    # f5_over_odds
                item[9],    # f5_under_odds
                item[10],   # f5_tt_away_line
                item[11],   # f5_tt_away_over_odds
                item[12],   # f5_tt_away_under_odds
                item[13],   # f5_tt_home_line
                item[14],   # f5_tt_home_over_odds
                item[15],   # f5_tt_home_under_odds
                item[0],    # odds_id
            )
            for item in f5OddsTuple
        ]

        execute_batch(cur, updateF5GameSQL, updateF5_tuple)
        conn.commit()

    except (Exception, psycopg2.Error) as error:
        print(f'\nOops! Error adding in getF5GameOdds function:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'[getF5GameOdds]: Updated {numF5Games} F5 game odds in the odds table.')

# -> Updated to work with new DK API
def getFullGameTeamTotals():
    fullGameTeamTotalURL = 'https://sportsbook-nash.draftkings.com/api/sportscontent/dkusco/v1/leagues/84240/categories/1674/subcategories/16209?format=json'

    # Connect to server and create cursor
    conn = psycopg2.connect(**db_config)  # type: ignore
    cur = conn.cursor()
    oddsTuple, numGames = (), 0
    todayDate = dt.today().strftime('%Y-%m-%d')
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
        with httpx.Client(http2=False) as client:
            response = client.get(fullGameTeamTotalURL, headers=headers).json()
            gameEvents = response.get('events')
            gameMarkets = response.get('markets')
            gameSelections = response.get('selections')

    except AttributeError:
        print(f'No full game team totals available for today: {todayDate}')
        return
    
    listOfGameIDs = []
    for game in gameEvents:
        if game.get('status') == 'NOT_STARTED':
            listOfGameIDs.append(int(game.get('id')))

    # Iterate through all upcoming games with DK IDs
    for odds_id in listOfGameIDs:
        awayTTline, awayTTover, awayTTunder = None, None, None
        homeTTline, homeTTover, homeTTunder = None, None, None

        gameSelectionIDs = []

        # Find the corresponding (DK market) [2] 'id' for odd_id
        for teamTotalMarket in gameMarkets:
            if odds_id == int(teamTotalMarket.get('eventId')):
                gameSelectionIDs.append(int(teamTotalMarket.get('id').split('_')[1]))

        # Iterate through all (DK market) ids in DK game selections
        for dkGameSelection in gameSelections:
            if int(dkGameSelection.get('marketId').split('_')[1]) in gameSelectionIDs:
                # ==> AWAY
                if dkGameSelection.get('participants')[0].get('venueRole') == 'Away':
                    # -> AWAY OVER
                    if dkGameSelection.get('outcomeType') == 'Over':
                        awayTTline = round(float(dkGameSelection.get('points')),1)
                        awayTTover = convertDecimaltoAmericanOdds(dkGameSelection.get('trueOdds'))
                    # -> AWAY UNDER
                    elif dkGameSelection.get('outcomeType') == 'Under':
                        awayTTunder = round(float(dkGameSelection.get('points')),1)
                # ==> HOME
                elif dkGameSelection.get('participants')[0].get('venueRole') == 'Home':
                    # -> HOME OVER
                    if dkGameSelection.get('outcomeType') == 'Over':
                        homeTTline = round(float(dkGameSelection.get('points')),1)
                        homeTTover = convertDecimaltoAmericanOdds(dkGameSelection.get('trueOdds'))
                    # -> HOME UNDER
                    elif dkGameSelection.get('outcomeType') == 'Under':
                        homeTTunder = round(float(dkGameSelection.get('points')),1)

                else:
                    print('Oh shit. Something went wrong for FULL GAME TEAM TOTALS')

        gameTuple = ((odds_id, awayTTline, awayTTover, awayTTunder, homeTTline, homeTTover, homeTTunder),)
        oddsTuple += gameTuple
        numGames += 1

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
            for item in oddsTuple
        ]

        # Executing the SQL statement with the data
        execute_batch(cur, updateTeamTotalSQL, update_tuples)
        conn.commit()

    except (Exception, psycopg2.Error) as error:
        print(f'\nOops! Error adding in getFullGameTeamTotals function:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'[getFullGameTeamTotals]: Updated {numGames} full game team total lines/odds in the odds table')


def updateLiveGameScores():
    url = 'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1?format=json'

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

    # Connect to PostgreSQL database and initialize cursor
    conn = psycopg2.connect(**db_config)  # type: ignore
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



def main():
    rightNow = dt.today()
    todayDate = rightNow.strftime('%Y-%m-%d')
    yesterdayDate = (rightNow - timedelta(days=1)).strftime('%Y-%m-%d')
    tomorrowDate = (rightNow + timedelta(days=1)).strftime('%Y-%m-%d')

    # timezone = pytz.timezone('America/Denver')
    # aware1 = timezone.localize(rightNow)
    # print('Time behind UTC by:', -aware1.utcoffset())

    # listGameLinks = getPastGamesData('2025-05-06', '2025-05-06')


    # listGameLinks = getPastGamesData(yesterdayDate, todayDate)
    # listGameLinks = getPastGamesData(todayDate, tomorrowDate)
    listGameLinks = getPastGamesData(yesterdayDate, tomorrowDate)
    # getGameBoxScore(listGameLinks)

    prepareFutureOdds()
    getFullGameOdds()
    getF5GameOdds()
    getFullGameTeamTotals()

if __name__ == '__main__':
    main()
else:
    print('OOPSIE SOMETHING BAD HAPPENED!')

