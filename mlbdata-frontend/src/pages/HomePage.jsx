// src/pages/HomePage.jsx

import React from 'react';
import MLBData from "../mlbData.js";
import '../styles/HomePage.css';

const HomePage = () => {
  return (
    <div>
      <h3 className='cur_date'>The current date is {currDate}</h3>
      <MLBData /> 
    </div>
  );
}

const currDate = new Date().toDateString();

export default HomePage;
