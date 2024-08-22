// server.js
"use strict";

const HOST = "0.0.0.0";

const express = require("express");
const { Client } = require("pg");
// Get database config from file
const db_config = require("./db_config");
const app = express();

// Fetches all players with corresponding stats
app.get("/api/players", async (req, res) => {
  const client = new Client(db_config);
  try {
    await client.connect();

    const query = `
      SELECT * FROM players;
    `;

    const result = await client.query(query);
    res.json(result.rows);
  } catch (error) {
    console.error("Error fetching players!\n", error);
    res.status(500).json({ error: "Error fetching players" });
  } finally {
    await client.end();
  }
});

// Fetches all teams with corresponding wins and losses
app.get("/api/teams", async (req, res) => {
  const client = new Client(db_config);
  try {
    await client.connect();

    const query = `
      SELECT 
      l.league_name, 
      t.team_id, 
      t.team_name, 
      d.division_name,
      SUM(
        CASE 
          WHEN g.game_status = 'F' AND g.home_team_id = t.team_id AND g.home_runs_scored > g.away_runs_scored THEN 1 ELSE 0 
        END 
        + CASE 
          WHEN g.game_status = 'F' AND g.away_team_id = t.team_id AND g.away_runs_scored > g.home_runs_scored THEN 1 ELSE 0 END) AS wins,
      SUM(CASE WHEN g.game_status = 'F' AND g.home_team_id = t.team_id AND g.home_runs_scored < g.away_runs_scored THEN 1 ELSE 0 END 
        + CASE WHEN g.game_status = 'F' AND g.away_team_id = t.team_id AND g.away_runs_scored < g.home_runs_scored THEN 1 ELSE 0 END) AS losses
      FROM teams t
      JOIN divisions d ON t.division_id = d.division_id
      JOIN leagues l ON d.league_id = l.league_id
      LEFT JOIN games g ON t.team_id = g.home_team_id OR t.team_id = g.away_team_id
      GROUP BY l.league_name, t.team_id, t.team_name, d.division_id
      ORDER BY l.league_name, t.team_name;
    `;

    const result = await client.query(query);
    res.json(result.rows);
  } catch (error) {
    console.error("Error fetching teams!\n", error);
    res.status(500).json({ error: "Error fetching teams" });
  } finally {
    await client.end();
  }
});

app.get("/api/games", async (req, res) => {
  const client = new Client(db_config);
  const date = req.query.date; // Get the date from the query parameters
  try {
    await client.connect();
    const query = `
      SELECT g.game_id,
       o.odds_id,
       g.game_status,
       TO_CHAR(g.scheduled_date AT TIME ZONE 'UTC' AT TIME ZONE 'America/Denver', 'YYYY-MM-DD') AS local_scheduled_date,
       TO_CHAR(g.scheduled_date AT TIME ZONE 'UTC' AT TIME ZONE 'America/Denver', 'HH24:MI:SS') AS local_scheduled_time,
       home_team.abbreviation                                                                   AS home_team_abbreviation,
       away_team.abbreviation                                                                   AS away_team_abbreviation,
       v.venue_id,
       v.venue_name,
       g.away_runs_scored,
       g.home_runs_scored,
       o.moneyline_away,
       o.moneyline_home,
       o.over_under,
       o.over_odds,
       o.under_odds,
       o.spread_away,
       o.spread_away_odds,
       o.spread_home,
       o.spread_home_odds,
       COUNT(b.inning_number) AS total_innings,
       JSON_AGG(
								       JSON_BUILD_OBJECT(
																       'inning_number', b.inning_number,
																       'home_team_runs', b.home_team_runs,
																       'away_team_runs', b.away_team_runs,
																       'home_team_hits', b.home_team_hits,
																       'away_team_hits', b.away_team_hits,
																       'home_team_errors', b.home_team_errors,
																       'away_team_errors', b.away_team_errors,
																       'home_left_on_base', b.home_left_on_base,
																       'away_left_on_base', b.away_left_on_base
								       ) ORDER BY b.inning_number
       )                                                                                        AS innings_data
FROM games g
	     JOIN teams home_team ON g.home_team_id = home_team.team_id
	     JOIN teams away_team ON g.away_team_id = away_team.team_id
	     JOIN venues v ON g.venue_id = v.venue_id
	     LEFT JOIN odds o ON g.game_id = o.game_id
	     LEFT JOIN box_scores b ON g.game_id = b.game_id
WHERE DATE(g.scheduled_date AT TIME ZONE 'UTC' AT TIME ZONE 'America/Denver') = $1
GROUP BY g.game_id, o.odds_id, g.game_status, home_team.abbreviation, away_team.abbreviation,
         v.venue_id, v.venue_name, g.away_runs_scored, g.home_runs_scored, o.moneyline_away,
         o.moneyline_home, o.over_under, o.over_odds, o.under_odds, o.spread_away,
         o.spread_away_odds, o.spread_home, o.spread_home_odds,
         g.scheduled_date
ORDER BY g.scheduled_date AT TIME ZONE 'UTC' AT TIME ZONE 'America/Denver' ASC;
    `;
    const result = await client.query(query, [date]);
    res.json({ count: result.rowCount, rows: result.rows });
  } catch (error) {
    console.error("Error fetching games\n!", error);
    res.status(500).json({ error: "Error fetching games" });
  } finally {
    await client.end();
  }
});

app.get("/api/pitchers", async (req, res) => {
  const client = new Client(db_config);
  try {
    await client.connect();

    const query = `
      SELECT * FROM players;
    `;

    const result = await client.query(query);
    res.json(result.rows);
  } catch (error) {
    console.error("Error fetching players!\n", error);
    res.status(500).json({ error: "Error fetching players" });
  } finally {
    await client.end();
  }
});

// THIS STARTS THE SERVER ON PORT 4000
const PORT = process.env.PORT || 4000;
app.listen(PORT, () => {
  console.log(`Server is running on port ${PORT}`);
});
