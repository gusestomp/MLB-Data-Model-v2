// src/MLBData.js

import React, { useState, useEffect } from "react";

function MLBData() {
  const [data, setData] = useState([]);

  useEffect(() => {
    async function fetchData() {
      try {
        const response = await fetch("/api/mlbdata");
        if (!response.ok) {
          throw new Error("Network response was not ok");
        }
        const jsonData = await response.json();
        setData(jsonData.rows); // Assuming backend returns data in { rows: [] } format
      } catch (error) {
        console.error("Error fetching data:", error);
      }
    }

    fetchData();
  }, []);

  return (
    <div className="container p5-md">
      <div className="row">
        {data.length > 0 ? (
          data.map((item, index) => (
            <div className="col-sm-6" key={index}>
              <div className="card">
                <div className="card-header">{item.venue}</div>
                <div className="card-body bodyTest">
                  <h5 className="card-title">
                    {item.away_team_abbreviation} vs.{" "}
                    {item.home_team_abbreviation}
                  </h5>
                  <p className="card-text">
                    Scheduled for {item.local_scheduled_date} at{" "}
                    {item.local_scheduled_time}
                  </p>
                </div>
              </div>
            </div>
          ))
        ) : (
          <h4 className="center">
            There are unfortunately no MLB games to bet on today...
          </h4>
        )}
      </div>
    </div>
  );

  /*  
  return (
    <div>
      <h1>Game Data</h1>
      <p>Number of games today: {data.count}</p>
      <pre>{JSON.stringify(data.rows, null, 2)}</pre>
    </div>
  );

   return (
    <div className="container p5-md">
      <div className="row">
        {data.map((item, index) => (
          <div className="col-sm-6" key={index}>
            <div className="card">
              <div className="card-header">{item.venue}</div>
              <div className="card-body bodyTest">
                <h5 className="card-title">
                  {item.away_team_abbreviation} vs.{" "}
                  {item.home_team_abbreviation}
                </h5>
                <p className="card-text">
                  Scheduled for {item.local_scheduled_date} at{" "}
                  {item.local_scheduled_time}
                </p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  ); */
}

export default MLBData;
