// src/pages/PlayersPage.jsx

import React, { useEffect, useState } from 'react';
import '../styles/PlayersPage.css';

const PlayersPage = () => {
  const [players, setPlayers] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchPlayers = async () => {
      try {
        const response = await fetch('http://localhost:4000/api/players');
        const data = await response.json();
        setPlayers(data);
        setLoading(false);
      } catch (error) {
        console.error('Error fetching players:', error);
        setLoading(false);
      }
    };

    fetchPlayers();
  }, []);

  if (loading) {
    return <p>Loading...</p>;
  }

  return (
    <div className="players-page">
      <h1>Players</h1>
      <table>
        <thead>
          <tr>
            <th>First Name</th>
            <th>Last Name</th>
            <th>Bat Hand</th>
            <th>Position</th>
            <th>Statistics</th> {/* Assuming there's a column for statistics */}
          </tr>
        </thead>
        <tbody>
          {players.map((player) => (
            <tr key={player.player_id}>
              <td>{player.first_name}</td>
              <td>{player.last_name}</td>
              <td>{player.bat_hand}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export default PlayersPage;
