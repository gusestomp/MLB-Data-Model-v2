import json
import pprint as pp
from datetime import datetime as dt
import requests as rq
# USED FOR INSERTING INTO POSTGRES DATABASE
import psycopg2
from psycopg2 import Error
from psycopg2.extras import execute_values
from psycopg2.extensions import AsIs
# USED FOR CONVERTING TIME FROM UTC -> LOCAL
from datetime import timedelta, timezone
from dateutil import tz
from decimal import Decimal
# https://docs.pylonsproject.org/projects/colander/en/latest/basics.html

# HELPER FUNCTION THAT SEARCHES A DICTIONARY WITH TEAM NAMES AND IDS AND RETURNS THE ID WHEN IT FINDS A MATCH


def convertNameToID(teamName):
    conversionDict = {"ARI": 109, "ATL": 144, "BAL": 110, "BOS": 111, "CHC": 112, "CWS": 145, "CIN": 113, "CLE": 114, "COL": 115, "DET": 116, "MIA": 146, "HOU": 117, "KC": 118, "LAA": 108,
                      "LAD": 119, "MIL": 158, "MIN": 142, "NYM": 121, "NYY": 147, "OAK": 133, "PHI": 143, "PIT": 134, "SD": 135, "SEA": 136, "SFG": 137, "STL": 138, "TB": 139, "TEX": 140, "TOR": 141, "WAS": 120}

    for k, v in conversionDict.items():
        if k == teamName:
            return v
    else:
        print('TEAM NAME COULD NOT BE CONVERTED TO ID')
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
    awayTeamData = response.get('liveData').get(
        'boxscore').get('teams').get('away').get('teamStats')
    homeTeamData = response.get('liveData').get(
        'boxscore').get('teams').get('home').get('teamStats')

    awayBattingStats, homeBattingStats = awayTeamData.get(
        'batting'), homeTeamData.get('batting')
    awayPitchingStats, homePitchingStats = awayTeamData.get(
        'pitching'), homeTeamData.get('pitching')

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
    awayPlayers, homePlayers = response.get('liveData').get('boxscore').get('teams').get('away').get(
        'players'), response.get('liveData').get('boxscore').get('teams').get('home').get('players')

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

            # IF HOME PLAYER IS P, THEN AWAY PLAYER IS POSITION PLAYER
            if homePosition != 'P':
                awayPerson, homePerson = awayVal['person'], homeVal['person']
                awayBName, awayBID = awayPerson['fullName'], awayPerson['id']
                homePName, homePID = homePerson['fullName'], homePerson['id']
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


# [FINISHED] INSERT FUNCTION: GETS ALL PLAYER (AND INFO) FROM A GIVEN GAME AND INSERTS INTO player DB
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

    conn = psycopg2.connect(host="localhost", database="mlb",
                            user="postgres", password="tito")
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
    cur.executemany(sql, bsTuple)
    conn.commit()

    # Closing the cursor and connection
    cur.close()
    conn.close()

    # print(int(playerID),playerPOS,str(playerFN),str(playerLN),playerDOB,int(playerHeight),int(playerWeight),str(playerBatHand),str(playerThrowHand))
    """ 
        # CONNECT TO THE POSTGRESQL SERVER
        conn = psycopg2.connect(
            host="localhost", database="mlb_data", user="postgres", password="")
        # CREATE A CURSOR
        cur = conn.cursor()

        try:
            cur.execute(""
                INSERT INTO player (player_id, player_pos, first_name, last_name, dob, height, weight, bat_hand, throw_hand)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (player_id) DO UPDATE SET
                player_id=EXCLUDED.player_id, player_pos=EXCLUDED.player_pos, first_name=EXCLUDED.first_name, last_name=EXCLUDED.last_name, dob=EXCLUDED.dob, height=EXCLUDED.height, weight=EXCLUDED.weight, bat_hand=EXCLUDED.bat_hand, throw_hand=EXCLUDED.throw_hand
                "",
                        (int(playerID), playerPOS, str(playerFN), str(playerLN), playerDOB, int(playerHeight), int(playerWeight), str(playerBatHand), str(playerThrowHand)))
            conn.commit()

        # IF UNKNOWN ERROR OCCURS, PRINT RESULTING ERROR
        except (Exception, psycopg2.DatabaseError) as error:
            print(f'ERROR IN getAllPlayerInfo FUNCTION [player]:\n{error}')
        # WHEN FINISHED, CLOSE PSQL CONNECTION AND RETURN DICT CONTAINING TOMORROWS GAMES DATA
        finally:
            if conn is not None:
                conn.close()
        """

# [FINISHED] HELPER FUNCTION THAT GETS SPECIFIC GAME DATA (SCORES, WEATHER, ETC)


def getGameInfo(gameURLAPI):
    baseURL = 'https://statsapi.mlb.com'
    useThisURL = baseURL + gameURLAPI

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

# FUNCTION: Get box score information for a given game and insert into database


def getGameBoxScore(gameURLAPI):
    baseURL = 'https://statsapi.mlb.com'
    useThisURL = baseURL + gameURLAPI
    print(f'Boxscore API Link: {useThisURL}')
    response = rq.request("GET", useThisURL).json()
    tempGameID = response.get('gameData').get('game').get('pk')
    gameID = int(tempGameID)
    boxScores = response.get('liveData').get('linescore').get('innings')
    bsTuple = ()
    for thing in boxScores:
        innNum, aScore, aHits, aErrors, aLOB, hScore, hHits, hErrors, hLOB = 0, 0, 0, 0, 0, 0, 0, 0, 0
        for k, v in thing.items():
            if k == 'away':
                aScore = v.get('runs')
                aHits = v.get('hits')
                aErrors = v.get('errors')
                aLOB = v.get('leftOnBase')
            elif k == 'home':
                hScore = v.get('runs')
                hHits = v.get('hits')
                hErrors = v.get('errors')
                hLOB = v.get('leftOnBase')
            elif k == 'num':
                innNum = v
        tempTuple = (gameID, innNum,
                     aScore, aHits, aErrors, aLOB,
                     hScore, hHits, hErrors, hLOB),
        bsTuple += tempTuple

    # pp.pprint(bsTuple)

    conn = psycopg2.connect(host="localhost", database="mlb",
                            user="postgres", password="tito")
    # CREATE A CURSOR
    cur = conn.cursor()
    sql = """
        INSERT INTO box_scores (game_id, inning_number, home_team_runs,
                                away_team_runs, home_team_hits, away_team_hits, home_team_errors,
                                away_team_errors, home_left_on_base, away_left_on_base)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT DO NOTHING
        """

    # Executing the SQL statement with the data
    cur.executemany(sql, bsTuple)
    conn.commit()

    # Closing the cursor and connection
    cur.close()
    conn.close()

# [FINISHED NOT USED] DATABASE INSERT FUNCTION: BREAKS DOWN A GIVEN GAME'S INNING DATA


def getGameInnings(gameURLAPI):
    baseURL = 'https://statsapi.mlb.com'
    useThisURL = baseURL+gameURLAPI

    response = rq.request("GET", useThisURL).json()
    gameID = response.get('gamePk')
    inningData = response.get('liveData').get('linescore').get('innings')
    # OPEN THE LIST THAT CONTAINS THE DICT
    for x in inningData:
        inningID = 0
        awayRuns, awayHits, awayErrors, awayLOB = 0, 0, 0, 0
        homeRuns, homeHits, homeErrors, homeLOB = 0, 0, 0, 0
        # ITERATE THROUGH DICT CONTAINING 1 INNING DATA (AWAY AND HOME)
        for k, v in x.items():
            # GET THE INNING NUMBER
            if k == 'num':
                inningID = int(v)
            # AWAY TEAM DATA
            if k == 'away':
                # ITERATE THROUGH AWAY TEAM'S DATA
                for a1, a2 in v.items():
                    if a1 == 'runs':
                        awayRuns = a2
                    if a1 == 'hits':
                        awayHits = a2
                    if a1 == 'errors':
                        awayErrors = a2
                    if a1 == 'leftOnBase':
                        awayLOB = a2

            # HOME TEAM DATA
            if k == 'home':
                # ITERATE THROUGH HOME TEAM'S DATA
                for h1, h2 in v.items():
                    if h1 == 'runs':
                        homeRuns = h2
                    if h1 == 'hits':
                        homeHits = h2
                    if h1 == 'errors':
                        homeErrors = h2
                    if h1 == 'leftOnBase':
                        homeLOB = h2

        # print(f'INNING: {inningID}')
        # print(awayRuns, awayHits, awayErrors, awayLOB)
        # print(homeRuns, homeHits, homeErrors, homeLOB)

        # CONNECT TO THE POSTGRESQL SERVER
        conn = psycopg2.connect(
            host="localhost", database="mlb_data", user="postgres", password="")
        # CREATE A CURSOR
        cur = conn.cursor()
        try:
            cur.execute("""
                INSERT INTO game_innings (game_inning_id, game_id, runs_away, runs_home, hits_away, hits_home, errors_away, errors_home, left_on_base_away, left_on_base_home)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (game_inning_id, game_id) DO UPDATE SET
                game_inning_id=EXCLUDED.game_inning_id, game_id=EXCLUDED.game_id, runs_away=EXCLUDED.runs_away, runs_home=EXCLUDED.runs_home, hits_away=EXCLUDED.hits_away, hits_home=EXCLUDED.hits_home, errors_away=EXCLUDED.errors_away, errors_home=EXCLUDED.errors_home, left_on_base_away=EXCLUDED.left_on_base_away, left_on_base_home=EXCLUDED.left_on_base_home
                """,
                        (int(inningID), int(gameID), int(awayRuns), int(homeRuns), int(awayHits), int(homeHits), int(awayErrors), int(homeErrors), int(awayLOB), int(homeLOB)))
            conn.commit()

        # IF UNKNOWN ERROR OCCURS, PRINT RESULTING ERROR
        except (Exception, psycopg2.DatabaseError) as error:
            print(f'ERROR IN GAME_INNINGS FUNCTION [game_innings]:\n{error}')
        # WHEN FINISHED, CLOSE PSQL CONNECTION AND RETURN DICT CONTAINING TOMORROWS GAMES DATA
        finally:
            if conn is not None:
                conn.close()


# ------------------------------------------------------------------------------- #
# ------- START OF HELPER FUNCTIONS FOR GETTING ODDS DATA FROM DK WEBSITE ------- #

# [FINISHED] HELPER FUNCTION THAT RETURNS GAMES ON DK WEBSITE SCHEDULED FOR TOMORROW
def getDKGameIDS():
    url = 'https://sportsbook-us-co.draftkings.com//sites/US-CO-SB/api/v5/eventgroups/84240?format=json'
    response = rq.request("GET", url).json()
    gameGroups = response.get('eventGroup').get('events')
    numGames = 0
    slateDict = {}
    fromZone = tz.gettz('UTC')

    rightNow = dt.today()
    rightNowHR = rightNow.hour

    # FIGURE THIS SHIT OUT
    if rightNowHR > 0 and rightNowHR < 8:
        searchDate = dt.today()
    else:
        searchDate = dt.today() + timedelta(days=1)

    # FOR EACH MLB GAME ON DRAFTKING'S WEBSITE
    for event in gameGroups:
        numGames += 1
        gameDict = {}

        # GET INFO FROM DK ABOUT GAMES
        oddsID_DK = int(event.get('eventId'))
        gameDate = str(event.get('startDate'))
        gameDate = str(gameDate).replace('.0000000Z', '').replace('T', ' ')
        gameDate = dt.strptime(gameDate, '%Y-%m-%d %H:%M:%S')
        gameDate = gameDate.replace(tzinfo=fromZone)
        gameDateConverted = gameDate - timedelta(seconds=21600)

        # GET NAME OF TEAM AND CALL FUNCTION TO GET MATCHING MLB TEAM ID
        awayTeamID = convertNameToID(event.get('teamShortName1'))
        homeTeamID = convertNameToID(event.get('teamShortName2'))

        # IF SEARCH DATE AND GIVEN GAME DATE MATCH
        if gameDateConverted.date() == searchDate.date():
            # IF THE GAME HAS NOT YET STARTED
            if event.get('eventStatus').get('state') == 'NOT_STARTED':
                gameDict['A'], gameDict['H'], gameDict['D'] = awayTeamID, homeTeamID, gameDate
                slateDict[oddsID_DK] = gameDict
    return slateDict


def testGetGameOdds(dkGameID, mlbGameID):

    url = 'https://sportsbook-us-co.draftkings.com//sites/US-CO-SB/api/v5/eventgroups/84240?format=json'
    nonStd = 0

    response1 = rq.request("GET", url).json()
    eventGroupings = response1.get('eventGroup').get('offerCategories')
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
                        dkID = lines[0].get('eventId')
                        if int(dkID) == dkGameID:
                            awayML, homeML, awayRL, homeRL, awayRLodds, homeRLodds, totalNum, overOdds, underOdds = '', '', '', '', '', '', '', '', ''
                            awayName, homeName = '', ''

                            # LOOPS THROUGH EACH LISTED GAME'S SUB-ATTRIBUTES (RUNLINES, MONEYLINES, TOTALS)
                            for gameLines in lines:
                                subLines = gameLines.get('outcomes')
                                betType = int(gameLines.get('betOfferTypeId'))

                                # RUN LINES [1]
                                if betType == 1:
                                    # SEPARATE THE DATA BY AWAY AND HOME
                                    for i, thing in enumerate(subLines):
                                        # AWAY RUNLINE DATA
                                        if i == 0:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    awayRL = v
                                                    awayRL = Decimal(awayRL)
                                                elif k == 'oddsAmerican':
                                                    awayRLodds = int(v)
                                                elif k == 'label':
                                                    awayName = v

                                        # HOME RUNLINE DATA
                                        else:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    homeRL = v
                                                    homeRL = Decimal(homeRL)
                                                elif k == 'oddsAmerican':
                                                    homeRLodds = int(v)
                                                elif k == 'label':
                                                    homeName = v

                                # OVER/UNDER [6]
                                elif betType == 6:
                                    # SEPARATE THE DATA BY OVER AND UNDER
                                    for i, thing in enumerate(subLines):
                                        # FIRST ITERATION -- OVER DATA
                                        if i == 0:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    totalNum = v
                                                    totalNum = Decimal(
                                                        totalNum)
                                                elif k == 'oddsAmerican':
                                                    overOdds = int(v)

                                        # SECOND ITERATION -- UNDER DATA
                                        else:
                                            for k, v in thing.items():
                                                if k == 'line':
                                                    if totalNum != v:
                                                        print(
                                                            'BIG PROBLEM, FULL GAME TOTALS DO NOT MATCH')
                                                elif k == 'oddsAmerican':
                                                    underOdds = int(v)

                                # MONEYLINE [2]
                                elif betType == 2:
                                    # SEPARATE THE DATA BY AWAY AND HOME
                                    for i, thing in enumerate(subLines):
                                        # AWAY MONEYLINE DATA
                                        if i == 0:
                                            for k, v in thing.items():
                                                if k == 'oddsAmerican':
                                                    awayML = int(v)
                                        # HOME MONEYLINE DATA
                                        else:
                                            for k, v in thing.items():
                                                if k == 'oddsAmerican':
                                                    homeML = int(v)

                                # SOME OTHER TYPE OF BETTING MARKET (NOT GOOD)
                                elif betType == 'None':
                                    nonStd += 1
                                # FAILSAFE
                                else:
                                    print(
                                        'wtf happened here in getGameOdds function!')

                            # print(f'GAME IDS (DK - MLB): ({dkGameID} - {mlbGameID}) - {awayName} vs {homeName}')
                            # print(type(awayRL),type(awayRLodds),type(awayML))
                            # print(type(homeRL),type(homeRLodds),type(homeML))
                            # print(f'TOTAL: o{totalNum} @ {overOdds} // u{totalNum} @ {underOdds}')

                            anotherShit = (dkGameID, mlbGameID, awayML, homeML, awayRL,
                                           homeRL, awayRLodds, homeRLodds, totalNum, overOdds, underOdds)

                            test_query = "INSERT INTO odds (odds_id, game_id, away_ml_odds, home_ml_odds, away_runline, home_runline, away_runline_odds, home_runline_odds, point_total, over_total_odds, under_total_odds) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (odds_id) DO UPDATE SET game_id = EXCLUDED.game_id,away_ml_odds = EXCLUDED.away_ml_odds,home_ml_odds = EXCLUDED.home_ml_odds,away_runline = EXCLUDED.away_runline,home_runline = EXCLUDED.home_runline,away_runline_odds = EXCLUDED.away_runline_odds,home_runline_odds = EXCLUDED.home_runline_odds,point_total = EXCLUDED.point_total,over_total_odds = EXCLUDED.over_total_odds,under_total_odds = EXCLUDED.under_total_odds"

                            # CONNECT TO THE POSTGRESQL SERVER
                            conn = psycopg2.connect(
                                host="localhost", database="mlb_data", user="postgres", password="")
                            # CREATE A CURSOR
                            cur = conn.cursor()

                            try:
                                cur.execute(test_query, anotherShit)
                                conn.commit()

                            # IF UNKNOWN ERROR OCCURS, PRINT RESULTING ERROR
                            except (Exception, psycopg2.DatabaseError) as error:
                                print(
                                    f'ERROR IN GET TEST getGameOdds FUNCTION [full game lines]:\n{error}')
                                conn.rollback()
                            finally:
                                if conn is not None:
                                    cur.close()
                                    conn.close()

    url2 = 'https://sportsbook-us-co.draftkings.com//sites/US-CO-SB/api/v5/eventgroups/84240/categories/724/subcategories/6821?format=json'
    response2 = rq.request("GET", url2).json()
    tt_eventGroupings = response2.get('eventGroup').get('offerCategories')

    """
    for event in tt_eventGroupings:
        group = str(event.get('name'))
        if group == "Game Props":
            subGroup = event.get('offerSubcategoryDescriptors')
            for subEvent in subGroup:
                games = str(subEvent.get('name'))
                if games == "Team Total Runs":
                    # GET ARRAY CONTAINING 3 DICTIONARIES (RUN LINE, TOTAL, MONEYLINE) AND LOOP THROUGH EACH ONE
                    subLines = subEvent.get('offerSubcategory').get('offers')
                    for lines in subLines:
                        counter=0
                        away_tt_line, away_tt_over_odds, away_tt_under_odds = 0,0,0
                        home_tt_line, home_tt_over_odds, home_tt_under_odds = 0,0,0
                        # AN ARRAY CONTAINING 2 DICTIONARIES (OVER || UNDER)
                        for gameLines in lines:
                            dkID = int(gameLines.get('eventId'))
                            if dkID == dkGameID:
                                tt_line, tt_over_odds, tt_under_odds = '','',''
                                subLines = gameLines.get('outcomes')
                                # SPLIT UP THE DICTIONARIES BETWEEN OVER AND UNDERS
                                for i, thing in enumerate(subLines):

                                    # FIRST ITERATION -- OVERS
                                    if i==0:
                                        for k,v in thing.items():
                                            if k == 'line':
                                                tt_line = v
                                            elif k == 'oddsAmerican':
                                                tt_over_odds = v

                                    # SECOND ITERATION -- UNDERS
                                    else:
                                        for k,v in thing.items():
                                            if k == 'line':
                                                if tt_line != v:
                                                    print(
                                                        'BIG PROBLEM! TEAM TOTAL LINE NOT THE SAME')
                                            elif k == 'oddsAmerican':
                                                tt_under_odds = v

                    # CHECKS TO SEE IF DATA IS FOR AWAY OR HOME TEAM, THEN UPDATES DATABASE ACCORDINGLY
                    if counter % 2 == 0:
                        away_tt_line, away_tt_over_odds, away_tt_under_odds = tt_line, tt_over_odds, tt_under_odds
                    else:
                        home_tt_line, home_tt_over_odds, home_tt_under_odds = tt_line, tt_over_odds, tt_under_odds
                    counter+=1

            print(
                f'AWAY TEAM TOTAL: o{away_tt_line} @ {away_tt_over_odds} // u{away_tt_line} @ {away_tt_under_odds}')
            print(
                f'HOME TEAM TOTAL: o{home_tt_line} @ {home_tt_over_odds} // u{home_tt_line} @ {home_tt_under_odds}')
    """

# [] SCRAPES DRAFTKINGS WEBSITE TO GET LINES AND ODDS FOR FULL GAME AND PLACES THE DATA INTO THE game_odds TABLE


def get_game_odds():
    url = "https://sportsbook-us-co.draftkings.com//sites/US-CO-SB/api/v5/eventgroups/84240?format=json"
    nonStd = 0

    response1 = rq.request("GET", url).json()
    eventGroupings = response1.get('eventGroup').get('offerCategories')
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
                        awayML, homeML, awayRL, homeRL, awayRLodds, homeRLodds, totalNum, overOdds, underOdds = '', '', '', '', '', '', '', '', ''

                        awayName, homeName = '', ''
                        someID = lines[0].get('eventId')

                        # LOOPS THROUGH EACH LISTED GAME'S SUB-ATTRIBUTES (RUNLINES, MONEYLINES, TOTALS)
                        for gameLines in lines:
                            # IF A GIVEN GAME IS LIVE
                            if str(gameLines.get('isOpen')) == 'true':
                                print(
                                    f'GAME ID: {someID} IS CURRENTLY LIVE! [FULL GAME LINES]')
                                continue

                            subLines = gameLines.get('outcomes')
                            betType = str(gameLines.get('label'))

                            # RUN LINES
                            if betType == 'Run Line':
                                # SEPARATE THE DATA BY AWAY AND HOME
                                for i, thing in enumerate(subLines):
                                    # AWAY RUNLINE DATA
                                    if i == 0:
                                        for k, v in thing.items():
                                            if k == 'line':
                                                awayRL = v
                                                awayRL = Decimal(awayRL)
                                            elif k == 'oddsAmerican':
                                                awayRLodds = v
                                            elif k == 'label':
                                                awayName = v
                                    # HOME RUNLINE DATA
                                    else:
                                        for k, v in thing.items():
                                            if k == 'line':
                                                homeRL = v
                                                homeRL = Decimal(homeRL)
                                            elif k == 'oddsAmerican':
                                                homeRLodds = v
                                            elif k == 'label':
                                                homeName = v

                            # OVER/UNDER
                            elif betType == 'Total':
                                # SEPARATE THE DATA BY OVER AND UNDER
                                for i, thing in enumerate(subLines):
                                    # FIRST ITERATION -- OVER DATA
                                    if i == 0:
                                        for k, v in thing.items():
                                            if k == 'line':
                                                totalNum = v
                                                totalNum = Decimal(totalNum)
                                            elif k == 'oddsAmerican':
                                                overOdds = v
                                    # SECOND ITERATION -- UNDER DATA
                                    else:
                                        for k, v in thing.items():
                                            if k == 'line':
                                                if totalNum != v:
                                                    print(
                                                        'BIG PROBLEM, FULL GAME TOTALS DO NOT MATCH')
                                            elif k == 'oddsAmerican':
                                                underOdds = v

                            # MONEYLINE
                            elif betType == 'Moneyline':
                                # SEPARATE THE DATA BY AWAY AND HOME
                                for i, thing in enumerate(subLines):
                                    # AWAY MONEYLINE DATA
                                    if i == 0:
                                        for k, v in thing.items():
                                            if k == 'oddsAmerican':
                                                awayML = v
                                    # HOME MONEYLINE DATA
                                    else:
                                        for k, v in thing.items():
                                            if k == 'oddsAmerican':
                                                homeML = v

                            # SOME OTHER TYPE OF BETTING MARKET (NOT GOOD)
                            elif betType == 'None':
                                nonStd += 1
                            # FAILSAFE
                            else:
                                print('wtf happened here in getGameOdds function!')

                        # print(f'DK GAME ID: {someID} - {awayName} vs {homeName}')
                        # print(f'AWAY: {awayRL} @ {awayRLodds} -- ML @ {awayML}')
                        # print(f'HOME: {homeRL} @ {homeRLodds} -- ML @ {homeML}')
                        # print(f'TOTAL: o{totalNum} @ {overOdds} // u{totalNum} @ {underOdds}')

                        # CONNECT TO THE POSTGRESQL SERVER
                        conn = psycopg2.connect(
                            host="localhost", database="mlb_data", user="postgres", password="")
                        # CREATE A CURSOR
                        cur = conn.cursor()

                        try:
                            cur.execute("""
                                INSERT INTO odds (odds_id, game_id, bookie_id, away_runline, home_runline, away_runline_odds, home_runline_odds, point_total, over_total_odds, under_total_odds, away_ml_odds, home_ml_odds)
                                VALUES (%s, NULLIF(%s,''), NULLIF(%s,''), NULLIF(%s,''), NULLIF(%s,''), NULLIF(%s,''), NULLIF(%s,''), NULLIF(%s,''), NULLIF(%s,''), NULLIF(%s,''), NULLIF(%s,''), NULLIF(%s,''))
                                ON CONFLICT (odds_id)
                                DO UPDATE SET
                                    (away_runline, home_runline, away_runline_odds, home_runline_odds,
                                     point_total, over_total_odds, under_total_odds, away_ml_odds, home_ml_odds)
                                    = (EXCLUDED.away_runline, EXCLUDED.home_runline, EXCLUDED.away_runline_odds, EXCLUDED.home_runline_odds, EXCLUDED.point_total, EXCLUDED.over_total_odds, EXCLUDED.under_total_odds, EXCLUDED.away_ml_odds, EXCLUDED.home_ml_odds)
                                """,
                                        (int(someID), current_timestamp, awayRL, homeRL, awayRLodds, homeRLodds, totalNum, overOdds, underOdds, awayML, homeML))
                        # IF UNKNOWN ERROR OCCURS, PRINT RESULTING ERROR
                        except (Exception, psycopg2.DatabaseError) as error:
                            print(
                                f'ERROR IN GET getGameOdds FUNCTION [full game lines]:\n{error}')
                        finally:
                            if conn is not None:
                                conn.close()
                        return

    url = 'https://sportsbook-us-co.draftkings.com//sites/US-CO-SB/api/v5/eventgroups/84240/categories/724/subcategories/6821?format=json'
    response2 = rq.request("GET", url).json()
    tt_eventGroupings = response2.get('eventGroup').get('offerCategories')
    for event in tt_eventGroupings:
        group = str(event.get('name'))
        if group == "Game Props":
            subGroup = event.get('offerSubcategoryDescriptors')
            for subEvent in subGroup:
                games = str(subEvent.get('name'))
                if games == "Team Total Runs":
                    # GET ARRAY CONTAINING 3 DICTIONARIES (RUN LINE, TOTAL, MONEYLINE) AND LOOP THROUGH EACH ONE
                    subLines = subEvent.get('offerSubcategory').get('offers')
                    for lines in subLines:
                        counter = 0
                        print(f'----- {someID} -----')
                        away_tt_line, away_tt_over_odds, away_tt_under_odds = 0, 0, 0
                        home_tt_line, home_tt_over_odds, home_tt_under_odds = 0, 0, 0
                        # AN ARRAY CONTAINING 2 DICTIONARIES (OVER || UNDER)
                        for gameLines in lines:
                            tt_line, tt_over_odds, tt_under_odds = '', '', ''
                            someID = str(gameLines.get('eventId'))

                            # IF A GIVEN GAME IS LIVE
                            if str(gameLines.get('isOpen')) == 'true':
                                print(
                                    f'GAME ID: {someID} IS CURRENTLY LIVE! [TEAM TOTAL LINES]')
                                continue

                            subLines = gameLines.get('outcomes')
                            # SPLIT UP THE DICTIONARIES BETWEEN OVER AND UNDERS
                            for i, thing in enumerate(subLines):
                                # FIRST ITERATION -- OVERS
                                if i == 0:
                                    for k, v in thing.items():
                                        if k == 'line':
                                            tt_line = v
                                        elif k == 'oddsAmerican':
                                            tt_over_odds = v

                                # SECOND ITERATION -- UNDERS
                                else:
                                    for k, v in thing.items():
                                        if k == 'line':
                                            if tt_line != v:
                                                print(
                                                    'BIG PROBLEM! TEAM TOTAL LINE NOT THE SAME')
                                        elif k == 'oddsAmerican':
                                            tt_under_odds = v

                            # CHECKS TO SEE IF DATA IS FOR AWAY OR HOME TEAM, THEN UPDATES DATABASE ACCORDINGLY
                            if counter % 2 == 0:
                                print(tt_line, tt_over_odds, tt_under_odds)
                                away_tt_line, away_tt_over_odds, away_tt_under_odds = tt_line, tt_over_odds, tt_under_odds
                            else:
                                print(tt_line, tt_over_odds, tt_under_odds)
                                home_tt_line, home_tt_over_odds, home_tt_under_odds = tt_line, tt_over_odds, tt_under_odds

                            counter += 1

                        # print(f'AWAY TEAM TOTAL: o{away_tt_line} @ {away_tt_over_odds} // u{away_tt_line} @ {away_tt_under_odds}')

                        # print(f'HOME TEAM TOTAL: o{home_tt_line} @ {home_tt_over_odds} // u{home_tt_line} @ {home_tt_under_odds}')

                        # FOR TESTING
                        return

                        # CONNECT TO THE POSTGRESQL SERVER
                        conn = psycopg2.connect(
                            host="localhost", database="mlb_data", user="postgres", password="")
                        # CREATE A CURSOR
                        cur = conn.cursor()

                        try:
                            cur.execute("""
                                INSERT INTO odds (odds_id, data_updated_date, away_tt_total, away_tt_under_odds, away_tt_over_odds, home_tt_total, home_tt_under_odds, home_tt_over_odds)
                                VALUES (%s, %s, NULLIF(%s,''), NULLIF(%s,''), NULLIF(%s,''), NULLIF(%s,''), NULLIF(%s,''), NULLIF(%s,''))
                                ON CONFLICT (odds_id)
                                DO UPDATE SET
                                    (odds_id, data_updated_date, away_tt_total, away_tt_under_odds,
                                     away_tt_over_odds, home_tt_line, home_tt_under_odds, home_tt_over_odds)
                                    = (EXCLUDED.odds_id, EXCLUDED.data_updated_date, EXCLUDED.away_tt_total, EXCLUDED.away_tt_under_odds, EXCLUDED.away_tt_over_odds,EXCLUDED.home_tt_total,EXCLUDED.home_tt_under_odds,EXCLUDED.home_tt_over_odds)
                                """,
                                        (int(someID), current_timestamp, away_tt_line, away_tt_under_odds, away_tt_over_odds, home_tt_line, home_tt_under_odds, home_tt_over_odds))
                            # conn.commit()
                        # IF UNKNOWN ERROR OCCURS, PRINT RESULTING ERROR
                        except (Exception, psycopg2.DatabaseError) as error:
                            print(
                                f'ERROR IN GET getGameOdds FUNCTION [team total lines]:\n{error}')
                        finally:
                            if conn is not None:
                                conn.close()

# FUNCTION THAT SCRAPES AND UPDATES DATABASE WITH F5 ODDS (RUNLINE, TOTALS, MONEYLINE)


def get_F5_odds():
    # FOR F5 LINES (RUN LINE, TOTALS, MONEYLINE)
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
                            conn = psycopg2.connect(
                                host="localhost", database="mlb_data", user="postgres", password="")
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

# FUNCTION THAT SCRAPES AND UPDATES THE DATABASE WITH F5 TEAM TOTALS (OVER/UNDERS)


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
                            conn = psycopg2.connect(
                                host="localhost", database="mlb_data", user="postgres", password="")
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

# -------- END OF HELPER FUNCTIONS FOR GETTING ODDS DATA FROM DK WEBSITE -------- #

#! ----- START OF PRIMARY FUNCTIONS -----

# function: SEARCHES PAST GAMES FROM API CALL TO MLB STATS (OPTIONAL PARAMETERS SETS DATA COLLECTION DATE START)
# * 0 PARAMETERS: CHECK YESTERDAY'S GAMES
# * 1 PARAMETERS: CHECK THE GIVEN DATE'S GAMES
# * 2 PARAMETERS: CHECK GAMES BETWEEN THE PARAMETERS (INCLUSIVE)


def searchPastGames(searchFromDate=None, searchToDate=None):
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
        gameID, awayID, homeID, venueID, seasonID, game_attendance, gameTemperature, gameLink, gameWeather, is_doubleheader = 0, 0, 0, 0, 0, 0, 0, '', '', False

        daGames = thing.get('games')
        for i in daGames:
            # IF A GIVEN GAME'S STATUS IS FINAL
            if i.get('status').get('statusCode') == 'F':
                gameCounter += 1

                gameID = int(i.get('gamePk'))
                awayID = int(i.get('teams').get('away').get('team').get('id'))
                homeID = int(i.get('teams').get('home').get('team').get('id'))
                venueID = int(i.get('venue').get('id'))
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

                tempTuple = (gameID, seasonID, homeID, awayID, scheduleDate, actualDate, is_doubleheader, venueID, game_attendance, gameWeather, gameTemperature),
                gamesTuple += tempTuple

    # CONNECT TO THE POSTGRESQL SERVER
    conn = psycopg2.connect(
        host="localhost", database="mlb", user="postgres", password="tito")
    # CREATE A CURSOR
    cur = conn.cursor()

    insertManySQL = """
        INSERT INTO games
        (game_id, season_id, home_team_id, away_team_id, scheduled_date, actual_date, is_doubleheader, venue, attendance, weather, temperature_f)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (game_id) DO UPDATE SET 
        game_id = EXCLUDED.game_id, season_id = EXCLUDED.season_id, home_team_id = EXCLUDED.home_team_id, away_team_id = EXCLUDED.away_team_id, scheduled_date = EXCLUDED.scheduled_date, actual_date = EXCLUDED.actual_date, is_doubleheader = EXCLUDED.is_doubleheader, venue = EXCLUDED.venue, attendance = EXCLUDED.attendance, weather = EXCLUDED.weather, temperature_f = EXCLUDED.temperature_f
        """
    try:
        # Executing the SQL statement with the data
        cur.executemany(insertManySQL, gamesTuple)
        conn.commit()

    except (Exception, psycopg2.DatabaseError) as error:
        print(f'ERROR IN GET YESTERDAY GAMES FUNCTION:\n{error}')
    finally:
        if conn is not None:
            cur.close()
            conn.close()
            print(f'{gameCounter} GAMES SCRAPED AND ADDED TO DATABASE')
            return gameIDs


def searchFutureGame():
    url1 = 'https://statsapi.mlb.com/api/v1/schedule/games/?sportId=1&startDate='
    url2 = '&endDate='

    rightNow = dt.today()
    rightNowHR = rightNow.hour

    # FIGURE THIS SHIT OUT
    if rightNowHR > 0 and rightNowHR < 8:
        searchDate = dt.today()
        searchDate = searchDate.strftime('%Y-%m-%d')
    else:
        searchDate = dt.today() + timedelta(days=1)
        searchDate = searchDate.strftime('%Y-%m-%d')

    url = url1 + searchDate + url2 + searchDate
    response = rq.request("GET", url).json()
    allGames = response.get('dates')[0].get('games')
    fromZone = tz.gettz('UTC')
    numGames = 0

    # CALL HELPER FUNCTION THAT WILL GET FUTURE GAME ODDS ON DK AND RETURN DICT FULL OF IDS
    dkGameDict = getDKGameIDS()

    for game in allGames:
        if game.get('gamePk') != None and game.get('link') != None:
            # IF A GIVEN GAME IS SCHEDULED
            if game.get('status').get('statusCode') == 'S':
                numGames += 1

                # GET DATA FROM THE MLB TO BE INSERTED INTO THE 'games' DATABASE
                mlbGameID = int(game.get('gamePk'))
                awayTeamID = int(game.get('teams').get(
                    'away').get('team').get('id'))
                homeTeamID = int(game.get('teams').get(
                    'home').get('team').get('id'))
                venueID = int(game.get('venue').get('id'))

                # THE FOLLOWING USED FOR FORMATTING GAMETIME TIMESTAMP CORRECTLY FOR DATABASE (UTC)
                scheduledGameTimeUTC = str(game.get('gameDate'))
                scheduledGameTimeUTC = str(scheduledGameTimeUTC).replace(
                    'Z', '').replace('T', ' ')
                scheduledGameTimeUTC = dt.strptime(
                    scheduledGameTimeUTC, '%Y-%m-%d %H:%M:%S')
                scheduledGameTimeUTC = scheduledGameTimeUTC.replace(
                    tzinfo=fromZone)

                # SET SEASON TO CURRENT YEAR AND POSTSEASON TO FALSE
                seasonID = int(scheduledGameTimeUTC.year)
                isPostSeason = False

                # LOOP THROUGH DICTIONARY CONTAINING TEAMS AND DATE FOR A GIVEN GAME
                for dkGameID, dkGameVals in dkGameDict.items():
                    # print(dkGameID, dkGameVals)
                    DK_ID_dict = []
                    for v in dkGameDict[dkGameID].values():
                        DK_ID_dict.append(v)
                    # CHECK TO SEE IF 1ST & 2ND ELEMENTS MATCH THE AWAY AND HOME TEAMS
                    if DK_ID_dict[0] is awayTeamID and DK_ID_dict[1] is homeTeamID:
                        print(f'{DK_ID_dict[0]} vs {DK_ID_dict[1]}')
                        print(
                            f'{scheduledGameTimeUTC.date()} vs {DK_ID_dict[2].date()}')

                        # THEN CHECK TO MAKE SURE THAT GAME START DATE/TIME MATCH
                        if scheduledGameTimeUTC.date() == DK_ID_dict[2].date():
                            insertQuery = "INSERT INTO game (game_id, venue_id, away_team_id, home_team_id, season_id, scheduled_date, is_postseason) VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (game_id) DO UPDATE SET game_id=EXCLUDED.game_id, venue_id=EXCLUDED.venue_id, away_team_id=EXCLUDED.away_team_id, home_team_id=EXCLUDED.home_team_id, season_id=EXCLUDED.season_id, scheduled_date=EXCLUDED.scheduled_date, is_postseason=EXCLUDED.is_postseason"

                            stupidData = (mlbGameID, venueID, awayTeamID, homeTeamID,
                                          seasonID, scheduledGameTimeUTC, isPostSeason)

                            # CONNECT TO THE POSTGRESQL SERVER
                            conn = psycopg2.connect(
                                host="localhost", database="mlb_data", user="postgres", password="")
                            # CREATE A CURSOR
                            cur = conn.cursor()

                            try:
                                cur.execute(insertQuery, stupidData)
                                conn.commit()

                            # IF UNKNOWN ERROR OCCURS, PRINT RESULTING ERROR
                            except (Exception, psycopg2.DatabaseError) as error:
                                print(
                                    f'ERROR INSERTING INTO game TABLE (FUTURE GAME FUNC):\n{error}')
                            finally:
                                if conn is not None:
                                    cur.close()
                                    conn.close()
                                    testGetGameOdds(dkGameID, mlbGameID)
                                    break

    print(f'THERE ARE {numGames} GAMES ON {searchDate} FOUND ON THE MLB API')
    print(f'THERE ARE {len(dkGameDict)} GAMES FOUND ON THE DK API')

# function: Reads JSON file with yearly mlb schedule, adds to DB


def getUpcomingGames():
    """Summary:
    PRIMARY FUNCTION THAT ITERATES THROUGH EACH GAME OF THE SEASON AND CALLS THE HELPER FUNCTIONS TO GET MORE IN DEPTH DATA
    """

    with open('json_data/2024_mlb_season.json', 'r', encoding='utf-8') as mlbData:
        data = json.load(mlbData)
        regSeasonDayLength = len(data.get('dates'))
        # SET TIMEZONE AS UTC (FROM PULLED DATA)
        fromZone = tz.gettz('UTC')
        dayCounter, totalGameCounter, allGamesTuple = 0, 0, ()

        for day in range(regSeasonDayLength):
            dayCounter += 1
            perDayGamesTuple = ()
            # ITERATE THROUGH EACH GAME PLAYED PER DAY
            bunkLoop = data.get('dates')[day]
            gameDate, numGames = bunkLoop.get('date'), bunkLoop.get('totalGames')

            print(f'\n---------- THERE ARE {numGames} GAMES ON {gameDate} ----------\n')

            # ITERATE THROUGH EACH GAME PLAYED ON A GIVEN DAY
            for game in range(numGames):
                totalGameCounter += 1

                # GET INDIVIDUAL DICTS FOR EACH GAME
                perDayGameDict = bunkLoop.get('games')[game]

                if perDayGameDict.get('gamePk') is not None and perDayGameDict.get('link') is not None:
                    actualGameTimeUTC, is_doubleheader = '', False
                    gameID = perDayGameDict.get('gamePk')
                    awayTeamID = perDayGameDict.get('teams').get('away').get('team').get('id')
                    homeTeamID = perDayGameDict.get('teams').get('home').get('team').get('id')
                    venueID = perDayGameDict.get('venue').get('id')
                    tDH = perDayGameDict.get('doubleHeader')
                    if tDH == 'Y':
                        is_doubleheader = True
                    seasonID = perDayGameDict.get('seasonDisplay')

                    # THE FOLLOWING USED FOR FORMATTING GAMETIME TIMESTAMP CORRECTLY FOR DATABASE (UTC)
                    scheduledGameTimeUTC = str(perDayGameDict.get('gameDate'))
                    scheduledGameTimeUTC = str(scheduledGameTimeUTC).replace('Z', '').replace('T', ' ')
                    scheduledGameTimeUTC = dt.strptime(scheduledGameTimeUTC, '%Y-%m-%d %H:%M:%S')
                    scheduledGameTimeUTC = scheduledGameTimeUTC.replace(tzinfo=fromZone)

                    if perDayGameDict.get('rescheduleDate') is not None:
                        actualGameTimeUTC = str(perDayGameDict.get('rescheduleDate'))
                        actualGameTimeUTC = str(actualGameTimeUTC).replace('Z', '').replace('T', ' ')
                        actualGameTimeUTC = dt.strptime(actualGameTimeUTC, '%Y-%m-%d %H:%M:%S')
                        actualGameTimeUTC = actualGameTimeUTC.replace(tzinfo=fromZone)
                    else:
                        actualGameTimeUTC = scheduledGameTimeUTC

                    tempTuple = (gameID, seasonID, homeTeamID, awayTeamID, scheduledGameTimeUTC, actualGameTimeUTC, is_doubleheader, venueID),
                    perDayGamesTuple += tempTuple
                    # print(tempTuple)

            # ! THIS INDENT FOR EACH DAY
            allGamesTuple += perDayGamesTuple

        gamesLen = len(allGamesTuple)
        # pp.pprint(allGamesTuple)

        # CONNECT TO THE POSTGRESQL SERVER
        conn = psycopg2.connect(
            host="localhost", database="mlb", user="postgres", password="tito")
        # CREATE A CURSOR
        cur = conn.cursor()

        insertManySQL = """
            INSERT INTO games
            (game_id, season_id, home_team_id, away_team_id, scheduled_date, actual_date, is_doubleheader, venue)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (game_id) DO UPDATE SET 
            game_id = EXCLUDED.game_id, season_id = EXCLUDED.season_id, home_team_id = EXCLUDED.home_team_id, away_team_id = EXCLUDED.away_team_id, scheduled_date = EXCLUDED.scheduled_date, actual_date = EXCLUDED.actual_date, is_doubleheader = EXCLUDED.is_doubleheader, venue = EXCLUDED.venue
            """
        try:
            # Executing the SQL statement with the data
            cur.executemany(insertManySQL, allGamesTuple)
            conn.commit()

        except (Exception, psycopg2.DatabaseError) as error:
            print(f'ERROR IN GET FUTURE GAMES FUNCTION:\n{error}')
        finally:
            if conn is not None:
                cur.close()
                conn.close()
                print(f'{gamesLen} GAMES SCRAPED AND ADDED TO DATABASE')

#! -----END OF PRIMARY FUNCTIONS -----


def main():
    # getWholeSeason()
    # getDKGameIDS()
    """ ODDS FUNCTIONS WORKING AS INTENDED FOR NOW """
    # get_game_odds()
    # get_F5_tt_lines()
    # get_F5_odds()

    rightNow = dt.today()
    rnYR, rnM, rnD = str(rightNow.year), str(rightNow.month), str(rightNow.day)
    if len(rnM) == 1:
        rnM = '0'+rnM
    if len(rnD) == 1:
        rnD = '0'+rnD

    rnDateString = rnYR+'-'+rnM+'-'+rnD
    print(rnDateString)
    # RETURNS: ARRAY FULL OF MLB GAME IDS
    bunchofIDS = searchPastGames('2024-03-28', rnDateString)

    # getUpcomingGames()

    for thing in bunchofIDS:
        getGameBoxScore(thing)
        # getAllPlayersInfo(thing)

    # searchPastGames('2023-08-06', '2023-08-21')
    # searchFutureGame()


if __name__ == '__main__':
    main()
else:
    print('OOPSIE SOMETHING BAD HAPPENED!')
