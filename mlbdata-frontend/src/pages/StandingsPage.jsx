// src/pages/StandingsPage.jsx

import React, { useState, useEffect } from "react";
import { useParams } from "react-router-dom";
import "../styles/StandingsPage.css";

const StandingsPage = () => {
  const [teams, setTeams] = useState([]);
  const [sortConfigs, setSortConfigs] = useState({
    all: { key: null, direction: "asc" },
    American: { key: null, direction: "asc" },
    National: { key: null, direction: "asc" },
    "AL East": { key: null, direction: "asc" },
    "AL Central": { key: null, direction: "asc" },
    "AL West": { key: null, direction: "asc" },
    "NL East": { key: null, direction: "asc" },
    "NL Central": { key: null, direction: "asc" },
    "NL West": { key: null, direction: "asc" },
  });
  const [viewOption, setViewOption] = useState("all");
  // 'all', 'league', 'division'

  useEffect(() => {
    async function fetchTeams() {
      try {
        const response = await fetch("http://localhost:4000/api/teams");
        if (!response.ok) {
          throw new Error("Network response was not ok");
        }
        const data = await response.json();
        console.log("Fetched teams data:", data);
        setTeams(data);
      } catch (error) {
        console.error("Error fetching teams:", error);
      }
    }

    fetchTeams();
  }, []);

  const sortTable = (key, view) => {
    setSortConfigs((prevState) => {
      const direction =
        prevState[view].key === key && prevState[view].direction === "asc"
          ? "desc"
          : "asc";
      return { ...prevState, [view]: { key, direction } };
    });
  };

  const sortedTeams = (teamsToSort, sortConfig) => {
    const { key, direction } = sortConfig;
    if (key) {
      return [...teamsToSort].sort((a, b) => {
        if (a[key] < b[key]) {
          return direction === "asc" ? -1 : 1;
        }
        if (a[key] > b[key]) {
          return direction === "asc" ? 1 : -1;
        }
        return 0;
      });
    }
    return teamsToSort;
  };

  const handleViewChange = (event) => {
    setViewOption(event.target.value);
  };

  const renderTable = (teams, sortConfig, header) => {
    console.log(`Rendering table for: ${header}`);
    console.log(teams);
    return (
      <div className={header ? "league-table" : "division-table"}>
        {header && <h4 className="center-title">{header}</h4>}
        <table className="teams-table">
          <thead>
            <tr>
              <th
                className="tbl-header"
                onClick={() => sortTable("team_name", header || "all")}
              >
                Team
              </th>
              <th onClick={() => sortTable("wins", header || "all")}>Wins</th>
              <th onClick={() => sortTable("losses", header || "all")}>
                Losses
              </th>
            </tr>
          </thead>
          <tbody>
            {sortedTeams(teams, sortConfig).map((team) => (
              <tr key={team.team_id}>
                {/* <Link to={`/teams/${team.team_id}`}>
                  <td>{team.team_name}</td>
                </Link> */}
                <td>{team.wins}</td>
                <td>{team.losses}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  };

  const divisionNames = {
    "AL East": { league: "American", division: "East" },
    "AL Central": { league: "American", division: "Central" },
    "AL West": { league: "American", division: "West" },
    "NL East": { league: "National", division: "East" },
    "NL Central": { league: "National", division: "Central" },
    "NL West": { league: "National", division: "West" },
  };

  return (
    <div className="teams-page">
      <span className="dropdown-container">
        <label htmlFor="viewSelector">View: </label>
        <select
          id="viewSelector"
          value={viewOption}
          onChange={handleViewChange}
        >
          <option value="all">All Teams</option>
          <option value="league">By League</option>
          <option value="division">By Division</option>
        </select>
      </span>
      {/* ALL (30) TEAMS TOGETHER */}
      {viewOption === "all" && (
        <div className="centered-table">
          {renderTable(teams, sortConfigs.all)}
        </div>
      )}
      {/* SPLIT TEAMS INTO AMERICAN/NATIONAL LEAGUES */}
      {viewOption === "league" && (
        <div className="leagues-container">
          {["American", "National"].map((league) =>
            renderTable(
              teams.filter((team) => team.league_name === league),
              sortConfigs[league],
              league
            )
          )}
        </div>
      )}
      {/* SPLIT INTO AMERICAN/NATIONAL EAST/CENTRAL/WEST DIVISIONS */}
      {viewOption === "division" && (
        <div className="divisions-container">
          {Object.keys(divisionNames).map((division) => {
            const { league, division: divisionName } = divisionNames[division];
            const filteredTeams = teams.filter(
              (team) =>
                team.league_name === league &&
                team.division_name === divisionName
            );
            console.log(
              `Division: ${division}, Filtered Teams:`,
              filteredTeams
            );
            return renderTable(filteredTeams, sortConfigs[division], division);
          })}
        </div>
      )}
    </div>
  );
};

export default StandingsPage;
