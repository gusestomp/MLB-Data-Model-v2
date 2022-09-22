import requests
from requests_html import HTMLSession
from requests_html import AsyncHTMLSession
from bs4 import BeautifulSoup
import pprint as pp
import sys
import json
import pandas as pd
import datetime as dt
from datetime import datetime, timedelta, timezone
import time
from pytz import timezone
import pytz
from dateutil import tz, parser
from dateutil.tz import gettz
import psycopg2
from psycopg2 import Error
from psycopg2.extras import execute_values
from psycopg2.extensions import AsIs


# HELPER FUNCTION WHICH TAKES IN A TEAM'S FULL NAME AND RETURNS THE ABBREVIATED FORM
def abbrTeamName(team):
	teamAbbrDict = {'Diamondbacks':'ARI','Braves':'ATL','Orioles':'BAL','Red Sox':'BOS','Cubs':'CHC','White Sox':'CHW','Reds':'CIN','Guardians':'CLE','Rockies':'COL','Tigers':'DET','Marlins':'FLA','Astros':'HOU','Royals':'KC','Angels':'LAA','Dodgers':'LAD','Brewers':'MIL','Twins':'MIN','Mets':'NYM','Yankees':'NYY','Athletics':'OAK','Phillies':'PHI','Pirates':'PIT','Padres':'SD','Giants':'SF','Mariners':'SEA','Cardinals':'STL','Rays':'TB','Rangers':'TEX','Blue Jays':'TOR','Nationals':'WSH', 'White':'CHW', 'Red':'BOS', 'CWS': 'CHW'}

	for name,abbr in teamAbbrDict.items():
		team = team.replace(name, abbr)
	return team

# HELPER FUNCTION THAT GETS THE END PART FROM A ESPN LINK 
def getESPNGameID(gameURL):
	return gameURL.rsplit('/', 1)[-1]

# HELPER FUNCTION THAT CHECKS THE CURRENT TIME TO DETERMINE WHAT DAY TO CHECK MLB GAMES FOR
def search_next_day():
	current_time = datetime.now()
	if current_time.minute < 10:
		print(f'The current time is {abs(12-current_time.hour)}:0{current_time.minute}')
	else:
		print(f'The current time is {abs(12-current_time.hour)}:{current_time.minute}')
	
	# AFTER MIDNIGHT AND BEFORE 9AM
	if current_time.hour >= 0 and current_time.hour <= 8:
		return False
	# AFTER 9AM AND BEFORE 11PM
	elif current_time.hour >= 9 and current_time.hour < 23:
		return True
	# AFTER 11PM AND BEFORE 11:59PM 
	elif current_time.hour == 23 and current_time.minute <= 59:
		return True
	else:
		print('IM NOT SURE WHAT TIME IT IS LMAO!')


# HELPER FUNCTION THAT MATCHES ESPN & DRAFTKINGS GAME ID'S TOGETHER, AND RETURNS CORRESPONDING ESPN GAME ID
def find_dict_id(gameDict, awayT, homeT, gameTime):
	for key, val in gameDict.items():
		if val['away'] == awayT and val['home'] == homeT and val['game_start'] == gameTime:
			return key
	return None

# FUNCTION THAT SCRAPES ESPN WEBSITE TO GET FUTURE MLB GAMES AND INSERT INTO DATABASE.
# RETURNS A DICTIONARY FULL OF GAME ID'S : AWAY,HOME TEAMS FOR ODDS LOOKUP
def getSchedules():
	gameDateTime, awayTeam, homeTeam = '','',''
	gameIDList=[]
	baseURL = 'https://www.espn.com/mlb/scoreboard/_/date/'
	today = dt.date.today()

	# CALL HELPER FUNCTION TO DETERMINE IF SEARCHING FOR CURRENT DAY OR TOMORROW 
	day_check = search_next_day()
	if day_check == True:
		tomorrow = today + timedelta(days=1)
	else:
		tomorrow = today

	# SET DATETIME FORMATTING FOR THE DATABASE
	gameStartDate = tomorrow.strftime("%-m/%-d/%Y")
	# SET DATETIEM FORMATTING FOR WEB SCRAPING
	urlFormattedDate = tomorrow.strftime("%Y%m%d")
	newURL = baseURL + urlFormattedDate
	# CREATE HTML SESSION INSTANCE
	session = HTMLSession()
	# CREATE HTML SESSION AT THE FOLLOWING WEBSITE
	r = session.get(newURL)
	# LOAD JAVASCRIPT ON PAGE
	r.html.render()
	# FINDS EVERY GAME'S START TIME FROM WEBPAGE
	gameTimes = r.html.find('.ScoreboardScoreCell__Time')
	# FINDS EVERY GAME'S PARTICIPATING TEAMS
	gameTeams = r.html.find('.ScoreCell__TeamName--shortDisplayName')
	# FINDS EVERY GAMECAST BUTTON WITH GAMEID LINK
	tempIDs = r.html.find('a.AnchorLink.Button')
	gameID_dict = {}

	# ITERATE THROUGH EACH LINK WITH GAMEID
	for thing in tempIDs:
		# GET THE LINK 
		t2 = thing.absolute_links
		# GET THE SINGLE ELEMENT FROM THE SERIES
		idLink = t2.pop()
		idLink = getESPNGameID(idLink)
		gameIDList.append(idLink)

	numGames=0
	games_list=[]
	# ITERATE THROUGH EACH GAME AND FINDS THE 2 TEAMS PLAYING IN THE GAME
	for gameTime, gID in zip(gameTimes,gameIDList):
		numGames+=1
		# GET START TIME AS STRING AND COMBINE WITH GAME DATE
		gameStartTime = gameTime.text
		comboDateTime = gameStartDate + " " + gameStartTime

		# CREATE DATETIME OBJECT WITH FORMAT: 1/11/2000 23:01
		gameDateTime = parser.parse(comboDateTime)

		# GET NAMES OF AWAY AND HOME TEAM AS STRING
		awayTeam, homeTeam = gameTeams[0].text, gameTeams[1].text
		
		# DELETE THE 2 TEAMS FROM THE LIST FOR PROPER ITERATION
		del gameTeams[:2]
		
		# CALLS FUNCTION WHICH ABBREVIATES TEAM NAMES FOUND ON WEBPAGE  
		awayTeam, homeTeam = abbrTeamName(awayTeam), abbrTeamName(homeTeam)
		
		# CREATE NESTED DICT 
		gameID_dict[gID] = {'away':awayTeam,'home':homeTeam,'game_start':gameDateTime}

	print(f'THERE ARE {numGames} GAMES ON ESPN WEBSITE')
	return gameID_dict


# PARAMETERS: gameDict: NESTED DICTIONARY WITH game_id: {away, home, game_start_datetime: values}
# FUNCTION: SCRAPES DRAFTKINGS API TO GET EACH UPCOMING MLB GAME'S GAME_ID AND MATCHES IT UP WITH THE CORRESPONDING ESPN GAME_ID 
# UPDATES THE DATABASE WITH GAME INFORMATION
def get_DK_eventIDs(gameDict):
	url = "https://sportsbook-us-co.draftkings.com//sites/US-CO-SB/api/v5/eventgroups/84240?format=json"
	response = requests.request("GET", url).json()
	gameGroups = response.get('eventGroup').get('events')
	numGames=0

	# CONNECT TO THE POSTGRESQL SERVER
	conn = psycopg2.connect(host="localhost", database="mlb_stuff", user="postgres", password="")
	# CREATE A CURSOR
	cur = conn.cursor()

	try:
		# FOR EACH MLB GAME ON DRAFTKING'S WEBSITE
		for event in gameGroups:
			numGames+=1
			# GET A DATA FROM A GAME FROM DRAFTKINGS GAME DATA 
			alt_id = int(event.get('eventId'))
			gameStatus = event.get('eventStatus')
			gameDate = event.get('startDate')
			awayTeam, homeTeam = abbrTeamName(event.get('teamShortName1')), abbrTeamName(event.get('teamShortName2'))

			# CREATE DATETIME OBJECT WITH FORMAT: 1/11/2000 23:01
			gameDT = parser.parse(gameDate)
			denverTimeZone = pytz.timezone('America/Denver')
			gameDT = gameDT.astimezone(denverTimeZone)
			gameDT = gameDT.replace(tzinfo=None)
			
			# CALLS HELPER FUNCTION WHICH FINDS AND RETURNS THE CORRESPONDING  ESPN GAME ID
			gID = find_dict_id(gameDict, awayTeam, homeTeam, gameDT)
			# IF GAME ID IS NOT FOUND, SKIP CURRENT LOOP 
			if gID == None:
				continue

			# INSERTS DK GAME ID INTO THE GAME_ODDS TABLE
			cur.execute("""
				INSERT INTO game_odds (game_id)
				VALUES (%s) ON CONFLICT (game_id) DO NOTHING;
				""",
				(alt_id,))
			conn.commit()
			

			# INSERT ALL GAME DATA INTO THE 'games' TABLE WITH DK ALT_ID 
			cur.execute("""
				INSERT INTO games (game_id, alt_id, game_date_time, away_team, home_team)
				VALUES (%s, %s, %s, %s, %s) ON CONFLICT (game_id) DO NOTHING;
				""",
				(gID, alt_id, gameDT, awayTeam, homeTeam,))
			# EXECUTE THE PRIOR STATEMENT
			conn.commit()

	# IF UNKNOWN ERROR OCCURS, PRINT RESULTING ERROR
	except (Exception, psycopg2.DatabaseError) as error:
		print(f'THE FUCKING ERROR IS: {error}')
	# WHEN FINISHED, CLOSE PSQL CONNECTION AND RETURN DICT CONTAINING TOMORROWS GAMES DATA
	finally:
		if conn is not None:
			conn.close()
			print(f'THERE ARE {numGames} GAMES ON DRAFTKINGS WEBSITE')
			return gameDict
			


# FUNCTION THAT SCRAPES DRAFTKINGS WEBSITE TO GET LINES AND ODDS FOR FULL GAME AND PLACES THE DATA INTO THE game_odds TABLE 
def get_game_odds():
	url = "https://sportsbook-us-co.draftkings.com//sites/US-CO-SB/api/v5/eventgroups/84240?format=json"
	response = requests.request("GET", url).json()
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
						# LOOPS THROUGH EACH LISTED GAME'S SUB-ATTRIBUTES 
						for gameLines in lines:
							awayML,homeML,awayRL,homeRL,awayRLodds,homeRLodds,totalNum,overOdds,underOdds='','','','','','','','',''
							someID = str(gameLines.get('eventId'))
							subLines = gameLines.get('outcomes')
							betType = str(gameLines.get('label'))
							# CONNECT TO THE POSTGRESQL SERVER
							conn = psycopg2.connect(host="localhost", database="mlb_stuff", user="postgres", password="")
							# CREATE A CURSOR
							cur = conn.cursor()

							try:
								# ------------------------------------- RUNLINE -------------------------------------
								if betType == 'Run Line':
									# SEPARATE THE DATA BY AWAY AND HOME
									for i, thing in enumerate(subLines):
										# AWAY RUNLINE DATA
										if i == 0:
											for k,v in thing.items():
												if k == 'line':
													awayRL = v
												elif k == 'oddsAmerican':
													awayRLodds = v
										# HOME RUNLINE DATA
										else:
											for k,v in thing.items():
												if k == 'line':
													homeRL = v
												elif k == 'oddsAmerican':
													homeRLodds = v
									# ADD TO DATABASE
									cur.execute("""
										UPDATE game_odds
										SET away_runline = (%s),
											home_runline = (%s),
											away_runline_odds = (%s), 
											home_runline_odds = (%s)
										WHERE game_id = (%s)
										""",(awayRL, homeRL, awayRLodds, homeRLodds, someID,))
									conn.commit()

								# ------------------------------------- GAME TOTALS -------------------------------------
								elif betType == 'Total':
									# SEPARATE THE DATA BY OVER AND UNDER
									for i, thing in enumerate(subLines):
										# FIRST ITERATION -- OVER DATA
										if i == 0:
											for k,v in thing.items():
												if k == 'line':
													totalNum = v
												elif k == 'oddsAmerican':
													overOdds = v
										# SECOND ITERATION -- UNDER DATA
										else:
											for k,v in thing.items():
												if k == 'line':
													if totalNum != v:
														print('BIG PROBLEM, FULL GAME TOTALS DO NOT MATCH')
												elif k == 'oddsAmerican':
													underOdds = v
									# ADD TO DATABASE
									cur.execute("""
										UPDATE game_odds
										SET point_total = (%s),
											over_total_odds = (%s),
											under_total_odds = (%s)
										WHERE game_id = (%s)
										""",(totalNum,overOdds,underOdds,someID,))
									conn.commit()

								# ------------------------------------- MONEYLINE -------------------------------------
								elif betType == 'Moneyline':
									# SEPARATE THE DATA BY AWAY AND HOME
									for i, thing in enumerate(subLines):
										# AWAY MONEYLINE DATA
										if i == 0:
											for k,v in thing.items():
												if k == 'oddsAmerican':
													awayML = v
										# HOME MONEYLINE DATA
										else:
											for k,v in thing.items():
												if k == 'oddsAmerican':
													homeML = v
									# ADD TO DATABASE
									cur.execute("""
										UPDATE game_odds
										SET away_ml = (%s),
											home_ml = (%s)
										WHERE game_id = (%s)
										""",(awayML, homeML, someID,))
									conn.commit()
								# FAILSAFE FOR WHEN SOMETHING GOES BAD
								else: 
									print('FOR SOME REASON NOT RUNLINE, TOTAL OR MONEYLINE BET TYPE!!')

							# IF UNKNOWN ERROR OCCURS, PRINT RESULTING ERROR
							except (Exception, psycopg2.DatabaseError) as error:
								print(f'THE FUCKING ERROR IS: {error}')
							# WHEN FINISHED, CLOSE PSQL CONNECTION AND RETURN DICT CONTAINING TOMORROWS GAMES DATA
							finally:
								if conn is not None:
									conn.close()

"""
DK API SUB-CATEGORY ID'S
FULL GAME LINES: 84240
1st 5 Innings: 6459
1st Inning Total Runs: 11376
Team Total Runs - 1st Five Innings: 6835 
"""
def get_F5_odds():
	# FOR F5 LINES (RUN LINE, TOTALS, MONEYLINE)
	"""
	url = 'https://sportsbook-us-co.draftkings.com//sites/US-CO-SB/api/v5/eventgroups/84240/categories/729/subcategories/6459?format=json'
	response1 = requests.request("GET", url).json()
	f5_event_groupings = response1.get('eventGroup').get('offerCategories')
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
							subLines = gameLines.get('outcomes')
							pp.pprint(subLines)
	"""

	# USED FOR F5 TEAM TOTAL LINES
	url = 'https://sportsbook-us-co.draftkings.com//sites/US-CO-SB/api/v5/eventgroups/84240/categories/729/subcategories/6835?format=json'
	response2 = requests.request("GET", url).json()
	f5_tt_event_groupings = response2.get('eventGroup').get('offerCategories')
	# FOR F5 TEAM TOTALS
	for event in f5_tt_event_groupings:
		group = str(event.get('name'))
		if group == "Innings":
			subGroup = event.get('offerSubcategoryDescriptors')
			for subEvent in subGroup:
				games = str(subEvent.get('name'))
				if games == "Team Total Runs - 1st 5 Innings":
					subGames = subEvent.get('offerSubcategory').get('offers')
					# NUMEROUS NESTED ARRAY WITH ALL MLB GAMES IN THE DAY 
					for lines in subGames:
						counter=0
						# AN ARRAY CONTAINING 2 DICTIONARIES (OVER || UNDER)
						for gameLines in lines:
							F5ttLine,F5ttOverOdds,F5ttUnderOdds='','',''
							someID = str(gameLines.get('eventId'))
							subLines = gameLines.get('outcomes')
							# SPLIT UP THE DICTIONARIES BETWEEN OVER AND UNDERS
							for i, thing in enumerate(subLines):
								# FIRST ITERATION -- OVERS
								if i==0:
									for k,v in thing.items():
										if k == 'line':
											F5ttLine = v 
										elif k == 'oddsAmerican':
											F5ttOverOdds = v 
								# SECOND ITERATION -- UNDERS
								else:
									for k,v in thing.items():
										if k == 'line':
											if F5ttLine != v:
												print('BIG PROBLEM! F5 TEAM TOTAL LINE NOT THE SAME')
										elif k == 'oddsAmerican':
											F5ttUnderOdds = v 
							
							# CONNECT TO THE POSTGRESQL SERVER
							conn = psycopg2.connect(host="localhost", database="mlb_stuff", user="postgres", password="")
							# CREATE A CURSOR
							cur = conn.cursor()

							# CHECKS TO SEE IF DATA IS FOR AWAY OR HOME TEAM, THEN UPDATES DATABASE ACCORDINGLY
							if counter % 2 == 0:
								cur.execute("""
									UPDATE game_odds
									SET away_f5_tt_total = (%s),
										away_f5_tt_under_odds = (%s),
										away_f5_tt_over_odds = (%s)
									WHERE game_id = (%s)
									""",(F5ttLine, F5ttUnderOdds, F5ttOverOdds, someID,))
								conn.commit()
							else:
								cur.execute("""
									UPDATE game_odds
									SET home_f5_tt_total = (%s),
										home_f5_tt_under_odds = (%s),
										home_f5_tt_over_odds = (%s)
									WHERE game_id = (%s)
									""",(F5ttLine, F5ttUnderOdds, F5ttOverOdds, someID,))
								conn.commit()
							counter+=1
								

def main():
	boxscoreLinks = []
	full_game_odds_list = []


	somethingCool = getSchedules()
	get_DK_eventIDs(somethingCool)
	get_game_odds()
	get_F5_odds()

	print('MAIN FUNCTION DONE RUNNING!')

main()
