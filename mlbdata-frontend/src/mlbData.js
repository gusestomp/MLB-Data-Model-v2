// src/MLBData.js

import React, { useState, useEffect } from "react";
import { Container, Row, Col, Card } from "react-bootstrap";
import "./styles/HomePage.css";

function MLBData() {
  const [data, setData] = useState([]);

  useEffect(() => {
    async function fetchData() {
      try {
        const response = await fetch("http://localhost:4000/api/mlbdata");
        if (!response.ok) {
          throw new Error("Network response was not ok");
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

  // Helper function to convert 24-hour time to 12-hour time
  const convertTo12HourFormat = (time) => {
    let [hours, minutes] = time.split(":");
    hours = parseInt(hours, 10);
    const ampm = hours >= 12 ? "PM" : "AM";
    hours = hours % 12 || 12; // Convert 0 to 12 for 12 AM
    return `${hours}:${minutes} ${ampm}`;
  };

  return (
    <Container className="p-5">
      <Row>
        {data.length > 0 ? (
          data.map((item, index) => (
            <Col xs={12} sm={6} md={4} lg={3} key={index}>
              <Card className="mb-4">
                <Card.Header>{item.venue}</Card.Header>
                <Card.Body>
                  <Card.Title>
                    {item.away_team_abbreviation} vs.{" "}
                    {item.home_team_abbreviation}
                  </Card.Title>
                  <Card.Text>
                    {convertTo12HourFormat(item.local_scheduled_time)}
                  </Card.Text>
                </Card.Body>
              </Card>
            </Col>
          ))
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
