// server.js
"use strict";

const HOST = "0.0.0.0";

const express = require("express");
const { Client } = require("pg");
const app = express();

// Define PostgreSQL connection parameters
const dbConfig = {
  user: "postgres",
  host: "localhost",
  database: "mlb",
  password: "tito",
  port: 5432,
};
// const currentLocalDate = new Date();
// console.log(currentLocalDate.getTimezoneOffset());
// console.log(Intl.DateTimeFormat().resolvedOptions().timeZone);

// Route handler to fetch rows where scheduled_date matches today's date
app.get("/api/mlbdata", async (req, res) => {
  const client = new Client(dbConfig);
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
      g.venue,
      g.away_runs_scored,
      g.home_runs_scored,
      g.weather,
      g.temperature_f,
      g.attendance
      FROM games g
    JOIN teams home_team ON g.home_team_id = home_team.team_id
    JOIN teams away_team ON g.away_team_id = away_team.team_id
    WHERE DATE(g.scheduled_date AT TIME ZONE 'UTC' AT TIME ZONE 'America/Denver') = DATE(now() AT TIME ZONE 'America/Denver');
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
