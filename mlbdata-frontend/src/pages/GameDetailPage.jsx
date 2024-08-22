// src/pages/GameDetailPage.jsx

import React, { useState, useEffect } from "react";
import { useParams } from "react-router-dom";

const GameDetailPage = () => {
  const { gameID } = useParams();
  const [gameDetails, setGameDetails] = useState(null);

  useEffect(() => {
    async function fetchGameDetails() {
      try {
        const response = await fetch(
          `http://localhost:4000/api/games${gameID}`
        );
        if (!response.ok) {
          throw new Error("Failed to fetch game details from the server");
        }
        const jsonData = await response.json();
        setGameDetails(jsonData);
      } catch (error) {
        console.error("Error fetching game details:", error);
      }
    }

    fetchGameDetails();
  }, [gameID]);

  if (!gameDetails) {
    return <div>Loading...</div>;
  }

  return (
    <div>
      {/* Display the detailed information about the game here */}
      <h1>
        {gameDetails.away_team_abbreviation} vs{" "}
        {gameDetails.home_team_abbreviation}
      </h1>
      <p>Game Details: {JSON.stringify(gameDetails)}</p>
    </div>
  );
};

export default GameDetailPage;
