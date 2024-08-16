// src/pages/HomePage.jsx

import React, { useState } from "react";
import MLBData from "../mlbData.js";
// import "../styles/HomePage.css";
import "../styles/test.css";

const HomePage = () => {
  const getCurrentDateInLocalTimezone = () => {
    const today = new Date();
    today.setMinutes(today.getMinutes() - today.getTimezoneOffset()); // Adjust for local timezone
    return today.toISOString().split("T")[0]; // Format as YYYY-MM-DD
  };
  const [selectedDate, setSelectedDate] = useState(
    getCurrentDateInLocalTimezone()
  );

  return (
    <div>
      <h3 className="cur_date">
        <input
          type="date"
          value={selectedDate}
          onChange={(e) => setSelectedDate(e.target.value)}
        />
      </h3>
      <MLBData selectedDate={selectedDate} />
    </div>
  );
};

const currDate = new Date().toDateString();

export default HomePage;
