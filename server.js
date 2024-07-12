// server.js
"use strict";

const HOST = "0.0.0.0";

const express = require("express");
const { Client } = require("pg");
// Get database config from file
const db_config = require("./db_config");
const app = express();

// Fetches all teams with corresponding wins and losses
app.get("/api/teams", async (req, res) => {
  const client = new Client(db_config);
  try {
    await client.connect();

    const query = `
      SELECT l.league_name, t.team_id, t.team_name, d.division_name,
      SUM(CASE WHEN g.home_team_id = t.team_id AND g.home_runs_scored > g.away_runs_scored THEN 1 ELSE 0 END 
        + CASE WHEN g.away_team_id = t.team_id AND g.away_runs_scored > g.home_runs_scored THEN 1 ELSE 0 END) AS wins,
      SUM(CASE WHEN g.home_team_id = t.team_id AND g.home_runs_scored < g.away_runs_scored THEN 1 ELSE 0 END 
        + CASE WHEN g.away_team_id = t.team_id AND g.away_runs_scored < g.home_runs_scored THEN 1 ELSE 0 END) AS losses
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
    console.error("Error executing query:", error);
    res.status(500).json({ error: "Error fetching data" });
  } finally {
    await client.end();
  }
});

// Fetches all games on today's date
app.get("/api/mlbdata", async (req, res) => {
  const client = new Client(db_config);
  try {
    // Connect to PostgreSQL
    await client.connect();

    // Construct the SQL query to select rows where scheduled_date matches today's date in MDT timezone
    const query = `
    SELECT
    TO_CHAR(g.scheduled_date AT TIME ZONE 'UTC' AT TIME ZONE 'America/Denver', 'YYYY-MM-DD') AS local_scheduled_date,
    TO_CHAR(g.scheduled_date AT TIME ZONE 'UTC' AT TIME ZONE 'America/Denver', 'HH24:MI:SS') AS local_scheduled_time,
      home_team.abbreviation AS home_team_abbreviation,
      away_team.abbreviation AS away_team_abbreviation,
      v.venue_id,
      v.venue_name,
      g.away_runs_scored,
      g.home_runs_scored,
      g.weather,
      g.temperature_f,
      g.attendance
    FROM games g
    JOIN teams home_team ON g.home_team_id = home_team.team_id
    JOIN teams away_team ON g.away_team_id = away_team.team_id
    JOIN venues v ON g.venue_id = v.venue_id
    WHERE DATE(g.scheduled_date AT TIME ZONE 'UTC' AT TIME ZONE 'America/Denver') = DATE(now() AT TIME ZONE 'America/Denver')
    ORDER BY g.scheduled_date AT TIME ZONE 'UTC' AT TIME ZONE 'America/Denver' ASC;
    `;

    // Execute the SQL query
    const result = await client.query(query);
    // Send the number of fetched rows and the fetched rows as the response
    res.json({ count: result.rowCount, rows: result.rows });
  } catch (error) {
    // Handle any errors that might occur during the connection or query execution
    console.error("Error executing query:", error);
    res.status(500).json({ error: "Error fetching data" });
  } finally {
    // Ensure that the PostgreSQL client connection is closed
    await client.end();
  }
});

// THIS STARTS THE SERVER ON PORT 4000
const PORT = process.env.PORT || 4000;
app.listen(PORT, () => {
  console.log(`Server is running on port ${PORT}`);
});
