# import json
import pprint as pp
from datetime import datetime as dt
import requests as rq
import httpx
# USED FOR INSERTING INTO POSTGRES DATABASE
import psycopg2
from psycopg2 import Error
from psycopg2.extras import execute_values, execute_batch
from psycopg2.extensions import AsIs
# USED FOR CONVERTING TIME FROM UTC -> LOCAL
from datetime import timedelta, timezone
from dateutil import tz
from decimal import Decimal
from simple_term_menu import TerminalMenu
import time

headers = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4.1 Safari/605.1.15'
}


# FUNCTION: HELPER FUNCTION THAT CONVERTS A TEAM NAME TO TEAM ID
def convertNameToID(teamName):
    conversionDict = {"ARI": 109, "ATL": 144, "BAL": 110, "BOS": 111, "CHC": 112, "CWS": 145, "CIN": 113, "CLE": 114, "COL": 115, "DET": 116, "MIA": 146, "HOU": 117, "KC": 118, "LAA": 108, "LAD": 119, "MIL": 158, "MIN": 142, "NYM": 121, "NYY": 147, "OAK": 133, "PHI": 143, "PIT": 134, "SD": 135, "SEA": 136, "SFG": 137, "STL": 138, "TB": 139, "TEX": 140, "TOR": 141, "WAS": 120}

    for k, v in conversionDict.items():
        if k == teamName:
            return v
    else:
        print(f'Team id not found for {teamName}!')
        return 69


# [BARELY STARTED] GET ALL TEAM STATS FROM A GIVEN GAME
def getSingleGameTeamStats(gameURLAPI):
    """Summary:
    HELPER FUNCTION THAT RETRIEVES A SINGULAR GAME'S TEAM DATA (WILL EVENTUALLY WILL ADD TO DATABASE)
    Args:
        gameURLAPI (STRING): STRING THAT IS USED TO CALL THE MLB'S API DATA
        theGameID (INT): A UNIQUE ID GIVEN TO ANY GAME USED TO CALL MLB'S API DATA
    """

    baseURL = 'https://statsapi.mlb.com'
    useThisURL = baseURL+gameURLAPI

    response = rq.request("GET", useThisURL).json()
    awayTeamData = response.get('liveData').get('boxscore').get('teams').get('away').get('teamStats')
    homeTeamData = response.get('liveData').get('boxscore').get('teams').get('home').get('teamStats')

    awayBattingStats, homeBattingStats = awayTeamData.get('batting'), homeTeamData.get('batting')
    awayPitchingStats, homePitchingStats = awayTeamData.get('pitching'), homeTeamData.get('pitching')

    print('AWAY BATTING:')
    awayBattingKeys = ",".join(awayBattingStats.keys())
    awayPitchingKeys = ",".join(awayPitchingStats.keys())

    pp.pprint(awayPitchingKeys)

    print('\nHOME BATTING:')
    homeBattingKeys = ",".join(homeBattingStats.keys())
    homePitchingKeys = ",".join(homePitchingStats.keys())
    # pp.pprint(homeBattingKeys)


# [PARTIALLY DONE] GET ALL STATS FOR ALL PLAYERS WHO PLAYED IN A GIVEN GAME
def getSingleGamePlayerStats(gameURLAPI, theGameID, awayTeamName, homeTeamName):
    """Summary:
    HELPER FUNCTION THAT RETRIEVES A SINGULAR GAME'S PLAYER DATA (WILL EVENTUALLY WILL ADD TO DATABASE)
    Args:
        gameURLAPI (STRING): STRING THAT IS USED TO CALL THE MLB'S API DATA
        theGameID (INT): A UNIQUE ID GIVEN TO ANY GAME USED TO CALL MLB'S API DATA
    """
    baseURL = 'https://statsapi.mlb.com'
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


#! NOT USED RIGHT NOW
def getAllPlayersInfo(gameURLAPI):
    baseURL = 'https://statsapi.mlb.com'
    useThisURL = baseURL + gameURLAPI

    response = rq.request("GET", useThisURL).json()
    daPlayers = response.get('gameData').get('players')

    playerID, playerFN, playerLN, playerDOB, playerHeight, playerWeight, playerPOS, playerBatHand, playerThrowHand = '', '', '', '', '', '', '', '', ''
    playerCounter = 0
    # ITERATE THROUGH ALL OF THE PLAYERS IN A GIVEN GAME
    for k, v in daPlayers.items():
        playerCounter += 1
        # ITERATE THROUGH A SPECIFIC PLAYER
        for v1, v2 in v.items():
            # GET GIVEN PLAYER ID NUMBER (ASSIGNED BY MLB)
            if v1 == 'id':
                playerID = v2
            # GET GIVEN PLAYER FIRST NAME
            elif v1 == 'firstName':
                playerFN = v2
            # GET GIVEN PLAYER LAST NAME
            elif v1 == 'lastName':
                playerLN = v2
            # GET GIVEN PLAYER BIRTH DATE
            elif v1 == 'birthDate':
                tempPlayerDOB = v2
                playerDOB = dt.strptime(tempPlayerDOB, "%Y-%m-%d")
                playerDOB = playerDOB.date()
            # GET GIVEN PLAYER HEIGHT
            elif v1 == 'height':
                playerHeight = v2
                feet, inch = playerHeight.split(' ')
                feet = feet.replace('\'', '')
                inch = inch.replace('"', '')
                playerHeight = (int(feet) * 12) + int(inch)
            # GET GIVEN PLAYER WEIGHT (IN LBS)
            elif v1 == 'weight':
                playerWeight = v2
            # GET GIVEN PLAYER PRIMARY POSITION
            elif v1 == 'primaryPosition':
                for a1, a2 in v2.items():
                    if a1 == 'code':
                        playerPOS = a2
            # GET GIVEN PLAYER BATTING SIDE
            elif v1 == 'batSide':
                for a1, a2 in v2.items():
                    if a1 == 'code':
                        playerBatHand = a2
            # GET GIVEN PLAYER THROWING HAND
            elif v1 == 'pitchHand':
                for a1, a2 in v2.items():
                    if a1 == 'code':
                        playerThrowHand = a2

    conn = psycopg2.connect(host="localhost", database="mlb", user="postgres", password="tito")
    # CREATE A CURSOR
    cur = conn.cursor()
    sql = """
        INSERT INTO players (player_id, team_id,
                            first_name, last_name,
                            bat_hand, throw_hand,
                            birth_date)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT DO NOTHING
        """

    # Executing the SQL statement with the data
    cur.executemany(sql, )
    conn.commit()

    # Closing the cursor and connection
    cur.close()
    conn.close()

    # print(int(playerID),playerPOS,str(playerFN),str(playerLN),playerDOB,int(playerHeight),int(playerWeight),str(playerBatHand),str(playerThrowHand))


# HELPER FUNCTION: RETURNS VARIOUS THINGS ABOUT A GIVEN GAME
def getGameInfo(gameURLAPI):
    useThisURL = 'https://statsapi.mlb.com' + gameURLAPI

    response = rq.request("GET", useThisURL).json()

    is_doubleheader = response.get('gameData').get('game').get('doubleHeader')
    if is_doubleheader == "N":
        is_doubleheader = False
    else:
        is_doubleheader = True
    attendance = response.get('gameData').get('gameInfo').get('attendance')
    weatherConditions = response.get('gameData').get('weather').get('condition')
    weatherTemperature = response.get('gameData').get('weather').get('temp')
    weatherTemperature = int(weatherTemperature)
    return attendance, is_doubleheader, weatherConditions, weatherTemperature


# FUNCTION: GETS BOX SCORE DATA FOR A GIVEN GAME, INSERTS INTO 'box_score' TABLE
def getGameBoxScore(gameURLAPI):
    """
    FUNCTION: Get box score information for a given game and insert into database
    """
    useThisURL = 'https://statsapi.mlb.com' + gameURLAPI
    response = rq.request("GET", useThisURL).json()
    tempGameID = response.get('gameData').get('game').get('pk')
    gameID = int(tempGameID)
    boxScores = response.get('liveData').get('linescore').get('innings')
    bsTuple = ()
    for thing in boxScores:
        innNum, awayScore, awayHits, awayErrors, awayLOB, homeScore, homeHits, homeErrors, homeLOB = 0, 0, 0, 0, 0, 0, 0, 0, 0
        for k, v in thing.items():
            if k == 'away':
                awayScore = v.get('runs')
                awayHits = v.get('hits')
                awayErrors = v.get('errors')
                awayLOB = v.get('leftOnBase')
            elif k == 'home':
                homeScore = v.get('runs')
                homeHits = v.get('hits')
                homeErrors = v.get('errors')
                homeLOB = v.get('leftOnBase')
            elif k == 'num':
                innNum = v

        tempTuple = (gameID, innNum, awayScore, awayHits, awayErrors, awayLOB, homeScore, homeHits, homeErrors, homeLOB),
        bsTuple += tempTuple

    conn = psycopg2.connect(host="localhost", dbname="mlb", user="postgres", password="tito")
    # CREATE A CURSOR
    cur = conn.cursor()
    sql = """
        INSERT INTO box_scores (game_id, inning_number, home_team_runs,
                                away_team_runs, home_team_hits, away_team_hits, home_team_errors,
                                away_team_errors, home_left_on_base, away_left_on_base)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (game_id, inning_number) DO NOTHING
        """

    try:
        # Executing the SQL statement with the data
        cur.executemany(sql, bsTuple)
        conn.commit()

    except (Exception, psycopg2.DatabaseError) as error:
        print(f'ERROR IN GET FUTURE GAMES FUNCTION:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()


#! NOT USED RIGHT NOW
# def testGetGameOdds(dkGameID, mlbGameID):
#     url = 'https://sportsbook-us-co.draftkings.com//sites/US-CO-SB/api/v5/eventgroups/84240?format=json'
#     nonStd = 0

#     response1 = rq.request("GET", url).json()
#     eventGroupings = response1.get('eventGroup').get('offerCategories')
#     for event in eventGroupings:
#         group = str(event.get('name'))
#         if group == "Game Lines":
#             subGroup = event.get('offerSubcategoryDescriptors')
#             for subEvent in subGroup:
#                 games = str(subEvent.get('name'))
#                 if games == "Game":
#                     # GET ARRAY CONTAINING 3 DICTIONARIES (RUN LINE, TOTAL, MONEYLINE) AND LOOP THROUGH EACH ONE
#                     subGames = subEvent.get('offerSubcategory').get('offers')
#                     for lines in subGames:
#                         dkID = lines[0].get('eventId')
#                         if int(dkID) == dkGameID:
#                             awayML, homeML, awayRL, homeRL, awayRLodds, homeRLodds, totalNum, overOdds, underOdds = '', '', '', '', '', '', '', '', ''
#                             awayName, homeName = '', ''

#                             # LOOPS THROUGH EACH LISTED GAME'S SUB-ATTRIBUTES (RUNLINES, MONEYLINES, TOTALS)
#                             for gameLines in lines:
#                                 subLines = gameLines.get('outcomes')
#                                 betType = int(gameLines.get('betOfferTypeId'))

#                                 # RUN LINES [1]
#                                 if betType == 1:
#                                     # SEPARATE THE DATA BY AWAY AND HOME
#                                     for i, thing in enumerate(subLines):
#                                         # AWAY RUNLINE DATA
#                                         if i == 0:
#                                             for k, v in thing.items():
#                                                 if k == 'line':
#                                                     awayRL = v
#                                                     awayRL = Decimal(awayRL)
#                                                 elif k == 'oddsAmerican':
#                                                     awayRLodds = int(v)
#                                                 elif k == 'label':
#                                                     awayName = v

#                                         # HOME RUNLINE DATA
#                                         else:
#                                             for k, v in thing.items():
#                                                 if k == 'line':
#                                                     homeRL = v
#                                                     homeRL = Decimal(homeRL)
#                                                 elif k == 'oddsAmerican':
#                                                     homeRLodds = int(v)
#                                                 elif k == 'label':
#                                                     homeName = v

#                                 # OVER/UNDER [6]
#                                 elif betType == 6:
#                                     # SEPARATE THE DATA BY OVER AND UNDER
#                                     for i, thing in enumerate(subLines):
#                                         # FIRST ITERATION -- OVER DATA
#                                         if i == 0:
#                                             for k, v in thing.items():
#                                                 if k == 'line':
#                                                     totalNum = v
#                                                     totalNum = Decimal(
#                                                         totalNum)
#                                                 elif k == 'oddsAmerican':
#                                                     overOdds = int(v)

#                                         # SECOND ITERATION -- UNDER DATA
#                                         else:
#                                             for k, v in thing.items():
#                                                 if k == 'line':
#                                                     if totalNum != v:
#                                                         print(
#                                                             'BIG PROBLEM, FULL GAME TOTALS DO NOT MATCH')
#                                                 elif k == 'oddsAmerican':
#                                                     underOdds = int(v)

#                                 # MONEYLINE [2]
#                                 elif betType == 2:
#                                     # SEPARATE THE DATA BY AWAY AND HOME
#                                     for i, thing in enumerate(subLines):
#                                         # AWAY MONEYLINE DATA
#                                         if i == 0:
#                                             for k, v in thing.items():
#                                                 if k == 'oddsAmerican':
#                                                     awayML = int(v)
#                                         # HOME MONEYLINE DATA
#                                         else:
#                                             for k, v in thing.items():
#                                                 if k == 'oddsAmerican':
#                                                     homeML = int(v)

#                                 # SOME OTHER TYPE OF BETTING MARKET (NOT GOOD)
#                                 elif betType == 'None':
#                                     nonStd += 1
#                                 # FAILSAFE
#                                 else:
#                                     print(
#                                         'wtf happened here in getGameOdds function!')

#                             # print(f'GAME IDS (DK - MLB): ({dkGameID} - {mlbGameID}) - {awayName} vs {homeName}')
#                             # print(type(awayRL),type(awayRLodds),type(awayML))
#                             # print(type(homeRL),type(homeRLodds),type(homeML))
#                             # print(f'TOTAL: o{totalNum} @ {overOdds} // u{totalNum} @ {underOdds}')

#                             anotherShit = (dkGameID, mlbGameID, awayML, homeML, awayRL,
#                                            homeRL, awayRLodds, homeRLodds, totalNum, overOdds, underOdds)

#                             test_query = "INSERT INTO odds (odds_id, game_id, away_ml_odds, home_ml_odds, away_runline, home_runline, away_runline_odds, home_runline_odds, point_total, over_total_odds, under_total_odds) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (odds_id) DO UPDATE SET game_id = EXCLUDED.game_id,away_ml_odds = EXCLUDED.away_ml_odds,home_ml_odds = EXCLUDED.home_ml_odds,away_runline = EXCLUDED.away_runline,home_runline = EXCLUDED.home_runline,away_runline_odds = EXCLUDED.away_runline_odds,home_runline_odds = EXCLUDED.home_runline_odds,point_total = EXCLUDED.point_total,over_total_odds = EXCLUDED.over_total_odds,under_total_odds = EXCLUDED.under_total_odds"

#                             # CONNECT TO THE POSTGRESQL SERVER
#                             conn = psycopg2.connect(host="localhost", dbname="mlb", user="postgres", password="tito")
#                             # CREATE A CURSOR
#                             cur = conn.cursor()

#                             try:
#                                 cur.execute(test_query, anotherShit)
#                                 conn.commit()

#                             # IF UNKNOWN ERROR OCCURS, PRINT RESULTING ERROR
#                             except (Exception, psycopg2.DatabaseError) as error:
#                                 print(f'ERROR IN GET TEST getGameOdds FUNCTION [full game lines]:\n{error}')
#                                 conn.rollback()
#                             finally:
#                                 if conn is not None:
#                                     cur.close()
#                                     conn.close()

#     url2 = 'https://sportsbook-us-co.draftkings.com//sites/US-CO-SB/api/v5/eventgroups/84240/categories/724/subcategories/6821?format=json'
#     response2 = rq.request("GET", url2).json()
#     tt_eventGroupings = response2.get('eventGroup').get('offerCategories')

#     """
#     for event in tt_eventGroupings:
#         group = str(event.get('name'))
#         if group == "Game Props":
#             subGroup = event.get('offerSubcategoryDescriptors')
#             for subEvent in subGroup:
#                 games = str(subEvent.get('name'))
#                 if games == "Team Total Runs":
#                     # GET ARRAY CONTAINING 3 DICTIONARIES (RUN LINE, TOTAL, MONEYLINE) AND LOOP THROUGH EACH ONE
#                     subLines = subEvent.get('offerSubcategory').get('offers')
#                     for lines in subLines:
#                         counter=0
#                         away_tt_line, away_tt_over_odds, away_tt_under_odds = 0,0,0
#                         home_tt_line, home_tt_over_odds, home_tt_under_odds = 0,0,0
#                         # AN ARRAY CONTAINING 2 DICTIONARIES (OVER || UNDER)
#                         for gameLines in lines:
#                             dkID = int(gameLines.get('eventId'))
#                             if dkID == dkGameID:
#                                 tt_line, tt_over_odds, tt_under_odds = '','',''
#                                 subLines = gameLines.get('outcomes')
#                                 # SPLIT UP THE DICTIONARIES BETWEEN OVER AND UNDERS
#                                 for i, thing in enumerate(subLines):

#                                     # FIRST ITERATION -- OVERS
#                                     if i==0:
#                                         for k,v in thing.items():
#                                             if k == 'line':
#                                                 tt_line = v
#                                             elif k == 'oddsAmerican':
#                                                 tt_over_odds = v

#                                     # SECOND ITERATION -- UNDERS
#                                     else:
#                                         for k,v in thing.items():
#                                             if k == 'line':
#                                                 if tt_line != v:
#                                                     print(
#                                                         'BIG PROBLEM! TEAM TOTAL LINE NOT THE SAME')
#                                             elif k == 'oddsAmerican':
#                                                 tt_under_odds = v

#                     # CHECKS TO SEE IF DATA IS FOR AWAY OR HOME TEAM, THEN UPDATES DATABASE ACCORDINGLY
#                     if counter % 2 == 0:
#                         away_tt_line, away_tt_over_odds, away_tt_under_odds = tt_line, tt_over_odds, tt_under_odds
#                     else:
#                         home_tt_line, home_tt_over_odds, home_tt_under_odds = tt_line, tt_over_odds, tt_under_odds
#                     counter+=1

#             print(
#                 f'AWAY TEAM TOTAL: o{away_tt_line} @ {away_tt_over_odds} // u{away_tt_line} @ {away_tt_under_odds}')
#             print(
#                 f'HOME TEAM TOTAL: o{home_tt_line} @ {home_tt_over_odds} // u{home_tt_line} @ {home_tt_under_odds}')
#     """


# FUNCTION: FINDS FULL GAME ML, RUN LINE, AND TOTALS. INSERTS INTO odds TABLE
def getGameOdds(gameDict):
    """ Summary: 
    FUNCTION THAT CALLS DK (PUBLIC) API ENDPOINT TO GET FULL GAME RUNLINE, MONEYLINE AND TOTAL
    """
    url = "https://sportsbook-nash-usco.draftkings.com/sites/US-CO-SB/api/v5/eventgroups/84240?format=json"

    with httpx.Client(http2=False) as client:
        response = client.get(url, headers=headers).json()

    oddsTuple = ()
    numGames, liveGames, nonStd = 0, 0, 0

    # FUNCTION: GETS GAME IDS THAT ARE NOT LIVE
    nonLiveGames = list(gameDict.keys())

    #! GETS FULL GAME MONEYLINE, RUN LINE AND TOTAL ODDS
    eventGroupings = response.get('eventGroup').get('offerCategories')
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
                        dkID = lines[0].get('eventId')
                        dkID = int(dkID)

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
                                print(f'DK GAME ID: {dkID} - {awayName} vs {homeName}\n{awayName}: {awayRL} @ {awayRLodds} || o{totalNum} @ {overOdds} || ML @ {awayML}\n{homeName}: {homeRL} @ {homeRLodds} || u{totalNum} @ {underOdds} || ML @ {homeML}\n')
                                numGames += 1
                                tempTuple = (dkID, homeML, awayML, homeRL, homeRLodds, awayRL, awayRLodds, totalNum, overOdds, underOdds),
                                oddsTuple += tempTuple

                        # -- IF CURRENT GAME IS LIVE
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
                                print(f'---- GAME CURRENTLY LIVE ----\nDK GAME ID: {dkID} - {awayName} vs {homeName}\n{awayName}: {awayRL} @ {awayRLodds} || o{totalNum} @ {overOdds} || ML @ {awayML}\n{homeName}: {homeRL} @ {homeRLodds} || u{totalNum} @ {underOdds} || ML @ {homeML}\n')
                                liveGames += 1

                        # -- FAILSAFE IN CASE OF SOMETHING WENT WRONG
                        else:
                            print('SOS SOS SOS')

    totGames = numGames + liveGames

    # CONNECT TO THE POSTGRESQL SERVER
    conn = psycopg2.connect(host="localhost", dbname="mlb", user="postgres", password="tito")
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
                item[0],  # odds_id (moved to the end)
            )
            for item in oddsTuple
        ]

        # Executing the SQL statement with the data
        execute_batch(cur, udpateManySQL, update_tuples)
        conn.commit()

    except (Exception, psycopg2.Error) as error:
        print(f'ERROR IN getGameOdds FUNCTION:\n{error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'\nLive Games on DK: {liveGames} | Future Games on DK: {numGames} | Total Games on DK: {totGames}\nUpdated odds database with {numGames} games (full game lines) in getGameOdds function\n')


# * NOT USED CURRENTLY
def get_F5_odds():
    """ Summary: 
    FUNCTION THAT SCRAPES AND UPDATES THE DATABASE WITH F5 TEAM TOTALS (OVER/UNDERS)
    """
    url = 'https://sportsbook-us-co.draftkings.com//sites/US-CO-SB/api/v5/eventgroups/84240/categories/729/subcategories/6459?format=json'
    nonStd = 0
    response1 = rq.request("GET", url).json()
    f5_event_groupings = response1.get('eventGroup').get('offerCategories')

    # LOOP FOR F5 RUN LINES, TOTALS AND MONEYLINES
    for event in f5_event_groupings:
        group = str(event.get('name'))
        if group == "Innings":
            subGroup = event.get('offerSubcategoryDescriptors')
            for subEvent in subGroup:
                games = str(subEvent.get('name'))
                if games == "1st 5 Innings":
                    subGames = subEvent.get('offerSubcategory').get('offers')
                    # NUMEROUS NESTED ARRAY WITH ALL MLB GAMES IN THE DAY
                    for lines in subGames:
                        # AN ARRAY CONTAINING 3 DICTIONARY ELEMENTS EACH (RUN LINE || O/U || MONEYLINE)
                        for gameLines in lines:
                            someID = str(gameLines.get('eventId'))

                            if str(gameLines.get('isOpen')) == 'true':
                                print(
                                    f'GAME ID: {someID} IS CURRENTLY LIVE! [F5 LINES]')
                                continue

                            subLines = gameLines.get('outcomes')
                            betType = str(gameLines.get('label'))

                            awayf5RLline, awayf5RLodds, awayf5ML = '', '', ''
                            homef5RLline, homef5RLodds, homef5ML = '', '', ''
                            f5totalline, f5overodds, f5underodds = '', '', ''

                            # CONNECT TO THE POSTGRESQL SERVER
                            conn = psycopg2.connect(host="localhost", dbname="mlb", user="postgres", password="tito")
                            # CREATE A CURSOR
                            cur = conn.cursor()

                            try:
                                #
                                if betType == 'Run Line 1st 5 Innings':
                                    for i, thing in enumerate(subLines):
                                        if i == 0:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    awayf5RLline = v
                                                elif k == 'oddsAmerican':
                                                    awayf5RLodds = v
                                        else:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    homef5RLline = v
                                                elif k == 'oddsAmerican':
                                                    homef5RLodds = v
                                    # ADD TO DATABASE
                                    cur.execute("""
                                        UPDATE game_odds
                                        SET away_f5_runline = (%s),
                                            away_f5_runline_odds = (%s),
                                            home_f5_runline = (%s),
                                            home_f5_runline_odds = (%s)
                                        WHERE game_id = (%s)
                                        """, (awayf5RLline, awayf5RLodds, homef5RLline, homef5RLodds, someID,))
                                    conn.commit()

                                elif betType == 'Total 1st 5 Innings':
                                    # SEPARATE THE DATA BY OVER AND UNDER
                                    for i, thing in enumerate(subLines):
                                        # FIRST ITERATION -- OVER DATA
                                        if i == 0:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    f5totalline = v
                                                elif k == 'oddsAmerican':
                                                    f5overodds = v
                                        # SECOND ITERATION -- UNDER DATA
                                        else:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    if f5totalline != v:
                                                        print(
                                                            'BIG PROBLEM, F5 GAME TOTALS DO NOT MATCH')
                                                elif k == 'oddsAmerican':
                                                    f5underodds = v
                                    # ADD TO DATABASE
                                    cur.execute("""
                                        UPDATE game_odds
                                        SET f5_point_total = (%s),
                                            f5_over_odds = (%s),
                                            f5_under_odds = (%s)
                                        WHERE game_id = (%s)
                                        """, (f5totalline, f5overodds, f5underodds, someID,))
                                    conn.commit()

                                elif betType == 'Moneyline 1st 5 Innings':
                                    # SEPARATE THE DATA BY AWAY AND HOME
                                    for i, thing in enumerate(subLines):
                                        # AWAY MONEYLINE DATA
                                        if i == 0:
                                            for k, v in thing.items():
                                                if k == 'oddsAmerican':
                                                    awayf5ML = v
                                        # HOME MONEYLINE DATA
                                        else:
                                            for k, v in thing.items():
                                                if k == 'oddsAmerican':
                                                    homef5ML = v
                                    # ADD TO DATABASE
                                    cur.execute("""
                                        UPDATE game_odds
                                        SET away_f5_odds = (%s),
                                            home_f5_odds = (%s)
                                        WHERE game_id = (%s)
                                        """, (awayf5ML, homef5ML, someID,))
                                    conn.commit()

                                elif betType != 'None':
                                    nonStd += 1

                            # IF UNKNOWN ERROR OCCURS, PRINT RESULTING ERROR
                            except (Exception, psycopg2.DatabaseError) as error:
                                print(
                                    f'IN F5 ODDS FUNC THE FUCKING ERROR IS: {error}')
                            # WHEN FINISHED, CLOSE PSQL CONNECTION AND RETURN DICT CONTAINING TOMORROWS GAMES DATA
                            finally:
                                if conn is not None:
                                    conn.close()

                            # USE THE FOLLOWING BLOCK OF CODE TO PRINT
                            # if betType == 'Run Line 1st 5 Innings':
                            #     for i, thing in enumerate(subLines):
                            #         if i == 0:
                            #             for k,v in thing.items():
                            #                 if k == 'line':
                            #                     awayf5RLline = v
                            #                 elif k == 'oddsAmerican':
                            #                     awayf5RLodds = v
                            #         else:
                            #             for k,v in thing.items():
                            #                 if k == 'line':
                            #                     homef5RLline = v
                            #                 elif k == 'oddsAmerican':
                            #                     homef5RLodds = v
                            #     print(f'Away RL: {awayf5RLline} @ {awayf5RLodds}\nHome RL: {homef5RLline} @ {homef5RLodds}')

                            # elif betType == 'Total 1st 5 Innings':
                            #     # SEPARATE THE DATA BY OVER AND UNDER
                            #     for i, thing in enumerate(subLines):
                            #         # FIRST ITERATION -- OVER DATA
                            #         if i == 0:
                            #             for k,v in thing.items():
                            #                 if k == 'line':
                            #                     f5totalline = v
                            #                 elif k == 'oddsAmerican':
                            #                     f5overodds = v
                            #         # SECOND ITERATION -- UNDER DATA
                            #         else:
                            #             for k,v in thing.items():
                            #                 if k == 'line':
                            #                     if f5totalline != v:
                            #                         print('BIG PROBLEM, F5 GAME TOTALS DO NOT MATCH')
                            #                 elif k == 'oddsAmerican':
                            #                     f5underodds = v
                            #     print(f'F5 TOTAL AT: {f5totalline}\nOver @ {f5overodds} | Under @ {f5underodds}')

                            # elif betType == 'Moneyline 1st 5 Innings':
                            #     # SEPARATE THE DATA BY AWAY AND HOME
                            #     for i, thing in enumerate(subLines):
                            #         # AWAY MONEYLINE DATA
                            #         if i == 0:
                            #             for k,v in thing.items():
                            #                 if k == 'oddsAmerican':
                            #                     awayf5ML = v
                            #         # HOME MONEYLINE DATA
                            #         else:
                            #             for k,v in thing.items():
                            #                 if k == 'oddsAmerican':
                            #                     homef5ML = v
                            #     print(f'Away F5 ML @ {awayf5ML}\nHome F5 ML @ {homef5ML}')

                            # elif betType != 'None':
                            #     nonStd+=1


# * NOT USED CURRENTLY
def get_F5_tt_lines():
    # USED FOR F5 TEAM TOTAL LINES
    url = 'https://sportsbook-us-co.draftkings.com//sites/US-CO-SB/api/v5/eventgroups/84240/categories/729/subcategories/12859?format=json'
    response2 = rq.request("GET", url).json()
    f5_tt_event_groupings = response2.get('eventGroup').get('offerCategories')

    # FOR F5 TEAM TOTALS
    for event in f5_tt_event_groupings:
        group = str(event.get('name'))
        if group == "Innings":
            subGroup = event.get('offerSubcategoryDescriptors')
            for subEvent in subGroup:
                games = str(subEvent.get('name'))
                if games == "Team Total Runs - 1st X Innings":
                    subGames = subEvent.get('offerSubcategory').get('offers')
                    # NUMEROUS NESTED ARRAY WITH ALL MLB GAMES IN THE DAY
                    for lines in subGames:
                        counter = 0
                        # AN ARRAY CONTAINING 2 DICTIONARIES (OVER || UNDER)
                        for gameLines in lines:
                            F5ttLine, F5ttOverOdds, F5ttUnderOdds = '', '', ''
                            someID = str(gameLines.get('eventId'))

                            if str(gameLines.get('isOpen')) == 'true':
                                print(
                                    f'GAME ID: {someID} IS CURRENTLY LIVE! [F5 TEAM TOTAL]')

                            subLines = gameLines.get('outcomes')

                            # CONNECT TO THE POSTGRESQL SERVER
                            conn = psycopg2.connect(host="localhost", dbname="mlb", user="postgres", password="tito")
                            # CREATE A CURSOR
                            cur = conn.cursor()

                            try:
                                # SPLIT UP THE DICTIONARIES BETWEEN OVER AND UNDERS
                                for i, thing in enumerate(subLines):
                                    # FIRST ITERATION -- OVERS
                                    if i == 0:
                                        for k, v in thing.items():
                                            if k == 'line':
                                                F5ttLine = v
                                            elif k == 'oddsAmerican':
                                                F5ttOverOdds = v
                                    # SECOND ITERATION -- UNDERS
                                    else:
                                        for k, v in thing.items():
                                            if k == 'line':
                                                if F5ttLine != v:
                                                    print(
                                                        'BIG PROBLEM! F5 TEAM TOTAL LINE NOT THE SAME')
                                            elif k == 'oddsAmerican':
                                                F5ttUnderOdds = v

                                # IF ODD ITERATIONS, UPDATE DATABASE FOR AWAY DATA
                                if counter % 2 == 0:
                                    cur.execute("""
                                        UPDATE game_odds
                                        SET away_f5_tt_total = (%s),
                                            away_f5_tt_under_odds = (%s),
                                            away_f5_tt_over_odds = (%s)
                                        WHERE game_id = (%s)
                                        """, (F5ttLine, F5ttUnderOdds, F5ttOverOdds, someID,))
                                    conn.commit()

                                # IF EVEN ITERATIONS, UPDATE DATABASE FOR HOME DATA
                                else:
                                    cur.execute("""
                                        UPDATE game_odds
                                        SET home_f5_tt_total = (%s),
                                            home_f5_tt_under_odds = (%s),
                                            home_f5_tt_over_odds = (%s)
                                        WHERE game_id = (%s)
                                        """, (F5ttLine, F5ttUnderOdds, F5ttOverOdds, someID,))
                                    conn.commit()
                                # INCREMENT THE COUNTER FOR PROPER LOOPING
                                counter += 1

                            # IF UNKNOWN ERROR OCCURS, PRINT RESULTING ERROR
                            except (Exception, psycopg2.DatabaseError) as error:
                                print(
                                    f'IN F5 TT FUNCTION THE FUCKING ERROR IS: {error}')
                            # WHEN FINISHED, CLOSE PSQL CONNECTION AND RETURN DICT CONTAINING TOMORROWS GAMES DATA
                            finally:
                                if conn is not None:
                                    conn.close()

                            # USE THE FOLLOWING BLOCK OF CODE TO PRINT
                            # SPLIT UP THE DICTIONARIES BETWEEN OVER AND UNDERS
                            # for i, thing in enumerate(subLines):
                            #     # FIRST ITERATION -- OVERS
                            #     if i==0:
                            #         for k,v in thing.items():
                            #             if k == 'line':
                            #                 F5ttLine = v
                            #             elif k == 'oddsAmerican':
                            #                 F5ttOverOdds = v
                            #     # SECOND ITERATION -- UNDERS
                            #     else:
                            #         for k,v in thing.items():
                            #             if k == 'line':
                            #                 if F5ttLine != v:
                            #                     print('BIG PROBLEM! F5 TEAM TOTAL LINE NOT THE SAME')
                            #             elif k == 'oddsAmerican':
                            #                 F5ttUnderOdds = v

                            # # IF ODD ITERATIONS, UPDATE DATABASE FOR AWAY DATA
                            # if counter % 2 == 0:
                            #     print(f'Away Team Total: {F5ttLine}\nOver @ {F5ttOverOdds} | Under @ {F5ttUnderOdds}')

                            # # IF EVEN ITERATIONS, UPDATE DATABASE FOR HOME DATA
                            # else:
                            #     print(f'Home Team Total: {F5ttLine}\nOver @ {F5ttOverOdds} | Under @ {F5ttUnderOdds}')

                            # # INCREMENT THE COUNTER FOR PROPER LOOPING
                            # counter+=1


# FUNCTION: FINDS DATA FOR PREVIOUS MLB GAMES, INSERTS INTO games TABLE
def searchPastGames(searchFromDate=None, searchToDate=None):
    """ Summary: 
    SEARCHES PAST GAMES, UPDATES 'games' TABLE IN DATABASE AND RETURNS A LIST OF GAME_IDS TO BE USED IN ADDITIONAL FUNCTIONS
    #* 0 PARAMETERS: CHECK YESTERDAY'S GAMES
    #* 1 PARAMETERS: CHECK THE GIVEN DATE'S GAMES
    #* 2 PARAMETERS: CHECK GAMES BETWEEN THE PARAMETERS (INCLUSIVE)
    """
    url1 = 'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate='
    url2 = '&endDate='
    yesterdayDate = dt.today() - timedelta(days=1)
    yesterdayDate = yesterdayDate.strftime('%Y-%m-%d')

    # NO FUNCTION PARAMETERS GIVEN -- CHECK YESTERDAY'S GAMES
    if searchFromDate is None and searchToDate is None:
        url = url1+yesterdayDate+url2+yesterdayDate
        print('1:', url)

    # 1 FUNCTION PARAMETER GIVEN -- CHECK THE GIVEN DATE'S GAMES
    elif searchFromDate is not None and searchToDate is None:
        searchDate = dt.strptime(searchFromDate, '%Y-%m-%d').strftime('%Y-%m-%d')
        url = url1+searchDate+url2+searchDate
        print('2:', url)

    # 2 FUNCTION PARAMETERS GIVEN -- CHECK ALL GAMES BETWEEN THE TWO DATES (INCLUSIVE)
    else:
        searchFrom = dt.strptime(searchFromDate, '%Y-%m-%d').strftime('%Y-%m-%d')
        searchTo = dt.strptime(searchToDate, '%Y-%m-%d').strftime('%Y-%m-%d')
        url = url1+searchFrom+url2+searchTo
        print('3:', url)

    response = rq.request("GET", url).json()
    data = response.get('dates')

    # SET TIMEZONE AS UTC (FROM PULLED DATA)
    fromZone = tz.gettz('UTC')
    gameCounter = 0
    gamesTuple = ()
    gameIDs = []
    for thing in data:
        gameID, awayID, homeID, venueID, seasonID, game_attendance, gameTemperature, gameLink, gameWeather, is_doubleheader, awayRuns, homeRuns = 0, 0, 0, 0, 0, 0, 0, '', '', False, 0, 0

        daGames = thing.get('games')
        for i in daGames:
            # IF A GIVEN GAME'S STATUS IS FINAL
            if i.get('status').get('statusCode') == 'F':
                gameCounter += 1

                gameID = int(i.get('gamePk'))
                awayID = int(i.get('teams').get('away').get('team').get('id'))
                homeID = int(i.get('teams').get('home').get('team').get('id'))
                venueID = int(i.get('venue').get('id'))
                awayRuns = int(i.get('teams').get('away').get('score'))
                homeRuns = int(i.get('teams').get('home').get('score'))
                gameLink = i.get('link')
                seasonID = int(i.get('season'))

                tDHeader = i.get('doubleHeader')
                if tDHeader == 'Y':
                    is_doubleheader = True

                gameIDs.append(gameLink)

                # function: CALL HELPER FUNCTION TO GET GAME INFO BEFORE INSERTING INTO DATABASE
                game_attendance, is_doubleheader, gameWeather, gameTemperature = getGameInfo(gameLink)

                # CALL HELPER FUNCTION WHICH INSERTS ALL ACTIVE PLAYERS FROM BOTH TEAMS INTO DATABASE
                # getAllPlayersInfo(gameLink)

                # IF A GAME IS RESCHEDULED FOR SOME REASON
                if isinstance(i.get('rescheduledFrom'), str) == True:
                    # FORMAT GAMETIME TIMESTAMP FOR DATABASE (UTC)
                    actualDate = str(i.get('gameDate'))
                    actualDate = str(actualDate).replace('Z', '').replace('T', ' ')
                    actualDate = dt.strptime(actualDate, '%Y-%m-%d %H:%M:%S')
                    actualDate = actualDate.replace(tzinfo=fromZone)

                    # FORMAT RESCHEDULE TIMESTAMP FOR DATABASE (UTC)
                    scheduleDate = str(i.get('rescheduledFrom'))
                    scheduleDate = str(scheduleDate).replace('Z', '').replace('T', ' ')
                    scheduleDate = dt.strptime(scheduleDate, '%Y-%m-%d %H:%M:%S')
                    scheduleDate = scheduleDate.replace(tzinfo=fromZone)

                # IF A GAME IS NOT RESCHEDULED AND PLAYED AT THE ORIGINAL SCHEDULED DATE
                elif isinstance(i.get('rescheduledFrom'), str) == False:
                    # FORMAT GAMETIME TIMESTAMP FOR DATABASE (UTC)
                    actualDate = str(i.get('gameDate'))
                    actualDate = str(actualDate).replace('Z', '').replace('T', ' ')
                    actualDate = dt.strptime(actualDate, '%Y-%m-%d %H:%M:%S')
                    actualDate = actualDate.replace(tzinfo=fromZone)
                    scheduleDate = actualDate

                tempTuple = (gameID, seasonID, homeID, awayID, scheduleDate, actualDate, is_doubleheader, venueID, game_attendance, gameWeather, gameTemperature, awayRuns, homeRuns),
                gamesTuple += tempTuple

    # CONNECT TO THE POSTGRESQL SERVER
    conn = psycopg2.connect(host="localhost", dbname="mlb", user="postgres", password="tito")
    # CREATE A CURSOR
    cur = conn.cursor()

    insertManySQL = """
        INSERT INTO games
        (game_id, season_id, home_team_id, away_team_id, scheduled_date, actual_date, is_doubleheader, venue, attendance, weather, temperature_f, away_runs_scored, home_runs_scored)
        VALUES (%s, %s, %s,  %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (game_id) DO UPDATE SET 
        game_id = EXCLUDED.game_id, season_id = EXCLUDED.season_id, home_team_id = EXCLUDED.home_team_id, away_team_id = EXCLUDED.away_team_id, scheduled_date = EXCLUDED.scheduled_date, actual_date = EXCLUDED.actual_date, is_doubleheader = EXCLUDED.is_doubleheader, venue = EXCLUDED.venue, attendance = EXCLUDED.attendance, weather = EXCLUDED.weather, temperature_f = EXCLUDED.temperature_f, away_runs_scored = EXCLUDED.away_runs_scored, home_runs_scored = EXCLUDED.home_runs_scored 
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
            print(f'{gameCounter} GAMES SCRAPED AND ADDED TO DATABASE')
            return gameIDs


# FUNCTION: FINDS IDS FOR DK AND MLB, INSERTS INTO odds TABLE TOGETHER
def searchFutureGame():
    today, tomorrow = dt.today(), dt.today() + timedelta(days=1)
    today, tomorrow = today.strftime('%Y-%m-%d'), tomorrow.strftime('%Y-%m-%d')
    url = 'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate=' + today + '&endDate=' + tomorrow
    fromZone = tz.gettz('UTC')
    numGames, matchingNumGames, bookmakerID, idsTuple = 0, 0, 'draftkings', ()

    response = rq.request("GET", url).json()
    allGames = response.get('dates')[0].get('games')

    # -- Calls helper function to get DK game ids
    dkGameDict = getDKGameIDS()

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
                scheduledGameTimeUTC = str(scheduledGameTimeUTC).replace('Z', '').replace('T', ' ')
                scheduledGameTimeUTC = dt.strptime(scheduledGameTimeUTC, '%Y-%m-%d %H:%M:%S')
                scheduledGameTimeUTC = scheduledGameTimeUTC.replace(tzinfo=fromZone)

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
                            # print(f'{DK_ID_dict[0]} vs {DK_ID_dict[1]}\n{scheduledGameTimeUTC.date()} vs {DK_ID_dict[2].date()}\nDK ID: {dkGameID}\nMLB ID: {mlbGameID}\n')
                            tempTuple = (dkGameID, mlbGameID, bookmakerID),
                            idsTuple += tempTuple

    print(f'numGames: {numGames}\nmatchingGameCounter: {matchingNumGames}\n')

    # CONNECT TO THE POSTGRESQL SERVER
    conn = psycopg2.connect(host="localhost", dbname="mlb", user="postgres", password="tito")
    # CREATE A CURSOR
    cur = conn.cursor()

    insertQuery = 'INSERT INTO odds (odds_id, game_id, bookmaker_name) VALUES (%s,%s,%s) RETURNING odds_id, game_id;'

    try:
        cur.executemany(insertQuery, idsTuple)
        conn.commit()

    except (Exception, psycopg2.DatabaseError) as error:
        print(f'ERROR IN searchFutureGames FUNCTION: {error}')
        conn.rollback()
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'{matchingNumGames} IDS SCRAPED AND ADDED TO DATABASE (searchFutureGames FUNCTION)')


# FUNCTION: HELPER FUNCTION THAT RETURNS FUTURE GAMES ON DK WEBSITE
def getDKGameIDS():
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
    print(f'\nThere are {numGames} games not currently in progress found on DraftKings website\n')
    return slateDict


#! -----END OF PRIMARY FUNCTIONS -----


def main():
    rightNow = dt.today()
    rnYR, rnM, rnD, yestD = str(rightNow.year), str(rightNow.month), str(rightNow.day), str(rightNow.day-1)
    if len(rnM) == 1:
        rnM = '0'+rnM
    if len(rnD) == 1:
        rnD = '0'+rnD
        yestD = '0'+yestD

    rnDateString = rnYR+'-'+rnM+'-'+rnD
    yestDateString = rnYR+'-'+rnM+'-'+yestD
    print(f'DATE STRING IN MAIN FUNCTION: {rnDateString}')

    def yesterdayMenu():
        submenu1_options = ["Search today's games", "Search yesterday's games", "Search a specific day's games", "Search a date range", "Back"]
        submenu1_terminal_menu = TerminalMenu(submenu1_options, title="Check past games Menu")
        while True:
            submenu1_choice = submenu1_terminal_menu.show()
            if submenu1_choice == len(submenu1_options) - 1:
                break
            elif submenu1_choice == 0:
                searchPastGames(rnDateString)
            elif submenu1_choice == 1:
                searchPastGames(yestDateString)
            elif submenu1_choice == 2:
                searchD = startingD = input('Enter your search date [YYYY-MM-DD]')
                searchPastGames(searchD)
            elif submenu1_choice == 3:
                print(f"You have selected {submenu1_options[submenu1_choice]}")
                startingD = input('Enter the starting date for your search [YYYY-MM-DD]')
                endingD = input('Enter the ending date for your search [YYYY-MM-DD]')
                searchPastGames(startingD, endingD)

    main_menu_title = "  MLB Main Menu.\n  Press Q or Esc to quit. \n"
    main_menu_items = ["Search for Previous Games", "Search for Future Games", "Quit"]
    main_menu_exit = False

    main_menu = TerminalMenu(
        menu_entries=main_menu_items,
        title=main_menu_title,
        clear_screen=False,
    )

    while not main_menu_exit:
        main_sel = main_menu.show()
        if main_sel == 0:
            yesterdayMenu()

        elif main_sel == 1:
            searchFutureGame()

            tempDict = getDKGameIDS()
            getGameOdds(tempDict)

        elif main_sel == 2 or main_sel == None:
            main_menu_exit = True
            print("Quit Selected")


if __name__ == '__main__':
    main()
else:
    print('OOPSIE SOMETHING BAD HAPPENED!')
