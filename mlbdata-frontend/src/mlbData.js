// src/mlbData.js

import React, { useState, useEffect } from "react";
import { Container, Row, Col, Card } from "react-bootstrap";
import "./styles/HomePage.css";

const GameCard = ({ game }) => {
  const convertTo12HourFormat = (time) => {
    let [hours, minutes] = time.split(":");
    hours = parseInt(hours, 10);
    const ampm = hours >= 12 ? "PM" : "AM";
    hours = hours % 12 || 12; // Convert 0 to 12 for 12 AM
    return `${hours}:${minutes} ${ampm}`;
  };

  return (
    <Col sm={10} md={6} lg={4}>
      <Card className="col-md-auto">
        <Card.Body>
          <div className="parent">
            <div className="div1">{game.away_team_abbreviation}</div>
            <div className="div2">{game.home_team_abbreviation}</div>
            <div className="div3">{game.venue_name}</div>
            <div className="div4">vs.</div>
            <div className="div5">
              {convertTo12HourFormat(game.local_scheduled_time)}
            </div>
            <div className="div6">{game.away_runs_scored}</div>
            <div className="div7">{game.home_runs_scored}</div>
            <div className="div8"> </div>
            <div className="div9"> </div>
            <div className="div10"> </div>
            <div className="div11"> </div>
          </div>
        </Card.Body>
      </Card>
    </Col>
  );
};

function MLBData() {
  const [data, setData] = useState([]);

  useEffect(() => {
    async function fetchData() {
      try {
        const response = await fetch("http://localhost:4000/api/games");
        if (!response.ok) {
          throw new Error("Failed to fetch data from the server");
        }
        const jsonData = await response.json();
        console.log("Fetched data:", jsonData); // Debug: log the fetched data
        setData(jsonData.rows);
      } catch (error) {
        console.error("Error fetching data:", error);
      }
    }

    fetchData();
  }, []);

  return (
    <Container>
      <Row>
        {data.length > 0 ? (
          data.map((item, index) => <GameCard key={index} game={item} />)
        ) : (
          <Col>
            <h4 className="text-center">
              There are unfortunately no MLB games to bet on today...
            </h4>
          </Col>
        )}
      </Row>
    </Container>
  );
}

export default MLBData;
