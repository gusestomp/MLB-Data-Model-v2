// src/mlbData.js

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
          throw new Error("Network response is fucked!");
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
    <Container>
      <Row>
        {data.length > 0 ? (
          data.map((item, index) => (
            <Col sm={10} md={6} lg={4} key={index}>
              <Card className="col-md-auto">
                <Card.Body>
                  <div class="parent">
                    <div class="div1"> {item.away_team_abbreviation}</div>
                    <div class="div2"> {item.home_team_abbreviation}</div>
                    <div class="div3">{item.venue_name}</div>
                    <div class="div4">vs.</div>
                    <div class="div5">
                      {convertTo12HourFormat(item.local_scheduled_time)}
                    </div>
                    <div class="div6"> </div>
                    <div class="div7"> </div>
                    <div class="div8"> </div>
                    <div class="div9"> </div>
                    <div class="div10"> </div>
                    <div class="div11"> </div>
                  </div>
                  <Card.Text></Card.Text>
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
